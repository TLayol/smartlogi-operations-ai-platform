"""Tests for Stage 1 Web stdlib runtime dependency checker & auto-installer."""
from __future__ import annotations

from pathlib import Path

import pytest

from app.bootstrap_deps import (
    ensure_requirements,
    find_missing_requirements,
    is_package_satisfied,
    parse_requirements,
)


def test_parse_and_check_real_web_requirements():
    root_req = Path(__file__).resolve().parents[2] / "requirements.txt"
    entries = parse_requirements(root_req)
    dists = {dist for _, dist, _ in entries}
    assert {"fastapi", "uvicorn", "sqlalchemy", "pydantic", "tzdata", "python-dotenv"} <= dists
    missing_req, _missing_opt = find_missing_requirements(
        root_req,
        optional_packages={"psycopg2-binary", "alembic"},
    )
    assert missing_req == []


def test_version_check_and_fast_path(tmp_path: Path):
    req_ok = tmp_path / "ok.txt"
    req_ok.write_text("# comment line\nfastapi>=0.100.0\n", encoding="utf-8")
    assert is_package_satisfied("fastapi", "0.100.0") is True
    assert is_package_satisfied("smartlogi-does-not-exist-pkg-xyz", "1.0.0") is False

    called: list[list[str]] = []
    res = ensure_requirements(
        req_ok,
        force=True,
        installer=lambda pkgs: (called.append(pkgs) or True, "ok"),  # type: ignore[arg-type]
    )
    assert called == []
    assert res["installed_required"] == []


def test_ensure_requirements_auto_installs_missing_and_tolerates_optional(tmp_path: Path):
    req = tmp_path / "req.txt"
    req.write_text(
        "fastapi>=0.100.0\n"
        "smartlogi-missing-core>=1.2.3\n"
        "smartlogi-missing-optional>=0.1.0\n",
        encoding="utf-8",
    )
    installed_batches: list[list[str]] = []

    def _fake_installer(pkgs: list[str]) -> tuple[bool, str]:
        installed_batches.append(pkgs)
        if any("optional" in p for p in pkgs):
            return False, "no binary wheel on this arch"
        return True, "Successfully installed"

    out = ensure_requirements(
        req,
        optional_packages={"smartlogi-missing-optional"},
        service_label="TestWeb",
        force=True,
        installer=_fake_installer,
    )
    assert out["installed_required"] == ["smartlogi-missing-core>=1.2.3"]
    assert out["installed_optional"] == []
    assert out["failed_optional"] == ["smartlogi-missing-optional>=0.1.0"]
    assert installed_batches == [
        ["smartlogi-missing-core>=1.2.3"],
        ["smartlogi-missing-optional>=0.1.0"],
    ]


def test_ensure_requirements_raises_on_failed_required_package(tmp_path: Path):
    req = tmp_path / "bad.txt"
    req.write_text("smartlogi-missing-core>=9.9.9\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="Khong the tu dong cai dat"):
        ensure_requirements(
            req,
            force=True,
            installer=lambda _pkgs: (False, "network unreachable"),
        )
