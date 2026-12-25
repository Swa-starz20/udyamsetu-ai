"""Run production-asset browser checks with AI disabled and a separate database."""
import argparse
import os
from pathlib import Path
from secrets import token_urlsafe
import shutil
import subprocess
import sys
from time import monotonic, sleep
from urllib.parse import urlsplit, urlunsplit

from dotenv import dotenv_values
import httpx

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--channel", default="")
parser.add_argument("--port", type=int, default=8082)
args = parser.parse_args()
cfg = dotenv_values(ROOT / ".env")
origin = f"http://localhost:{args.port}"
env = {
    **os.environ, "APP_ENV": "test", "APP_ORIGIN": origin, "GEMINI_API_KEY": "",
    "GEMINI_FREE_TIER_CONFIRMED": "false", "UDYAM_BROWSER_ORIGIN": origin,
    "UDYAM_BROWSER_CHANNEL": args.channel, "UDYAM_BROWSER_CODE": cfg["DEMO_ACCESS_CODE"],
    "UDYAM_BROWSER_PASSWORD": token_urlsafe(24), "UDYAM_BROWSER_FIXTURE": "pwa-" + token_urlsafe(8).lower(),
    "PYTHONPATH": str(ROOT / "backend"),
}
for name in ("DATABASE_URL", "CHECKPOINT_DATABASE_URL"):
    url = urlsplit(cfg[name])
    if url.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise SystemExit("Run with a local PostgreSQL connection")
    env[name] = urlunsplit(url._replace(path="/udyamsetu_test", query="", fragment=""))
subprocess.run([sys.executable, "tests/browser_seed.py"], cwd=ROOT / "backend", env=env, check=True)
server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                           "--port", str(args.port), "--no-access-log"], cwd=ROOT / "backend", env=env)
try:
    deadline = monotonic() + 20
    while monotonic() < deadline:
        if server.poll() is not None:
            raise SystemExit("Test server exited")
        try:
            if httpx.get(origin + "/health/ready", timeout=1, trust_env=False).status_code == 200:
                break
        except httpx.HTTPError:
            pass
        sleep(.25)
    else:
        raise SystemExit("Test database failed readiness")
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    subprocess.run([npm, "run", "e2e"], cwd=ROOT / "frontend", env=env, check=True)
finally:
    server.terminate()
    server.wait(timeout=10)
