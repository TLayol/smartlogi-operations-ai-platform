"""Zero-dependency runtime verifier & auto-installer for requirements.txt (Python >= 3.10)."""
from __future__ import annotations

import importlib
import importlib.metadata as md
import os
import platform
import re
import subprocess
import sys
from pathlib import Path
from typing import Callable

_DIST_NAME_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]+\])?\s*(.*)$")


def _norm_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).strip().lower()


def _ver_tuple(ver_str: str) -> tuple[int, ...]:
    nums: list[int] = []
    for part in str(ver_str).split("."):
        m = re.match(r"^(\d+)", part.strip())
        if not m:
            break
        nums.append(int(m.group(1)))
    return tuple(nums) if nums else (0,)


def _marker_applies(marker: str) -> bool:
    """Evaluate simple PEP 508 environment markers safely without eval()."""
    if not marker or not marker.strip():
        return True
    env_vals = {
        "sys_platform": sys.platform.lower(),
        "os_name": os.name.lower(),
        "platform_system": platform.system().lower(),
        "platform_machine": platform.machine().lower(),
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}",
    }
    for clause in re.split(r"\s+and\s+", marker.strip(), flags=re.IGNORECASE):
        m = re.match(
            r"^(sys_platform|os_name|platform_system|platform_machine|python_version)\s*(==|!=|>=|<=|>|<)\s*['\"]([^'\"]+)['\"]$",
            clause.strip(),
        )
        if not m:
            continue
        key, op, rhs = m.group(1), m.group(2), m.group(3).strip().lower()
        lhs = env_vals.get(key, "")
        if key == "python_version":
            lt, rt = _ver_tuple(lhs), _ver_tuple(rhs)
            n = max(len(lt), len(rt))
            lt = lt + (0,) * (n - len(lt))
            rt = rt + (0,) * (n - len(rt))
            ok = (
                (op == "==" and lt == rt)
                or (op == "!=" and lt != rt)
                or (op == ">=" and lt >= rt)
                or (op == "<=" and lt <= rt)
                or (op == ">" and lt > rt)
                or (op == "<" and lt < rt)
            )
        else:
            ok = (lhs == rhs) if op == "==" else (lhs != rhs) if op == "!=" else True
        if not ok:
            return False
    return True


def parse_requirements(req_file: Path) -> list[tuple[str, str, str | None]]:
    """Parse requirements.txt -> list of (raw_spec, dist_name, min_version)."""
    if not req_file.exists():
        return []
    entries: list[tuple[str, str, str | None]] = []
    for raw_line in req_file.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = re.split(r"\s+#", raw_line.strip(), maxsplit=1)[0].strip()
        if not line or line.startswith("#") or line.startswith(("-", "http://", "https://", "git+")):
            continue
        spec_part, _, marker_part = line.partition(";")
        spec_part = spec_part.strip()
        if marker_part and not _marker_applies(marker_part):
            continue
        m = _DIST_NAME_RE.match(spec_part)
        if not m:
            continue
        dist_name = m.group(1)
        rest = m.group(2).strip()
        min_ver: str | None = None
        for cond in rest.split(","):
            cm = re.match(r"^(?:>=|==|~=)\s*([0-9][A-Za-z0-9._]*)", cond.strip())
            if cm:
                min_ver = cm.group(1)
                break
        entries.append((spec_part, dist_name, min_ver))
    return entries


def is_package_satisfied(dist_name: str, min_version: str | None = None) -> bool:
    """Return True if distribution is installed (and meets min_version if given)."""
    installed: str | None = None
    for cand in (dist_name, dist_name.replace("-", "_"), dist_name.replace("_", "-")):
        try:
            installed = md.version(cand)
            break
        except md.PackageNotFoundError:
            continue
    if installed is None:
        return False
    if not min_version:
        return True
    iv = _ver_tuple(installed)
    mv = _ver_tuple(min_version)
    n = max(len(iv), len(mv))
    return (iv + (0,) * (n - len(iv))) >= (mv + (0,) * (n - len(mv)))


def find_missing_requirements(
    req_file: Path,
    *,
    optional_packages: set[str] | None = None,
) -> tuple[list[str], list[str]]:
    """Return (missing_required_specs, missing_optional_specs) from req_file."""
    opt_norm = {_norm_name(p) for p in (optional_packages or set())}
    missing_req: list[str] = []
    missing_opt: list[str] = []
    for raw_spec, dist_name, min_ver in parse_requirements(req_file):
        if not is_package_satisfied(dist_name, min_ver):
            if _norm_name(dist_name) in opt_norm:
                missing_opt.append(raw_spec)
            else:
                missing_req.append(raw_spec)
    return missing_req, missing_opt


def _default_pip_install(packages: list[str]) -> tuple[bool, str]:
    cmd = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", *packages]
    proc = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if proc.returncode == 0:
        return True, proc.stdout
    err = (proc.stderr or "") + "\n" + (proc.stdout or "")
    # If system Python enforces PEP 668 externally-managed-environment outside a venv, retry with --user when appropriate
    if "externally-managed-environment" in err.lower() and sys.prefix == sys.base_prefix:
        retry = subprocess.run(
            [sys.executable, "-m", "pip", "install", "--user", "--disable-pip-version-check", *packages],
            check=False,
            capture_output=True,
            text=True,
        )
        if retry.returncode == 0:
            return True, retry.stdout
        err = (retry.stderr or "") + "\n" + (retry.stdout or "")
    return False, err.strip()


def ensure_requirements(
    req_file: Path,
    *,
    optional_packages: set[str] | None = None,
    service_label: str = "SmartLogi",
    force: bool = False,
    installer: Callable[[list[str]], tuple[bool, str]] | None = None,
) -> dict[str, list[str]]:
    """Check requirements.txt at startup and automatically install missing dependencies via pip."""
    summary = {"installed_required": [], "installed_optional": [], "failed_optional": []}
    if not force:
        if os.getenv("SMARTLOGI_SKIP_AUTO_INSTALL", "").strip().lower() in {"1", "true", "yes"}:
            return summary
        if os.getenv("PYTEST_CURRENT_TEST"):
            return summary
    if not req_file.exists():
        return summary

    missing_req, missing_opt = find_missing_requirements(req_file, optional_packages=optional_packages)
    if not missing_req and not missing_opt:
        return summary

    run_install = installer or _default_pip_install

    if missing_req:
        print(f"[{service_label}] Thieu thu vien bat buoc: {', '.join(missing_req)}. Dang tu dong tai qua pip...")
        ok, msg = run_install(missing_req)
        if not ok:
            raise RuntimeError(
                f"[{service_label}] Khong the tu dong cai dat thu vien bat buoc ({', '.join(missing_req)}). "
                f"Vui long chay thu cong: `{sys.executable} -m pip install -r {req_file}`.\nChi tiet loi:\n{msg}"
            )
        summary["installed_required"] = list(missing_req)
        print(f"[{service_label}] Da cai dat xong thu vien bat buoc.")

    for opt_spec in missing_opt:
        print(f"[{service_label}] Dang thu tai thu vien tuy chon: {opt_spec}...")
        ok, msg = run_install([opt_spec])
        if ok:
            summary["installed_optional"].append(opt_spec)
        else:
            summary["failed_optional"].append(opt_spec)
            first_line = (msg.splitlines()[-1] if msg else "unavailable")[:140]
            print(f"[{service_label}] Canh bao: bo qua tuy chon {opt_spec} ({first_line}); he thong se dung che do fallback.")

    importlib.invalidate_caches()
    return summary
