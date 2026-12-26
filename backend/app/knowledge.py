from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit
import json
import re
import unicodedata

from pgvector.sqlalchemy import Vector
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint, func, select
from sqlalchemy.dialects.postgresql import JSONB, REGCONFIG, insert
from sqlalchemy.orm import Mapped, Session, mapped_column
from sqlalchemy.sql import literal_column

from .config import ROOT, settings
from .db import Base, Record
from .schemas import Input, Short

DIMENSION = 768
DATASET = ROOT / "knowledge" / "schemes.json"
FIELDS = Literal["state", "setting", "microenterprise", "shg_member", "artisan", "dpiit_recognized", "new_business", "years_incorporated"]
Application = Literal["OPEN", "CLOSED", "ONGOING_CHANNEL", "UNKNOWN", "MAINTENANCE", "NOT_APPLICABLE"]
ALLOWED_HOSTS = {"umed.in", "maha-cmegp.gov.in", "cgtmse.in", "msins.in", "mavimindia.org", "nsic.co.in", "kviconline.gov.in"}


def official_url(value: str) -> str:
    url = urlsplit(value)
    host = (url.hostname or "").removeprefix("www.")
    if (url.scheme != "https" or url.username or url.password or url.port is not None
            or not (host.endswith(".gov.in") or host.endswith(".nic.in") or host in ALLOWED_HOSTS)):
        raise ValueError("Expected a reviewed HTTPS government or implementing-agency URL")
    return value


class Evidence(Input):
    id: Short
    url: str
    summary: str = Field(min_length=10, max_length=600)
    effective_date: date | None = None


class Rule(Input):
    field: FIELDS
    operator: Literal["equals", "at_most", "at_least"]
    expected: str | bool | int
    evidence_id: Short
    version: Short
    explanation: Short

    @model_validator(mode="after")
    def check_threshold(self):
        if self.operator != "equals" and type(self.expected) is not int:
            raise ValueError("Thresholds require an integer")
        return self


class SchemeData(Input):
    id: str = Field(pattern=r"^[a-z0-9-]+$", max_length=60)
    version: int = Field(ge=1)
    name: Short
    aliases: dict[Literal["en", "hi", "mr"], list[Short]]
    authority: Short
    geography: Literal["India", "Maharashtra"]
    category: Literal["credit", "training", "market", "registration", "incubation", "livelihood"]
    beneficiaries: list[Short]
    benefit: Short
    documents: list[Short]
    procedure: Short
    application_url: str | None = None
    operational: Literal["ACTIVE", "EXPIRED", "UNCERTAIN"]
    availability: Application
    verified_on: date
    evidence: list[Evidence] = Field(min_length=1)
    rules: list[Rule]
    review: Literal["approved", "draft"]

    @model_validator(mode="after")
    def check_sources(self):
        if self.verified_on > date.today():
            raise ValueError("Verification date is in the future")
        ids = {item.id for item in self.evidence}
        if len(ids) != len(self.evidence) or any(rule.evidence_id not in ids for rule in self.rules):
            raise ValueError("Evidence IDs must be unique and every rule requires a source")
        if any(not key.startswith(f"{self.id}-") for key in ids):
            raise ValueError("Evidence must belong to the same scheme")
        if set(self.aliases) != {"en", "hi", "mr"} or not all(self.aliases.values()):
            raise ValueError("Provide aliases in all three languages")
        for ref in self.evidence:
            official_url(ref.url)
        if self.application_url:
            official_url(self.application_url)
        return self


class AssessmentInput(Input):
    state: Short | None = None
    setting: Literal["rural", "urban", "semi_urban"] | None = None
    microenterprise: bool | None = None
    shg_member: bool | None = None
    artisan: bool | None = None
    dpiit_recognized: bool | None = None
    new_business: bool | None = None
    years_incorporated: int | None = Field(None, ge=0, le=100)


class Scheme(Base):
    __tablename__ = "schemes"

    id: Mapped[str] = mapped_column(String(60), primary_key=True)
    version: Mapped[int]
    content_hash: Mapped[str] = mapped_column(String(64))
    payload: Mapped[dict] = mapped_column(JSONB)
    published: Mapped[bool] = mapped_column(default=False)


class SchemeSource(Base):
    __tablename__ = "scheme_sources"

    id: Mapped[str] = mapped_column(String(160), primary_key=True)
    scheme_id: Mapped[str] = mapped_column(ForeignKey("schemes.id", ondelete="CASCADE"), index=True)
    payload: Mapped[dict] = mapped_column(JSONB)


class SchemeRule(Record, Base):
    __tablename__ = "scheme_rules"

    scheme_id: Mapped[str] = mapped_column(ForeignKey("schemes.id", ondelete="CASCADE"), index=True)
    source_id: Mapped[str] = mapped_column(ForeignKey("scheme_sources.id", ondelete="CASCADE"))
    payload: Mapped[dict] = mapped_column(JSONB)


class Chunk(Base):
    __tablename__ = "knowledge_chunks"

    id: Mapped[str] = mapped_column(ForeignKey("scheme_sources.id", ondelete="CASCADE"), primary_key=True)
    text: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(DIMENSION))
    embedding_model: Mapped[str | None] = mapped_column(String(80))


class EmbeddingCache(Base):
    __tablename__ = "embedding_cache"

    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    embedding: Mapped[list[float]] = mapped_column(Vector(DIMENSION))
    model: Mapped[str] = mapped_column(String(80))


class IngestionRun(Record, Base):
    __tablename__ = "kb_ingestion_runs"

    summary: Mapped[dict] = mapped_column(JSONB)


def load_records(path: Path = DATASET) -> list[SchemeData]:
    records = [SchemeData.model_validate(item) for item in json.loads(path.read_text(encoding="utf-8"))]
    if len({record.id for record in records}) != len(records):
        raise ValueError("Duplicate scheme ID")
    return records


def normalize(value: str) -> str:
    return unicodedata.normalize("NFKC", value).casefold().strip()


def tokens(query: str) -> list[str]:
    clean = "".join(char if unicodedata.category(char)[0] in "LMN" else " " for char in normalize(query))
    return list(dict.fromkeys(word for word in clean.split() if len(word) > 1))[:16]


def effective_availability(record: SchemeData, today: date | None = None) -> str:
    today = today or datetime.now(UTC).date()
    if record.availability in {"OPEN", "ONGOING_CHANNEL"} and today - record.verified_on > timedelta(days=120):
        return "UNKNOWN"
    return record.availability


def assess(record: SchemeData, values: AssessmentInput) -> dict:
    conditions = []
    for rule in record.rules:
        actual = getattr(values, rule.field)
        expected = rule.expected
        if actual is None:
            outcome = "UNKNOWN"
        elif rule.operator == "at_most":
            outcome = "PASS" if actual <= expected else "FAIL"
        elif rule.operator == "at_least":
            outcome = "PASS" if actual >= expected else "FAIL"
        elif isinstance(actual, str) and isinstance(expected, str):
            outcome = "PASS" if normalize(actual) == normalize(expected) else "FAIL"
        else:
            outcome = "PASS" if actual == expected else "FAIL"
        conditions.append({**rule.model_dump(), "outcome": outcome})
    states = {item["outcome"] for item in conditions}
    availability = effective_availability(record)
    if availability in {"CLOSED", "MAINTENANCE"} or record.operational == "EXPIRED":
        status = "application_unavailable"
    elif "FAIL" in states:
        status = "does_not_meet_verified_conditions"
    elif "UNKNOWN" in states:
        status = "more_information_required"
    elif availability == "UNKNOWN" or record.operational == "UNCERTAIN" or not conditions:
        status = "manual_verification_required"
    else:
        status = "potentially_eligible"
    return {"scheme_id": record.id, "version": record.version, "status": status, "conditions": conditions,
            "missing": sorted({c["field"] for c in conditions if c["outcome"] == "UNKNOWN"}),
            "availability": availability}


def ingest(db: Session, records: list[SchemeData], *, publish: bool) -> dict:
    report = {"unchanged": 0, "published": 0, "pending_review": 0}
    for record in records:
        payload = record.model_dump(mode="json")
        checksum = sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        row = db.get(Scheme, record.id)
        if row and row.content_hash == checksum:
            report["unchanged"] += 1
            continue
        if not publish or record.review != "approved":
            report["pending_review"] += 1
            continue
        if row and record.version <= row.version:
            raise ValueError(f"Updated record {record.id} must increment its version")
        if row:
            db.delete(row)
            db.flush()
        db.add(Scheme(id=record.id, version=record.version, content_hash=checksum, payload=payload, published=True))
        db.flush()
        aliases = " ".join(alias for group in record.aliases.values() for alias in group)
        for evidence in record.evidence:
            db.add(SchemeSource(id=evidence.id, scheme_id=record.id, payload=evidence.model_dump(mode="json")))
        db.flush()
        for evidence in record.evidence:
            body = normalize(" ".join([record.name, aliases, record.benefit, evidence.summary, *record.beneficiaries]))
            db.add(Chunk(id=evidence.id, text=body))
        for rule in record.rules:
            db.add(SchemeRule(scheme_id=record.id, source_id=rule.evidence_id, payload=rule.model_dump()))
        report["published"] += 1
    db.add(IngestionRun(summary=report))
    db.commit()
    return report


def search(db: Session, query: str, *, vector=None, geography=None, category=None, availability=None) -> dict:
    base = (
        select(Chunk.id, Scheme.id.label("scheme"))
        .join(SchemeSource, SchemeSource.id == Chunk.id)
        .join(Scheme, Scheme.id == SchemeSource.scheme_id)
        .where(Scheme.published)
    )
    if geography:
        base = base.where(Scheme.payload["geography"].astext.in_(["India", geography]))
    if category:
        base = base.where(Scheme.payload["category"].astext == category)
    lexical, semantic = [], []
    words = tokens(query)
    if words:
        config = literal_column("'simple'::regconfig", REGCONFIG)
        document = func.to_tsvector(config, Chunk.text)
        term = func.to_tsquery(config, " | ".join(words))
        rank = func.ts_rank_cd(document, term)
        lexical = db.execute(base.where(document.op("@@")(term)).order_by(rank.desc(), Chunk.id).limit(40)).all()
    if vector is not None:
        distance = Chunk.embedding.cosine_distance(vector)
        semantic = db.execute(base.where(
            Chunk.embedding.is_not(None), Chunk.embedding_model == settings().gemini_embedding_model
        ).order_by(distance, Chunk.id).limit(40)).all()
    scores = {}
    for ranking in (lexical, semantic):
        for position, hit in enumerate(ranking, 1):
            scores[hit.id] = scores.get(hit.id, 0) + 1 / (60 + position)
    seen, results = set(), []
    for evidence_id in sorted(scores, key=lambda item: (-scores[item], item)):
        source = db.get(SchemeSource, evidence_id)
        if source.scheme_id in seen:
            continue
        record = SchemeData.model_validate(db.get(Scheme, source.scheme_id).payload)
        status = effective_availability(record)
        if availability and status != availability:
            continue
        seen.add(record.id)
        results.append({**record.model_dump(mode="json"), "availability": status, "matched_evidence_id": evidence_id})
        if len(results) == 5:
            break
    mode = "hybrid" if lexical and semantic else "semantic_only" if semantic else "lexical_only"
    return {"mode": mode, "results": results}
