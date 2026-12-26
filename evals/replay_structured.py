"""Replay the original release sample against saved synthetic checkpoint inputs."""
import argparse
import json
from pathlib import Path
from time import sleep

from dotenv import dotenv_values
from langgraph.checkpoint.postgres import PostgresSaver
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import Conversation, User, engine
from app.provider import ProviderError, generate
from app.schemas import Extraction
from app.workflows import INSTRUCTIONS, build_graph, run_generation
from release_probe import FAILED_ENGLISH_PROMPT

ROOT = Path(__file__).resolve().parents[1]
SECOND_ENGLISH_PROMPT = (
    "Output language: English. Extract only supplied synthetic information. Required fields: broad state, "
    "rural/urban/semi_urban, skills, experience, capital INR, interests, resources, hours per week and constraints. "
    "Use the requested language code. When information is missing ask one concise question covering the gaps. "
    "Return a complete profile or one follow-up question; never infer a missing answer.\n"
    "Synthetic founder in rural Maharashtra, pickling skills, two years of food prep experience, capital INR 18000, "
    "interest in millet snacks, shared kitchen, 12 hours per week, no refrigerator."
)


def original_cases():
    personas = [
        (".env.live-eval", "LIVE_HANDLE", 13), (".env.restart-check", "RESTART_HANDLE", 1),
    ]
    with Session(engine()) as db, PostgresSaver.from_conn_string(settings().checkpoint_database_url) as saver:
        graph = build_graph(saver)
        output = []
        for file, key, count in personas:
            handle = dotenv_values(ROOT / file)[key]
            rows = db.scalars(select(Conversation).join(User, User.id == Conversation.user_id).where(
                User.handle == handle, User.demo, Conversation.status == "complete",
            ).order_by(Conversation.created_at, Conversation.id).limit(count)).all()
            if len(rows) != count:
                raise SystemExit(f"Expected {count} completed synthetic checkpoints for {key}")
            for row in rows:
                config = {"configurable": {"thread_id": str(row.id)}}
                state = graph.get_state(config).values
                if state.get("intent") != row.workflow or state.get("output") is None:
                    raise SystemExit("Original checkpoint input is unavailable")
                original = state["context"]
                label = f"{state['language']}:{state['intent']}"
                if kind := original.get("artifact_kind"):
                    label += ":" + kind
                output.append((label, {**state, "subject": "release-structured-replay"}))
        return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--confirm-free-tier", action="store_true", required=True)
    parser.parse_args()
    cases = original_cases()
    expected = {"artifact": 6, "onboarding": 2, "opportunities": 1, "market": 1, "scheme": 1,
                "roadmap": 1, "assistant": 1, "adapt": 1}
    if {intent: sum(state["intent"] == intent for _, state in cases) for intent in INSTRUCTIONS} != expected:
        raise SystemExit("Stored cases do not match the original sample")
    english = [("en:original-short-probe", FAILED_ENGLISH_PROMPT), ("en:original-guided-probe", SECOND_ENGLISH_PROMPT)]
    counts = {"valid": 0}
    for index, (label, case) in enumerate(english + cases):
        if index and index % 3 == 0:
            sleep(60)
        try:
            if isinstance(case, str):
                data = generate("release-structured-replay", "onboarding", case, Extraction)
                detail = "profile" if data.profile else "follow_up"
            else:
                output = run_generation(case)["output"]
                detail = output if case["intent"] == "scheme" else case["language"]
            result = "valid"
        except ProviderError as error:
            result, detail = error.category, None
        counts[result] = counts.get(result, 0) + 1
        print(json.dumps({"case": label, "outcome": result, "detail": detail}, ensure_ascii=True), flush=True)
    print(json.dumps(counts), flush=True)


if __name__ == "__main__":
    main()
