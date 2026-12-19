"""SmartLogi local launcher (Windows / Python >= 3.10).

Automatically checks requirements.txt, installs missing Python/Frontend packages
via pip/npm when needed, ensures .env exists, and starts Web (:8000), AI (:8001),
and optional Vite dev frontend (:5173).
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import platform
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
AI_DIR = ROOT_DIR / "ai_service"
FRONTEND_DIR = ROOT_DIR / "frontend"


def _load_bootstrap_module() -> Any:
    mod_path = BACKEND_DIR / "app" / "bootstrap_deps.py"
    spec = importlib.util.spec_from_file_location("smartlogi_bootstrap_deps", mod_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load dependency bootstrapper at {mod_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _ensure_env_file() -> None:
    env_file = ROOT_DIR / ".env"
    example_file = ROOT_DIR / ".env.example"
    if not env_file.exists() and example_file.exists():
        shutil.copy2(example_file, env_file)
        print("[SmartLogi] Da tao file .env mac dinh tu .env.example.")


def _find_npm() -> str | None:
    return shutil.which("npm") or shutil.which("npm.cmd")


def _ensure_frontend(*, skip_install: bool, no_frontend: bool) -> str | None:
    npm_bin = _find_npm()
    dist_ok = (FRONTEND_DIR / "dist" / "index.html").exists()
    if no_frontend or not npm_bin:
        if not npm_bin and not no_frontend:
            hint = " (da co ban build san tai frontend/dist)" if dist_ok else ""
            print(f"[Frontend] Chua cai Node.js/npm; bo qua Vite dev server{hint}. Truy cap UI qua Stage 1 Web :8000.")
        return None
    node_mods = FRONTEND_DIR / "node_modules"
    if not node_mods.exists() and not skip_install:
        print("[Frontend] Thieu node_modules. Dang tu dong chay `npm install`...")
        res = subprocess.run([npm_bin, "install"], cwd=str(FRONTEND_DIR), check=False)
        if res.returncode != 0:
            print("[Frontend] Canh bao: `npm install` that bai; he thong van phuc vu UI build san tren Web :8000.")
            return None
    return npm_bin


def _terminate_all(procs: list[subprocess.Popen[Any]]) -> None:
    for proc in procs:
        if proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass
    deadline = time.time() + 5.0
    for proc in procs:
        if proc.poll() is None:
            rem = max(0.1, deadline - time.time())
            try:
                proc.wait(timeout=rem)
            except subprocess.TimeoutExpired:
                try:
                    proc.kill()
                except Exception:
                    pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SmartLogi Local Runner")
    parser.add_argument("--web-only", action="store_true", help="Chi chay Stage 1 Web (:8000), tat Stage 2 AI")
    parser.add_argument("--no-frontend", action="store_true", help="Khong bat Vite dev server (:5173); dung UI build san o :8000")
    parser.add_argument("--check-only", action="store_true", help="Chi kiem tra va tai du thu vien trong requirements.txt, khong khoi dong server")
    parser.add_argument("--lan", action="store_true", help="Mo bind 0.0.0.0 de truy cap tu thiet bi khac trong mang LAN")
    parser.add_argument("--host", default="127.0.0.1", help="Dia chi host bind (mac dinh 127.0.0.1)")
    parser.add_argument("--web-port", type=int, default=8000)
    parser.add_argument("--ai-port", type=int, default=8001)
    parser.add_argument("--frontend-port", type=int, default=5173)
    parser.add_argument("--skip-install", action="store_true", help="Bo qua buoc tu dong kiem tra/tai thu vien")
    args = parser.parse_args(argv)

    if sys.version_info < (3, 10):
        print(f"[Error] Yeu cau Python >= 3.10 (hien tai: {platform.python_version()}).")
        return 1

    print("============================================================================")
    print(f"  SmartLogi Portable Launcher ({platform.system()} {platform.machine()} | Python {platform.python_version()})")
    print("============================================================================")

    _ensure_env_file()
    bootstrap = _load_bootstrap_module()

    if not args.skip_install:
        web_req = ROOT_DIR / "requirements.txt"
        if not web_req.exists():
            web_req = BACKEND_DIR / "requirements.txt"
        bootstrap.ensure_requirements(
            web_req,
            optional_packages={"psycopg2-binary", "alembic"},
            service_label="Stage 1 Web",
            force=True,
        )
        print("[Stage 1 Web] Thu vien Python da san sang.")
        if not args.web_only:
            ai_req = AI_DIR / "requirements.txt"
            bootstrap.ensure_requirements(
                ai_req,
                optional_packages={"faiss-cpu", "pytesseract", "google-genai"},
                service_label="Stage 2 AI",
                force=True,
            )
            print("[Stage 2 AI] Thu vien Python da san sang.")

    npm_bin = _ensure_frontend(skip_install=args.skip_install, no_frontend=args.no_frontend)

    if args.check_only:
        print("[SmartLogi] Kiem tra moi truong & requirements hoan tat (check-only).")
        return 0

    bind_host = "0.0.0.0" if args.lan else args.host
    child_env = os.environ.copy()
    child_env["SMARTLOGI_SKIP_AUTO_INSTALL"] = "1"

    procs: list[subprocess.Popen[Any]] = []
    try:
        web_cmd = [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            bind_host,
            "--port",
            str(args.web_port),
        ]
        procs.append(subprocess.Popen(web_cmd, cwd=str(BACKEND_DIR), env=child_env))
        print(f"[Started] Stage 1 Web API : http://{bind_host}:{args.web_port}")

        if not args.web_only:
            ai_env = dict(child_env)
            ai_env.setdefault("WEB_API_BASE_URL", f"http://127.0.0.1:{args.web_port}")
            ai_cmd = [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                bind_host,
                "--port",
                str(args.ai_port),
            ]
            procs.append(subprocess.Popen(ai_cmd, cwd=str(AI_DIR), env=ai_env))
            print(f"[Started] Stage 2 AI API  : http://{bind_host}:{args.ai_port}")

        if npm_bin is not None:
            fe_cmd = [npm_bin, "run", "dev", "--", "--port", str(args.frontend_port)]
            procs.append(subprocess.Popen(fe_cmd, cwd=str(FRONTEND_DIR), env=child_env))
            print(f"[Started] Frontend Vite   : http://localhost:{args.frontend_port}")

        print("[Ready] Nhan Ctrl+C de dung toan bo dich vu an toan.")

        def _sig_handler(_signum: int, _frame: Any) -> None:
            raise KeyboardInterrupt

        signal.signal(signal.SIGTERM, _sig_handler)
        while True:
            for p in procs:
                code = p.poll()
                if code is not None:
                    print(f"[SmartLogi] Mot dich vu da dung voi ma {code}; dang tat cac dich vu con lai...")
                    _terminate_all(procs)
                    return code
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\n[SmartLogi] Dang dung toan bo dich vu...")
        _terminate_all(procs)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
