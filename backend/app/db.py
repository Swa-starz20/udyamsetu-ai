from functools import lru_cache
from uuid import UUID, uuid4
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint, create_engine, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from .config import settings


class Base(DeclarativeBase):
    pass


class Record:
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class User(Record, Base):
    __tablename__ = "users"

    handle: Mapped[str] = mapped_column(String(32), unique=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    demo: Mapped[bool] = mapped_column(default=True)


class AuthSession(Record, Base):
    __tablename__ = "auth_sessions"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    csrf_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class FounderProfile(Record, Base):
    __tablename__ = "founder_profiles"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    attributes: Mapped[dict] = mapped_column(JSONB)


class Venture(Record, Base):
    __tablename__ = "ventures"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    context: Mapped[dict] = mapped_column(JSONB)


class Conversation(Record, Base):
    __tablename__ = "conversations"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    venture_id: Mapped[UUID | None] = mapped_column(ForeignKey("ventures.id", ondelete="CASCADE"))
    workflow: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(20))
    result: Mapped[dict | None] = mapped_column(JSONB)


class Message(Record, Base):
    __tablename__ = "messages"

    conversation_id: Mapped[UUID] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(String(12))
    payload: Mapped[dict] = mapped_column(JSONB)


class VentureRecord(Record):
    venture_id: Mapped[UUID] = mapped_column(ForeignKey("ventures.id", ondelete="CASCADE"), index=True)
    payload: Mapped[dict] = mapped_column(JSONB)


class FinancialModel(VentureRecord, Base):
    __tablename__ = "financial_models"


class MarketExperiment(VentureRecord, Base):
    __tablename__ = "market_experiments"


class MarketObservation(VentureRecord, Base):
    __tablename__ = "market_observations"

    experiment_id: Mapped[UUID | None] = mapped_column(ForeignKey("market_experiments.id", ondelete="CASCADE"))


class SchemeAssessment(VentureRecord, Base):
    __tablename__ = "scheme_assessments"


class Artifact(VentureRecord, Base):
    __tablename__ = "generated_artifacts"


class Roadmap(VentureRecord, Base):
    __tablename__ = "roadmaps"

    previous_id: Mapped[UUID | None] = mapped_column(ForeignKey("roadmaps.id"))


class RoadmapTask(Record, Base):
    __tablename__ = "roadmap_tasks"

    roadmap_id: Mapped[UUID] = mapped_column(ForeignKey("roadmaps.id", ondelete="CASCADE"), index=True)
    payload: Mapped[dict] = mapped_column(JSONB)
    completed: Mapped[bool] = mapped_column(default=False)


class Transaction(VentureRecord, Base):
    __tablename__ = "business_transactions"


class UsageCounter(Base):
    __tablename__ = "usage_counters"

    scope: Mapped[str] = mapped_column(String(100), primary_key=True)
    window: Mapped[str] = mapped_column(String(32), primary_key=True)
    requests: Mapped[int] = mapped_column(default=0)
    tokens: Mapped[int] = mapped_column(default=0)


class AiRunEvent(Record, Base):
    __tablename__ = "ai_run_events"

    workflow: Mapped[str] = mapped_column(String(32))
    model: Mapped[str] = mapped_column(String(80))
    details: Mapped[dict] = mapped_column(JSONB)


@lru_cache
def engine():
    return create_engine(settings().database_url, pool_pre_ping=True, hide_parameters=True)


def session():
    with Session(engine()) as db:
        yield db
