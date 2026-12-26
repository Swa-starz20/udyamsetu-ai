import csv
from decimal import Decimal
from io import StringIO
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import Field
from sqlalchemy import Numeric, func, select

from .auth import Db, Principal
from .config import settings
from .db import Artifact, Conversation, FinancialModel, FounderProfile, MarketExperiment, MarketObservation
from .db import Message, Roadmap, RoadmapTask, SchemeAssessment, Transaction, User, Venture
from .finance import FinanceInput, amount, simulate
from .knowledge import AssessmentInput, Scheme, SchemeData, assess, effective_availability, search
from .provider import ProviderError, embedding, review_text
from .schemas import ArtifactKind, Input, Language, Paragraph, Profile, Short, TransactionInput
from .workflows import Intent, invoke

router = APIRouter()


def owned(db: Db, user: User, venture_id: UUID, *, lock: bool = False) -> Venture:
    query = select(Venture).where(Venture.user_id == user.id, Venture.id == venture_id)
    venture = db.scalar(query.with_for_update() if lock else query)
    if venture is None:
        raise HTTPException(404, "venture_not_found")
    return venture


def profile_of(db, user):
    return db.scalar(select(FounderProfile).where(FounderProfile.user_id == user.id))


def serialize(row):
    return {"id": str(row.id), "created_at": row.created_at.isoformat(), **row.payload}


def records(db, model, venture_id, limit=30):
    return db.scalars(select(model).where(model.venture_id == venture_id)
                      .order_by(model.created_at.desc(), model.id.desc()).limit(limit)).all()


def saved(db, model, venture_id):
    return [serialize(row) for row in records(db, model, venture_id)]


def store(db, model, venture_id, payload, **values):
    row = model(venture_id=venture_id, payload=payload, **values)
    db.add(row)
    db.flush()
    return serialize(row)


def venture_json(row):
    return {"id": str(row.id), "name": row.name, "context": row.context, "created_at": row.created_at.isoformat()}


def conversation_json(row):
    return {"id": str(row.id), "workflow": row.workflow, "status": row.status, "result": row.result}


def roadmap_payload(db, row):
    output = serialize(row)
    output["previous_id"] = str(row.previous_id) if row.previous_id else None
    tasks = db.scalars(select(RoadmapTask).where(RoadmapTask.roadmap_id == row.id)).all()
    output["tasks"] = sorted(
        [{**serialize(task), "completed": task.completed} for task in tasks], key=lambda task: (task["day"], task["title"]),
    )
    return output


def save_roadmap(db, venture_id, output, previous=None):
    record = Roadmap(venture_id=venture_id, payload={"change_summary": output["change_summary"]},
                     previous_id=previous.id if previous else None)
    db.add(record)
    db.flush()
    for task in output["tasks"]:
        db.add(RoadmapTask(roadmap_id=record.id, payload=task))
    db.flush()
    return roadmap_payload(db, record)


def transaction_totals(db, venture_id):
    kind = Transaction.payload["kind"].astext.label("kind")
    totals = db.execute(
        select(kind, func.sum(Transaction.payload["amount"].astext.cast(Numeric)))
        .where(Transaction.venture_id == venture_id).group_by("kind")
    ).all()
    indexed = dict(totals)
    return {"sales": amount(indexed.get("sale", Decimal(0))), "expenses": amount(indexed.get("expense", Decimal(0)))}


@router.get("/founder")
def founder(db: Db, user: Principal):
    row = profile_of(db, user)
    return {"attributes": row.attributes, "revision": row.revision} if row else None


class ConfirmedProfile(Input):
    profile: Profile
    confirmed: bool


def validate_profile(profile):
    for field in ("region", "skills", "experience", "interests", "resources", "constraints"):
        review_text(getattr(profile, field))


def put_profile(db, user, profile):
    db.scalar(select(User.id).where(User.id == user.id).with_for_update())
    existing = profile_of(db, user)
    if existing:
        existing.attributes = profile.model_dump(mode="json")
        existing.revision += 1
    else:
        db.add(FounderProfile(user_id=user.id, attributes=profile.model_dump(mode="json")))


@router.put("/founder")
def save_founder(data: ConfirmedProfile, db: Db, user: Principal):
    if not data.confirmed:
        raise HTTPException(422, "confirmation_required")
    validate_profile(data.profile)
    put_profile(db, user, data.profile)
    db.commit()
    return founder(db, user)


class NewVenture(Input):
    name: Annotated[str, Field(min_length=2, max_length=120)] | None = None
    opportunity_thread: UUID | None = None
    opportunity_index: Annotated[int, Field(ge=0, le=2)] = 0


@router.get("/ventures")
def ventures(db: Db, user: Principal):
    return [venture_json(row) for row in db.scalars(select(Venture).where(Venture.user_id == user.id).order_by(
        Venture.created_at.desc(), Venture.id.desc(),
    ).limit(50))]


@router.post("/ventures", status_code=201)
def create_venture(data: NewVenture, db: Db, user: Principal):
    if not profile_of(db, user):
        raise HTTPException(409, "founder_profile_required")
    context = {}
    if data.opportunity_thread:
        row = db.scalar(select(Conversation).where(
            Conversation.id == data.opportunity_thread, Conversation.user_id == user.id,
            Conversation.workflow == "opportunities", Conversation.status == "complete",
        ))
        if row is None:
            raise HTTPException(404, "opportunity_not_found")
        context = row.result["items"][data.opportunity_index]
    name = (context.get("name") or data.name or "").strip()
    if not 2 <= len(name) <= 120:
        raise HTTPException(422, "venture_name_required")
    review_text(name)
    row = Venture(user_id=user.id, name=name, context=context)
    db.add(row)
    db.commit()
    return venture_json(row)


@router.get("/ventures/{venture_id}/workspace")
def workspace(venture_id: UUID, db: Db, user: Principal):
    venture = owned(db, user, venture_id)
    roadmaps = records(db, Roadmap, venture_id)
    observations = records(db, MarketObservation, venture_id)
    return {
        "venture": venture_json(venture),
        "finance": saved(db, FinancialModel, venture_id),
        "experiments": saved(db, MarketExperiment, venture_id),
        "observations": [{**serialize(row), "experiment_id": str(row.experiment_id) if row.experiment_id else None}
                         for row in observations],
        "assessments": saved(db, SchemeAssessment, venture_id),
        "artifacts": saved(db, Artifact, venture_id),
        "roadmaps": [roadmap_payload(db, row) for row in roadmaps],
        "transactions": saved(db, Transaction, venture_id),
        "totals": transaction_totals(db, venture_id),
    }


@router.post("/ventures/{venture_id}/finance")
def run_finance(venture_id: UUID, data: FinanceInput, db: Db, user: Principal, save: bool = False):
    owned(db, user, venture_id)
    result = {"inputs": data.model_dump(mode="json"), "results": simulate(data)}
    if save:
        result = store(db, FinancialModel, venture_id, result)
        db.commit()
    return result


class Observation(Input):
    experiment_id: UUID | None = None
    result: Paragraph
    reached_criterion: bool | None = None
    synthetic: bool


@router.post("/ventures/{venture_id}/observations", status_code=201)
def observe(venture_id: UUID, data: Observation, db: Db, user: Principal):
    owned(db, user, venture_id)
    if data.experiment_id and not db.scalar(select(MarketExperiment.id).where(
        MarketExperiment.id == data.experiment_id, MarketExperiment.venture_id == venture_id,
    )):
        raise HTTPException(404, "experiment_not_found")
    if not data.synthetic:
        raise HTTPException(422, "synthetic_required")
    review_text(data.result)
    payload = data.model_dump(mode="json", exclude={"experiment_id", "synthetic"})
    result = store(db, MarketObservation, venture_id, {**payload, "source": "founder_observation"},
                   experiment_id=data.experiment_id)
    db.commit()
    return result


@router.get("/schemes")
def schemes(db: Db, user: Principal, q: str = Query("", max_length=180), geography: str | None = None,
            category: str | None = None, availability: str | None = None):
    if not q.strip():
        output = []
        for row in db.scalars(select(Scheme).where(Scheme.published).order_by(Scheme.id).limit(50)):
            record = SchemeData.model_validate(row.payload)
            status = effective_availability(record)
            if geography and record.geography not in ("India", geography):
                continue
            if category and record.category != category or availability and status != availability:
                continue
            output.append({**row.payload, "availability": status})
        return {"mode": "browse", "results": output}
    vector = None
    if settings().ai_enabled:
        try:
            review_text(q)
            # Semantic mode is limited to curated public vocabulary. Private free text stays local.
            public = any(q.casefold() == alias.casefold() for row in db.scalars(select(Scheme).where(Scheme.published))
                         for group in row.payload["aliases"].values() for alias in group)
            if public:
                vector = embedding(q, str(user.id))
        except ProviderError:
            pass
    return search(db, q, vector=vector, geography=geography, category=category, availability=availability)


@router.post("/ventures/{venture_id}/schemes/{scheme_id}/assess")
def assess_scheme(venture_id: UUID, scheme_id: str, data: AssessmentInput, db: Db, user: Principal):
    owned(db, user, venture_id)
    row = db.get(Scheme, scheme_id)
    if row is None or not row.published:
        raise HTTPException(404, "scheme_not_found")
    result = store(db, SchemeAssessment, venture_id, assess(SchemeData.model_validate(row.payload), data))
    db.commit()
    return result


class EditArtifact(Input):
    sections: list[Paragraph] = Field(min_length=1, max_length=8)


def record_for(db, model, venture_id, resource_id):
    row = db.scalar(select(model).where(model.venture_id == venture_id, model.id == resource_id))
    if row is None:
        raise HTTPException(404, "record_not_found")
    return row


@router.put("/ventures/{venture_id}/artifacts/{artifact_id}")
def edit_artifact(venture_id: UUID, artifact_id: UUID, data: EditArtifact, db: Db, user: Principal):
    owned(db, user, venture_id)
    row = record_for(db, Artifact, venture_id, artifact_id)
    row.payload = {**row.payload, "sections": data.sections, "origin": "founder_edited"}
    db.commit()
    return serialize(row)


def csv_response(filename, header, rows):
    def safe(cell):
        value = str(cell)
        return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) and not isinstance(cell, Decimal) else value
    stream = StringIO()
    writer = csv.writer(stream)
    writer.writerow(header)
    writer.writerows([safe(cell) for cell in row] for row in rows)
    return Response("\ufeff" + stream.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.get("/ventures/{venture_id}/finance/{model_id}/export")
def export_finance(venture_id: UUID, model_id: UUID, db: Db, user: Principal):
    owned(db, user, venture_id)
    row = record_for(db, FinancialModel, venture_id, model_id)
    scenarios = row.payload["results"]["scenarios"]
    fields = ("revenue", "variable_cost", "operating_profit", "closing_cash")
    return csv_response("finance.csv", ("scenario", "origin", *fields), [
        (name, row.payload["inputs"][name]["origin"], *(Decimal(result[field]) for field in fields))
        for name, result in scenarios.items()
    ])


@router.get("/ventures/{venture_id}/transactions/export")
def export_transactions(venture_id: UUID, db: Db, user: Principal):
    owned(db, user, venture_id)
    rows = db.scalars(select(Transaction).where(Transaction.venture_id == venture_id)
                      .order_by(Transaction.created_at, Transaction.id)).yield_per(200)
    return csv_response("transactions.csv", ("date", "type", "label", "INR"), (
        (row.created_at.isoformat(), row.payload["kind"], row.payload["label"], Decimal(row.payload["amount"]))
        for row in rows
    ))


@router.get("/ventures/{venture_id}/artifacts/{artifact_id}/export")
def export_artifact(venture_id: UUID, artifact_id: UUID, db: Db, user: Principal):
    owned(db, user, venture_id)
    artifact = record_for(db, Artifact, venture_id, artifact_id).payload
    sections = [artifact["title"], *artifact["sections"]]
    if projection := artifact.get("projection"):
        sections += [f"{key}: INR {value}" for key, value in projection.items()]
    return Response("\n\n".join(sections), media_type="text/plain",
                    headers={"Content-Disposition": 'attachment; filename="launch-document.txt"'})


class TaskUpdate(Input):
    completed: bool


@router.patch("/ventures/{venture_id}/roadmaps/{roadmap_id}/tasks/{task_id}")
def update_task(venture_id: UUID, roadmap_id: UUID, task_id: UUID, data: TaskUpdate, db: Db, user: Principal):
    owned(db, user, venture_id, lock=True)
    record_for(db, Roadmap, venture_id, roadmap_id)
    task = db.scalar(select(RoadmapTask).where(RoadmapTask.id == task_id, RoadmapTask.roadmap_id == roadmap_id))
    if task is None:
        raise HTTPException(404, "task_not_found")
    task.completed = data.completed
    db.commit()
    return {"id": str(task.id), "completed": task.completed}


@router.post("/ventures/{venture_id}/transactions", status_code=201)
def add_transaction(venture_id: UUID, data: TransactionInput, db: Db, user: Principal):
    owned(db, user, venture_id)
    result = store(db, Transaction, venture_id, {**data.model_dump(mode="json"), "origin": "actual"})
    db.commit()
    return result


class NewWorkflow(Input):
    intent: Intent
    language: Language
    synthetic: bool
    venture_id: UUID | None = None
    question: Paragraph | None = None
    previous_thread: UUID | None = None
    artifact_kind: ArtifactKind | None = None


def conversation(db, user, thread, *, lock=False):
    query = select(Conversation).where(Conversation.id == thread, Conversation.user_id == user.id)
    row = db.scalar(query.with_for_update() if lock else query)
    if row is None:
        raise HTTPException(404, "conversation_not_found")
    return row


def evidence_context(db, query):
    result = search(db, query)
    return [{"id": ref["id"], "summary": ref["summary"]}
            for scheme in result["results"] for ref in scheme["evidence"]][:12]


def compact_market(db, venture_id):
    return [{"result": row.payload["result"][:250], "reached": row.payload["reached_criterion"]}
            for row in records(db, MarketObservation, venture_id, limit=4)]


def run_context(db, user, venture, data):
    profile = profile_of(db, user)
    attributes = profile.attributes if profile else {}
    if not venture:
        return {"founder": attributes} if data.intent == "opportunities" else {}
    context = {"venture": venture.name}
    for field in ("fit", "next_step"):
        if field in venture.context:
            context[field] = venture.context[field][:400]
    if data.intent in {"market", "roadmap", "adapt"}:
        context["observations"] = compact_market(db, venture.id)
    if data.intent in {"roadmap", "adapt", "assistant"}:
        roadmaps = records(db, Roadmap, venture.id, limit=1)
        context["actuals"] = transaction_totals(db, venture.id)
        if roadmaps:
            current = roadmap_payload(db, roadmaps[0])
            context["task_progress"] = [{"title": task["title"], "completed": task["completed"]}
                                        for task in current["tasks"]]
        if data.intent == "adapt" and not roadmaps:
            raise HTTPException(409, "roadmap_required")
    if data.intent in {"roadmap", "adapt"}:
        # Only attach public evidence, without sending the founder's eligibility answers.
        for assessment in records(db, SchemeAssessment, venture.id, limit=4):
            scheme = db.get(Scheme, assessment.payload["scheme_id"])
            if scheme and scheme.published:
                record = SchemeData.model_validate(scheme.payload)
                context["reviewed_opportunity"] = {
                    "name": record.name, "availability": effective_availability(record),
                    "evidence_id": record.evidence[0].id,
                }
                break
    if data.intent == "artifact":
        context["artifact_kind"] = data.artifact_kind
    if data.intent == "assistant":
        context = {"tools": {
            "get_founder_context": attributes,
            "get_venture_progress": context,
            "get_financial_summary": {"saved": bool(records(db, FinancialModel, venture.id, limit=1))},
            "get_scheme_evidence": evidence_context(db, data.question or venture.name),
        }}
    if data.intent == "scheme":
        evidence = evidence_context(db, data.question or venture.name)
        if not evidence:
            raise HTTPException(422, "evidence_unavailable")
        context["evidence"] = evidence
    return context


def save_generated(db, user, row, data, output):
    if data.intent == "market":
        experiments = [store(db, MarketExperiment, row.venture_id, {**item, "source": "ai_hypothesis"})
                       for item in output["experiments"]]
        return {**output, "experiments": experiments, "source": "ai_hypothesis"}
    if data.intent == "artifact":
        finance = records(db, FinancialModel, row.venture_id, limit=1)
        result = {"kind": data.artifact_kind, **output, "origin": "ai_draft", "language": data.language}
        if finance and data.artifact_kind in {"business_plan", "funding_proposal"}:
            estimate = finance[0].payload["results"]["scenarios"]["realistic"]
            result["projection"] = {key: estimate[key] for key in ("revenue", "operating_profit", "closing_cash")}
            result["financial_model_id"] = str(finance[0].id)
        return store(db, Artifact, row.venture_id, result)
    if data.intent == "roadmap":
        owned(db, user, row.venture_id, lock=True)
        if records(db, Roadmap, row.venture_id, limit=1):
            raise HTTPException(409, "adapt_existing_roadmap")
        return save_roadmap(db, row.venture_id, output)
    return output


@router.get("/workflows")
def workflows(db: Db, user: Principal):
    query = select(Conversation).where(Conversation.user_id == user.id).order_by(Conversation.created_at.desc()).limit(30)
    return [conversation_json(row) for row in db.scalars(query)]


@router.post("/workflows")
def start_workflow(data: NewWorkflow, db: Db, user: Principal):
    if not data.synthetic or not user.demo:
        raise HTTPException(422, "synthetic_required")
    if not settings().ai_enabled:
        raise ProviderError("ai_unavailable")
    question = data.question or ""
    if question:
        review_text(question)
    venture = owned(db, user, data.venture_id) if data.venture_id else None
    if data.intent not in {"onboarding", "opportunities"} and venture is None:
        raise HTTPException(422, "venture_required")
    if data.intent == "opportunities" and not profile_of(db, user):
        raise HTTPException(409, "founder_profile_required")
    if data.intent == "artifact" and not data.artifact_kind:
        raise HTTPException(422, "artifact_type_required")
    context = run_context(db, user, venture, data)
    if data.previous_thread and data.intent == "onboarding":
        previous = conversation(db, user, data.previous_thread)
        if previous.workflow != "onboarding" or previous.status != "follow_up":
            raise HTTPException(409, "follow_up_unavailable")
        messages = db.scalars(select(Message).where(
            Message.conversation_id == previous.id, Message.role == "founder"
        )).all()
        context["earlier_synthetic_input"] = [message.payload["text"] for message in messages][:1]
    row = Conversation(user_id=user.id, venture_id=venture.id if venture else None,
                       workflow=data.intent, status="running")
    db.add(row)
    db.flush()
    if question:
        combined = "\n".join([*context.get("earlier_synthetic_input", []), question])
        db.add(Message(conversation_id=row.id, role="founder", payload={"text": combined[-2500:]}))
    db.commit()
    state = {
        "subject": str(user.id), "thread": str(row.id), "intent": data.intent,
        "venture": str(venture.id) if venture else "", "language": data.language, "context": context,
        "question": question, "evidence_ids": [item["id"] for item in context.get("evidence", [])],
    }
    try:
        result = invoke(str(row.id), state)
        output = result["output"]
        if result.get("__interrupt__"):
            row.status = "pending_confirmation"
            if data.intent == "adapt":
                current = records(db, Roadmap, venture.id, limit=1)
                output = {**output, "previous_roadmap_id": str(current[0].id)}
            row.result = output
        else:
            row.status = "follow_up" if data.intent == "onboarding" and output.get("question") else "complete"
            row.result = save_generated(db, user, row, data, output)
        db.add(Message(conversation_id=row.id, role="assistant", payload={"status": row.status, "output": row.result}))
        db.commit()
    except (HTTPException, ProviderError):
        db.rollback()
        row.status = "failed"
        db.commit()
        raise
    return conversation_json(row)


class Approval(Input):
    approved: bool


@router.post("/workflows/{thread}/confirmation")
def confirm_workflow(thread: UUID, data: Approval, db: Db, user: Principal):
    row = conversation(db, user, thread, lock=True)
    if row.status != "pending_confirmation":
        raise HTTPException(409, "confirmation_unavailable")
    previous = None
    if row.workflow == "adapt":
        owned(db, user, row.venture_id, lock=True)
        current = records(db, Roadmap, row.venture_id, limit=1)
        previous = current[0] if current else None
        if not previous or str(previous.id) != row.result["previous_roadmap_id"]:
            raise HTTPException(409, "roadmap_changed")
    outcome = invoke(str(row.id), approval=data.approved)
    if bool(outcome.get("confirmed")) != data.approved:
        raise HTTPException(409, "confirmation_conflict")
    row.status = "complete" if data.approved else "declined"
    if data.approved and row.workflow == "onboarding":
        profile = Profile.model_validate(outcome["output"]["profile"])
        validate_profile(profile)
        put_profile(db, user, profile)
    if data.approved and row.workflow == "adapt":
        row.result = save_roadmap(db, row.venture_id, outcome["output"], previous)
    db.commit()
    return conversation_json(row)
