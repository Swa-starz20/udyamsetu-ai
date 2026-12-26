import json
from typing import Literal, TypedDict

from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from .config import settings
from .provider import ProviderError, generate, review_text, select_tool
from .schemas import ArtifactText, AssistantAnswer, EnglishFundingNarrative, Extraction, MarketPlan, Opportunities, RoadmapPlan, SchemeExplanation

Intent = Literal["onboarding", "opportunities", "market", "artifact", "roadmap", "adapt", "assistant", "scheme"]


class State(TypedDict, total=False):
    subject: str
    venture: str
    thread: str
    language: str
    intent: Intent
    context: dict
    question: str
    stage: str
    missing: list[str]
    evidence_ids: list[str]
    tool_results: dict
    artifact_refs: list[str]
    confirmed: bool
    steps: int
    output: dict
    error: str
    status_code: int


def preprocess(state: State):
    if question := state.get("question"):
        review_text(question)
    return {"stage": "route", "steps": 1}


def choose_tool(state: State):
    tool = select_tool(state["subject"], state.get("question", ""))
    return {
        "tool_results": {tool: state["context"].get("tools", {}).get(tool, {})},
        "stage": "tool_selected", "steps": 2,
    }


INSTRUCTIONS = {
    "onboarding": (
        Extraction,
        "Extract only supplied synthetic information. Required fields: broad state, rural/urban/semi_urban, "
        "skills, experience, capital INR, interests, resources, hours per week and constraints. "
        "Use the requested language code. When information is missing ask one concise question covering the gaps. "
        "Return both keys. For a complete profile set question to null. For a follow-up set profile to null. "
        "Never infer a missing answer.",
    ),
    "opportunities": (
        Opportunities, "Suggest exactly three viable, distinct venture ideas within the founder's resources and constraints.",
    ),
    "market": (
        MarketPlan, "Develop market hypotheses and low-cost experiments for this venture. Each success criterion "
        "must be measurable. Incorporate recorded observations as founder notes, without treating them as verified statistics.",
    ),
    "artifact": (
        ArtifactText, "Draft the requested launch artifact. Use plain text sections, no URLs or financial figures. "
        "For compliance, create questions to verify with official authorities. For funding, treat product safety, "
        "nutrition, shelf life and demand as assumptions to validate unless documented in the supplied facts. "
        "Saved finance is appended separately.",
    ),
    "roadmap": (
        RoadmapPlan, "Build a 30-day launch roadmap covering all seven phases, including a day-30 improvement task. "
        "Include low-cost actions, measurable outcomes and milestone flags. If a reviewed government opportunity "
        "is supplied, make formalization include reviewing its official evidence and checking current availability. "
        "Treat obligations as questions to verify. Cite no specific government benefit or eligibility conclusion.",
    ),
    "adapt": (
        RoadmapPlan, "Propose a replacement 30-day roadmap using the current plan and recorded activity; explain the "
        "consequential changes. Use the recorded observations to explain at least one change when available. "
        "If a reviewed government opportunity is supplied, include reviewing its official evidence and checking "
        "current availability. Treat obligations as questions to verify. Include all seven phases and a day-30 "
        "improvement task. Keep actual historical facts unchanged.",
    ),
    "assistant": (
        AssistantAnswer, "Answer using the authorized read-only tool result. Give practical next actions and mark uncertainty. "
        "Government benefits, official links and financial projections are displayed separately.",
    ),
    "scheme": (
        SchemeExplanation, "Use only provided evidence IDs, and explain how to use the reviewed cards. Do not restate "
        "benefit amounts, deadlines, application status, or eligibility criteria. Point to evidence without adding facts.",
    ),
}


def run_generation(state: State):
    intent = state["intent"]
    schema, goal = INSTRUCTIONS[intent]
    language = {"en": "English", "hi": "Hindi", "mr": "Marathi"}[state["language"]]
    context = state.get("tool_results", state["context"])
    if intent == "artifact" and state["language"] == "en" and context.get("artifact_kind") == "funding_proposal":
        schema = EnglishFundingNarrative
        goal = (
            "Draft the proposed venture, use of funds and market testing in plain English. Omit URLs and financial "
            "figures. Leave out shelf life, storage conditions, refrigeration, nutrition, health benefits and decisions "
            "about awarding funds. The app adds a separate section covering these assumptions and the saved projections."
        )
    prompt = (
        f"Output language: {language}. Workflow: {intent}. {goal}\n"
        "Synthetic input JSON:\n" + json.dumps(
            {"context": context, "question": state.get("question", "")}, ensure_ascii=False,
        )
    )
    generated = generate(state["subject"], intent, prompt, schema)
    if isinstance(generated, EnglishFundingNarrative):
        output = generated.reviewed_narrative()
        output["sections"].append(
            "Assumptions to validate: test shelf life and food safety under the intended storage conditions, "
            "including whether refrigeration is needed. Verify any nutrition claims for the finished product before "
            "using them. Funding approval is not guaranteed and depends on the funder's independent decision."
        )
    else:
        output = generated.model_dump(mode="json")
    if intent == "onboarding" and output.get("profile"):
        output["profile"]["language"] = state["language"]
    if intent == "scheme" and not set(output["evidence_ids"]) <= set(state.get("evidence_ids", [])):
        raise ProviderError("ai_invalid_evidence", 502)
    return {"output": output, "stage": "generated", "steps": state["steps"] + 1}


def confirm(state: State):
    approved = interrupt({"intent": state["intent"], "proposal": state["output"]})
    return {"confirmed": approved is True, "stage": "confirmed" if approved is True else "declined",
            "steps": state["steps"] + 1}


def build_graph(checkpointer):
    graph = StateGraph(State)
    graph.add_node("preprocess", preprocess)
    graph.add_node("choose_tool", choose_tool)
    for intent in INSTRUCTIONS:
        graph.add_node(intent, run_generation)
    graph.add_node("confirmation", confirm)
    graph.add_edge(START, "preprocess")
    graph.add_conditional_edges(
        "preprocess", lambda state: "choose_tool" if state["intent"] == "assistant" else state["intent"],
        {**{name: name for name in INSTRUCTIONS}, "choose_tool": "choose_tool"},
    )
    graph.add_edge("choose_tool", "assistant")
    graph.add_conditional_edges(
        "onboarding", lambda state: "confirmation" if state["output"]["profile"] else END,
        {"confirmation": "confirmation", END: END},
    )
    graph.add_edge("adapt", "confirmation")
    for intent in INSTRUCTIONS.keys() - {"onboarding", "adapt"}:
        graph.add_edge(intent, END)
    graph.add_edge("confirmation", END)
    return graph.compile(checkpointer=checkpointer)


def invoke(thread: str, state: State | None = None, approval: bool | None = None):
    with PostgresSaver.from_conn_string(settings().checkpoint_database_url) as checkpointer:
        graph = build_graph(checkpointer)
        config = {"configurable": {"thread_id": thread}, "recursion_limit": 8}
        if state is not None:
            return graph.invoke(state, config)
        saved = graph.get_state(config)
        if saved.next:
            return graph.invoke(Command(resume=approval), config)
        return saved.values
