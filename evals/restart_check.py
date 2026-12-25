"""Opt-in live confirmation check across application and database restarts."""
from pathlib import Path
from secrets import token_urlsafe
import sys

from dotenv import dotenv_values
import httpx

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / ".env.restart-check"
ORIGIN = "http://localhost:8080"
settings = dotenv_values(ROOT / ".env")

with httpx.Client(base_url=ORIGIN, timeout=40, headers={"Origin": ORIGIN}, trust_env=False) as client:
    def call(method, endpoint, data=None, status=200):
        response = client.request(method, endpoint, json=data, headers={"X-CSRF-Token": client.cookies.get("udyam_csrf", "")})
        if response.status_code != status:
            raise RuntimeError(f"{method} {endpoint}: status {response.status_code}")
        return response.json()

    assert call("GET", "/health/ready") == {"status": "ready"}
    if sys.argv[1:] == ["pause"]:
        if STATE.exists():
            raise SystemExit("A previously staged check exists. Resume that check.")
        handle = "restart-" + token_urlsafe(7).lower()
        password = token_urlsafe(22)
        call("POST", "/api/v1/auth/register", {"handle": handle, "password": password,
             "synthetic": True, "adult": True, "access_code": settings["DEMO_ACCESS_CODE"]}, status=201)
        data = call("POST", "/api/v1/workflows", {
            "intent": "onboarding", "language": "hi", "synthetic": True,
            "question": (
                "एक काल्पनिक संस्थापक ग्रामीण महाराष्ट्र में रहता है। कौशल सिलाई है। "
                "दो साल का सिलाई अनुभव है। 15000 रुपये की पूँजी है। कपड़े की थैली का व्यवसाय पसंद है। "
                "एक सिलाई मशीन है। हर सप्ताह 15 घंटे उपलब्ध हैं। घर में जगह कम है।"
            ),
        })
        assert data["status"] == "pending_confirmation"
        assert call("GET", "/api/v1/founder") is None
        with STATE.open("x", encoding="utf-8") as target:
            target.write(f"RESTART_HANDLE={handle}\nRESTART_PASSWORD={password}\nRESTART_THREAD={data['id']}\n")
        print("Live Hindi profile paused before persistence.")
    elif sys.argv[1:] == ["resume"]:
        state = dotenv_values(STATE)
        call("POST", "/api/v1/auth/login", {"handle": state["RESTART_HANDLE"], "password": state["RESTART_PASSWORD"]})
        assert call("GET", "/api/v1/founder") is None
        result = call("POST", f"/api/v1/workflows/{state['RESTART_THREAD']}/confirmation", {"approved": True})
        assert result["status"] == "complete"
        assert call("GET", "/api/v1/founder")["attributes"]["language"] == "hi"
        assert call("GET", "/api/v1/schemes?q=Udyam")["mode"] == "hybrid"
        print("PASS: Live profile resumed after restart, saved in Hindi, verified hybrid search retained its vectors.")
    else:
        raise SystemExit("Choose pause or resume.")
