from datetime import UTC, datetime, timedelta
from pathlib import Path
from secrets import token_urlsafe
import json
import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

pytestmark = pytest.mark.skipif(os.getenv("UDYAM_DB_TESTS") != "1", reason="Requires the prepared disposable test database")

ORIGIN = "http://localhost:8080"
API = "/api/v1"


@pytest.fixture
def runtime():
    from app.config import settings
    from app.main import create_app
    from app.db import engine
    config = settings()
    assert config.app_env == "test"
    assert make_url(config.database_url).database == "udyamsetu_test"
    assert config.checkpoint_database_url.endswith("/udyamsetu_test")
    assert not config.ai_enabled
    return create_app, engine


def signup(client):
    from app.config import settings
    credentials = {"handle": "test-" + token_urlsafe(8).lower(), "password": token_urlsafe(22)}
    response = client.post(API + "/auth/register", json={
        **credentials, "access_code": settings().demo_access_code.get_secret_value(),
        "adult": True, "synthetic": True,
    }, headers={"Origin": ORIGIN})
    assert response.status_code == 201, response.json()
    return credentials, {"Origin": ORIGIN, "X-CSRF-Token": client.cookies["udyam_csrf"]}


PROFILE = {
    "language": "en", "region": "Maharashtra", "setting": "rural", "skills": "Food preparation", "experience": "One year",
    "capital": "15000", "interests": "Dried snacks", "resources": "Shared kitchen", "weekly_hours": 12, "constraints": "Limited packaging",
}


def test_sessions_origin_csrf_and_venture_isolation(runtime):
    create_app, engine = runtime
    with (TestClient(create_app(), base_url=ORIGIN, client=("127.0.0.21", 5000)) as alpha,
          TestClient(create_app(), base_url=ORIGIN, client=("127.0.0.22", 5000)) as beta):
        assert alpha.get(API + "/founder").status_code == 401
        assert alpha.post(API + "/auth/register", json={}).status_code == 403
        credentials, own = signup(alpha)
        _, other = signup(beta)
        assert alpha.put(API + "/founder", json={"profile": PROFILE, "confirmed": True},
                         headers={"Origin": ORIGIN}).status_code == 403
        assert alpha.put(API + "/founder", json={"profile": PROFILE, "confirmed": True},
                         headers={**own, "Origin": "https://example.invalid"}).status_code == 403
        too_large = alpha.post(API + "/ventures", content=b"x" * 65537,
                               headers={**own, "Content-Type": "application/json"})
        assert too_large.status_code == 413
        assert alpha.put(API + "/founder", json={"profile": PROFILE, "confirmed": True}, headers=own).status_code == 200
        venture = alpha.post(API + "/ventures", json={"name": "Synthetic millet stand"}, headers=own)
        assert venture.status_code == 201, venture.json()
        resource = API + "/ventures/" + venture.json()["id"]
        assert beta.get(resource + "/workspace").status_code == 404
        assert beta.post(resource + "/transactions", json={"kind": "sale", "amount": "1", "label": "Synthetic"}, headers=other).status_code == 404
        scenario = {"units": 10, "price": "95.10", "per_unit": "30.10", "fixed": "40"}
        model = alpha.post(resource + "/finance?save=true", json={
            "startup": [], "capital": "100.00", "realistic": scenario, "optimistic": scenario, "pessimistic": scenario,
        }, headers=own)
        assert model.status_code == 200, model.json()
        finance_id = model.json()["id"]
        assert model.json()["results"]["scenarios"]["realistic"]["operating_profit"] == "610.00"
        assert alpha.get(resource + f"/finance/{finance_id}/export").headers["content-type"].startswith("text/csv")
        assert beta.get(resource + f"/finance/{finance_id}/export").status_code == 404
        assert alpha.post(API + "/workflows", json={
            "intent": "opportunities", "language": "en", "synthetic": True,
        }, headers=own).status_code == 503
        assert alpha.get("/health/ready").json() == {"status": "ready"}
        assert alpha.get(API + "/does-not-exist").status_code == 404
        assert alpha.post(API + "/auth/logout", headers=own).status_code == 200
        assert alpha.get(API + "/auth/me").status_code == 401
        relogin = alpha.post(API + "/auth/login", json=credentials, headers={"Origin": ORIGIN})
        assert relogin.status_code == 200
        assert alpha.get(resource + "/workspace").json()["finance"][0]["id"] == finance_id
        from app.auth import digest
        from app.db import AuthSession
        with Session(engine()) as db:
            db.execute(update(AuthSession).where(AuthSession.token_hash == digest(alpha.cookies["udyam_session"]))
                       .values(expires_at=datetime.now(UTC) - timedelta(seconds=1)))
            db.commit()
        assert alpha.get(API + "/auth/me").status_code == 401


def test_postgres_checkpoint_resume_and_ownership(runtime, monkeypatch):
    from app.schemas import Extraction, Profile
    from app import api, workflows

    create_app, _ = runtime
    monkeypatch.setattr(api, "settings", lambda: type("TestAi", (), {"ai_enabled": True})())
    monkeypatch.setattr(workflows, "generate", lambda *args: Extraction(profile=Profile.model_validate(PROFILE), question=None))
    with TestClient(create_app(), base_url=ORIGIN, client=("127.0.0.23", 5000)) as first:
        credentials, hdr = signup(first)
        start = first.post(API + "/workflows", json={"intent": "onboarding", "language": "en",
                           "question": "Synthetic founder profile description", "synthetic": True}, headers=hdr)
        assert start.status_code == 200, start.json()
        assert start.json()["status"] == "pending_confirmation"
        assert first.get(API + "/founder").json() is None
        route = API + f"/workflows/{start.json()['id']}/confirmation"
    # Recreate app, HTTP session and graph connection. The provider response is a test double.
    with (TestClient(create_app(), base_url=ORIGIN, client=("127.0.0.24", 5000)) as second,
          TestClient(create_app(), base_url=ORIGIN, client=("127.0.0.25", 5000)) as intruder):
        _, foreign = signup(intruder)
        assert intruder.post(route, json={"approved": True}, headers=foreign).status_code == 404
        assert second.post(API + "/auth/login", json=credentials, headers={"Origin": ORIGIN}).status_code == 200
        headers = {"Origin": ORIGIN, "X-CSRF-Token": second.cookies["udyam_csrf"]}
        result = second.post(route, json={"approved": True}, headers=headers)
        assert result.status_code == 200, result.json()
        assert second.get(API + "/founder").json()["attributes"] == PROFILE
        assert second.post(route, json={"approved": True}, headers=headers).status_code == 409


def test_corpus_search_ingestion_and_vector_operator(runtime):
    from app.knowledge import Chunk, EmbeddingCache, Scheme, ingest, load_records, search
    from app.provider import embedding
    from hashlib import sha256
    from app.config import settings

    _, engine = runtime
    with Session(engine()) as db:
        records = load_records()
        ingest(db, records, publish=True)
        assert ingest(db, records, publish=True)["unchanged"] == len(records)
        assert db.scalar(select(func.count()).select_from(Scheme)) == len(records)
        dataset = json.loads((Path(__file__).resolve().parents[2] / "evals" / "personas.json").read_text(encoding="utf-8"))
        correct = sum(
            row["target"] in {scheme["id"] for scheme in search(db, row["query"])["results"]}
            for row in dataset
        )
        assert correct / len(dataset) >= .85, (correct, len(dataset))
        assert search(db, "qqqzxxy-invented-ineligible")["results"] == []
        assert all(scheme["geography"] == "India" for scheme in search(db, "startup", geography="India")["results"])
        unit_vector = [1.0] + [0.0] * 767
        row = db.get(Chunk, "udyam-1")
        row.embedding = unit_vector
        row.embedding_model = settings().gemini_embedding_model
        db.flush()
        response = search(db, "registration", vector=unit_vector)
        assert response["mode"] == "hybrid"
        assert response["results"][0]["id"] == "udyam"
        db.rollback()
        text = 'cache-fixture-' + token_urlsafe(6)
        model = settings().gemini_embedding_model
        key = sha256((model + '\0task: search result | query: ' + text).encode()).hexdigest()
        db.add(EmbeddingCache(digest=key, embedding=unit_vector, model=model))
        db.commit()
        try:
            assert embedding(text, 'test-cache') == unit_vector
        finally:
            db.delete(db.get(EmbeddingCache, key))
            db.commit()
