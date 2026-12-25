"""Run tests against a named, separately initialized PostgreSQL database."""
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlsplit, urlunsplit
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
local = dotenv_values(ROOT / ".env")
environment = {**os.environ, "APP_ENV": "test", "APP_ORIGIN": "http://localhost:8080", "UDYAM_DB_TESTS": "1"}
environment["GEMINI_API_KEY"] = ""
environment["GEMINI_FREE_TIER_CONFIRMED"] = "false"
for name in ("DATABASE_URL", "CHECKPOINT_DATABASE_URL"):
    url = urlsplit(local[name])
    if url.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise SystemExit("Run with a local PostgreSQL connection")
    environment[name] = urlunsplit(url._replace(path="/udyamsetu_test", query="", fragment=""))
for module, *args in (
    ("alembic", "upgrade", "head"), ("app.init_checkpoints",), ("app.knowledge_cli", "publish"), ("pytest", "-q"),
):
    subprocess.run([sys.executable, "-m", module, *args], env=environment, cwd=ROOT / "backend", check=True)
