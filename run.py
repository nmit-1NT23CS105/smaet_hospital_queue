from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
FRONTEND_DIR = ROOT / 'frontend'
BACKEND_DIR = ROOT / 'backend'
FRONTEND_DIST = FRONTEND_DIR / 'dist' / 'index.html'
BACKEND_ENV = BACKEND_DIR / '.env'
SQLITE_FALLBACK_URL = 'sqlite:///./hospital_queue.db'


def resolve_tool(name: str) -> str:
    candidates = [name]
    if sys.platform == 'win32' and not name.lower().endswith('.cmd'):
        candidates.insert(0, f'{name}.cmd')

    for candidate in candidates:
        resolved = shutil.which(candidate)
        if resolved:
            return resolved

    raise SystemExit(f"Required tool '{name}' was not found in PATH.")


def run_command(command: list[str], cwd: Path, label: str) -> None:
    joined_command = ' '.join(command)
    print(f'[{label}] Running: {joined_command}')
    try:
        subprocess.run(command, cwd=cwd, check=True)
    except FileNotFoundError as exc:
        raise SystemExit(f"Unable to start '{command[0]}'. Verify the tool is installed and available in PATH.") from exc


def load_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values

    for raw_line in path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        values[key.strip()] = value.strip()
    return values


def can_connect(host: str, port: int, timeout: float = 1.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def choose_database_url() -> str | None:
    env_values = load_env_file(BACKEND_ENV)
    configured_url = os.environ.get('DATABASE_URL') or env_values.get('DATABASE_URL')
    if not configured_url:
        print(f'[backend] No DATABASE_URL configured. Using local demo database at {SQLITE_FALLBACK_URL}')
        return SQLITE_FALLBACK_URL

    if configured_url.startswith('sqlite'):
        return configured_url

    parsed = urlparse(configured_url.replace('+psycopg', ''))
    host = parsed.hostname or 'localhost'
    port = parsed.port or 5432
    if can_connect(host, port):
        return configured_url

    print(f'[backend] Database server {host}:{port} is not reachable. Using local demo database at {SQLITE_FALLBACK_URL}')
    return SQLITE_FALLBACK_URL


def build_frontend(npm: str) -> None:
    try:
        run_command([npm, 'run', 'build'], FRONTEND_DIR, 'frontend')
    except subprocess.CalledProcessError:
        if FRONTEND_DIST.exists():
            print('[frontend] Build failed, but an existing frontend bundle was found. Continuing with the last successful build.')
            return
        raise


def main() -> None:
    npm = resolve_tool('npm')

    if not FRONTEND_DIR.exists() or not BACKEND_DIR.exists():
        raise SystemExit('Run this command from the project root so frontend/ and backend/ are available.')

    build_frontend(npm)

    backend_env = os.environ.copy()
    backend_env['DATABASE_URL'] = choose_database_url() or SQLITE_FALLBACK_URL

    print('[server] Starting FastAPI with the integrated frontend at http://localhost:8000')
    subprocess.run(
        [sys.executable, '-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8000'],
        cwd=BACKEND_DIR,
        check=True,
        env=backend_env,
    )


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\n[server] Stopped by user.')