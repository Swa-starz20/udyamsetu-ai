"""Opt-in live beta smoke test. Use only with owner-verified free quotas."""
import argparse
import json
from pathlib import Path
from secrets import token_urlsafe
import time

from dotenv import dotenv_values
import httpx

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "http://localhost:8080"
PROFILE = (
    "मी ग्रामीण महाराष्ट्रातील काल्पनिक उद्योजक आहे. बाजरीचे स्नॅक्स बनवण्याचे कौशल्य आहे. "
    "खाद्यपदार्थ तयार करण्याचा दोन वर्षांचा अनुभव आहे. माझे भांडवल 18000 रुपये आहे. "
    "बाजरीच्या पदार्थांमध्ये आवड आहे. सामायिक स्वयंपाकघर उपलब्ध आहे. "
    "दर आठवड्याला 12 तास देऊ शकते. फ्रिज उपलब्ध नाही."
)
ARTIFACTS = (
    "business_plan", "funding_proposal", "compliance",
    "product_description", "catalog", "promotion",
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--confirm-free-tier", action="store_true", required=True)
    parser.add_argument("--all-artifacts", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    config = dotenv_values(ROOT / ".env")
    if config.get("GEMINI_FREE_TIER_CONFIRMED") != "true":
        raise SystemExit("The app must use confirmed Free-tier credentials")
    with httpx.Client(base_url=ORIGIN, timeout=60, headers={"Origin": ORIGIN}, trust_env=False) as session:
        def fetch(method, endpoint, payload=None, expected=200):
            headers = {"X-CSRF-Token": session.cookies.get("udyam_csrf", "")}
            for attempt in range(3):
                response = session.request(method, "/api/v1" + endpoint, json=payload, headers=headers)
                if response.status_code not in (429, 502, 503) or attempt == 2:
                    break
                print("bounded retry for", response.status_code, flush=True)
                time.sleep(31)
            if response.status_code != expected:
                raise RuntimeError(f"{method} {endpoint.split('/')[1]}: {response.status_code} {response.json().get('detail')}")
            return response.json()

        def workflow(intent, language="mr", **kwargs):
            response = fetch("POST", "/workflows", {"intent": intent, "language": language, "synthetic": True, **kwargs})
            print(f"{intent}: {response['status']}", flush=True)
            return response

        if args.resume:
            secrets = dotenv_values(ROOT / ".env.live-eval")
            username = secrets["LIVE_HANDLE"]
            fetch("POST", "/auth/login", {"handle": username, "password": secrets["LIVE_PASSWORD"]})
            vid = fetch("GET", "/ventures")[0]["id"]
            path = f"/ventures/{vid}"
        else:
            username = "live-" + token_urlsafe(6).lower().replace("_", "r").replace("-", "r")
            password = token_urlsafe(22)
            with (ROOT / ".env.live-eval").open("x", encoding="utf-8") as target:
                target.write(f"LIVE_HANDLE={username}\nLIVE_PASSWORD={password}\n")
            fetch("POST", "/auth/register", {"handle": username, "password": password,
                  "access_code": config["DEMO_ACCESS_CODE"], "adult": True, "synthetic": True}, expected=201)
            onboarding = workflow("onboarding", question=PROFILE)
            assert onboarding["status"] == "pending_confirmation"
            assert fetch("GET", "/founder") is None
            fetch("POST", f"/workflows/{onboarding['id']}/confirmation", {"approved": True})
            assert fetch("GET", "/founder")["attributes"]["language"] == "mr"
            ideas = workflow("opportunities")
            assert len(ideas["result"]["items"]) == 3
            venture = fetch("POST", "/ventures", {"opportunity_thread": ideas["id"], "opportunity_index": 0}, expected=201)
            vid = venture["id"]
            path = f"/ventures/{vid}"
            scenario = {"units": 145, "price": "100", "per_unit": "48", "fixed": "2600"}
            finance = fetch("POST", path + "/finance?save=true", {
                "capital": "18000", "startup": [{"label": "Starter supplies", "amount": "5000"}],
                "realistic": scenario, "optimistic": {**scenario, "units": 185}, "pessimistic": {**scenario, "units": 80},
            })
            assert finance["results"]["scenarios"]["realistic"]["operating_profit"] == "4940.00"
            print("finance: persisted realistic profit INR 4940", flush=True)
            market = workflow("market", venture_id=vid)
            experiment = market["result"]["experiments"][0]["id"]
            fetch("POST", path + "/observations", {
                "result": "Synthetic trial: four of six potential buyers placed mock preorders for a millet sample.",
                "experiment_id": experiment, "reached_criterion": True, "synthetic": True,
            }, expected=201)
            schemes = fetch("GET", "/schemes?q=Udyam")
            assert schemes["mode"] == "hybrid" and any(s["id"] == "udyam" for s in schemes["results"]), schemes["mode"]
            print("schemes: hybrid retrieval returned Udyam", flush=True)
            result = fetch("POST", path + "/schemes/pmmy/assess", {"microenterprise": True})
            assert result["status"] == "potentially_eligible"
            workflow("scheme", venture_id=vid, question="Udyam registration")
        existing = fetch("GET", path + "/workspace")
        completed_artifacts = {item["kind"] for item in existing["artifacts"]}
        for artifact in ARTIFACTS if args.all_artifacts else ARTIFACTS[:1]:
            if artifact in completed_artifacts:
                print(f"artifact {artifact}: reused saved result", flush=True)
                continue
            document = workflow("artifact", venture_id=vid, artifact_kind=artifact)
            assert document["result"]["kind"] == artifact
            if artifact in {"business_plan", "funding_proposal"}:
                assert document["result"]["projection"]["operating_profit"] == "4940.00"
        current = fetch("GET", path + "/workspace")
        plan = current["roadmaps"][0] if current["roadmaps"] else workflow("roadmap", venture_id=vid)["result"]
        first = plan["tasks"][0]["id"]
        fetch("PATCH", path + f"/roadmaps/{plan['id']}/tasks/{first}", {"completed": True})
        if not current["transactions"]:
            fetch("POST", path + "/transactions", {"kind": "sale", "label": "Synthetic pilot pack", "amount": "250"}, expected=201)
        workflow("assistant", venture_id=vid, question="What progress and recorded sales does this venture have?")
        adaptation = workflow("adapt", venture_id=vid)
        assert adaptation["status"] == "pending_confirmation"
        fetch("POST", f"/workflows/{adaptation['id']}/confirmation", {"approved": True})
        view = fetch("GET", path + "/workspace")
        assert len(view["roadmaps"]) == 2 and view["totals"]["sales"] == "250.00"
        assert view["roadmaps"][1]["tasks"][0]["completed"]
        assert view["observations"] and view["assessments"]
        print(json.dumps({"result": "PASS", "language": "mr", "artifact_types": len(ARTIFACTS) if args.all_artifacts else 1,
                          "generation_model": config["GEMINI_MODEL"], "synthetic_account": username}))


if __name__ == "__main__":
    main()
