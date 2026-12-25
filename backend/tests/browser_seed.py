"""Insert an explicitly labeled offline test fixture into the disposable test database."""
import os

from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.auth import password_hasher
from app.config import settings
from app.db import Artifact, User, Venture, engine


config = settings()
assert config.app_env == "test" and make_url(config.database_url).database == "udyamsetu_test"
with Session(engine()) as db:
    user = User(handle=os.environ["UDYAM_BROWSER_FIXTURE"], password_hash=password_hasher.hash(os.environ["UDYAM_BROWSER_PASSWORD"]))
    db.add(user)
    db.flush()
    venture = Venture(user_id=user.id, name="PWA test venture", context={})
    db.add(venture)
    db.flush()
    db.add(Artifact(venture_id=venture.id, payload={
        "title": "Offline QA fixture plan", "kind": "business_plan", "origin": "test_fixture",
        "sections": ["Synthetic test document saved intentionally."],
    }))
    db.commit()
