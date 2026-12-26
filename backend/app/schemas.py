import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from .finance import Money

Short = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
Paragraph = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1500)]
Language = Literal["en", "hi", "mr"]
ArtifactKind = Literal["business_plan", "funding_proposal", "compliance", "product_description", "catalog", "promotion"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Profile(Input):
    language: Language
    region: Short
    setting: Literal["rural", "urban", "semi_urban"]
    skills: Short
    experience: Short
    capital: Money
    interests: Short
    resources: Short
    weekly_hours: int = Field(ge=1, le=100)
    constraints: Short


class Opportunity(Input):
    name: Short
    fit: Paragraph
    assumptions: list[Short] = Field(min_length=1, max_length=5)
    resources: list[Short] = Field(min_length=1, max_length=5)
    risks: list[Short] = Field(min_length=1, max_length=5)
    next_step: Paragraph


class Opportunities(Input):
    items: list[Opportunity] = Field(min_length=3, max_length=3)


class Extraction(Input):
    """Return both keys with exactly one non-null value."""

    profile: Profile | None = Field(description="A complete profile, or null when asking any follow-up question.")
    question: Short | None = Field(description="A question about missing information, or null when returning a profile.")

    @model_validator(mode="after")
    def result_or_question(self):
        if (self.profile is None) == (self.question is None):
            raise ValueError("Return either a full profile or a follow-up question")
        return self


class Experiment(Input):
    hypothesis: Short
    experiment: Paragraph
    resources: Short
    days: int = Field(ge=1, le=30)
    success_criterion: Short
    expected_learning: Short


class MarketPlan(Input):
    customers: list[Short] = Field(min_length=1, max_length=5)
    customer_needs: list[Short] = Field(min_length=1, max_length=5)
    pricing_assumptions: list[Short] = Field(min_length=1, max_length=5)
    distribution_assumptions: list[Short] = Field(min_length=1, max_length=5)
    risks: list[Short] = Field(min_length=1, max_length=5)
    competitive_questions: list[Short] = Field(min_length=1, max_length=5)
    experiments: list[Experiment] = Field(min_length=1, max_length=5)


class Task(Input):
    day: int = Field(ge=1, le=30)
    phase: Literal["preparation", "validation", "finance", "setup", "formalization", "launch", "improvement"]
    title: Short
    action: Paragraph
    milestone: bool


class RoadmapPlan(Input):
    change_summary: Short
    tasks: list[Task] = Field(min_length=7, max_length=15)

    @model_validator(mode="after")
    def covers_launch(self):
        if len({task.phase for task in self.tasks}) != 7 or max(task.day for task in self.tasks) != 30:
            raise ValueError("Cover all seven phases through day 30")
        return self


class TransactionInput(Input):
    kind: Literal["sale", "expense"]
    amount: Money = Field(gt=0)
    label: Short


class ArtifactText(Input):
    title: Short
    sections: list[Paragraph] = Field(min_length=1, max_length=8)


_FUNDING_UNVERIFIED = re.compile(
    r"shelf[\s-]*(?:life|stab)|refrigerat|\bstorage\b|room temperature|cold[\s-]*chain|"
    r"nutriti|\bhealthy\b|\bhealth benefits?\b|\b(?:approv\w*|guarantee\w*|assur\w*|sanction\w*)\b|"
    r"\b(?:will receive|will secure funding|will be awarded|funding is secured)\b",
    flags=re.IGNORECASE,
)


class EnglishFundingNarrative(ArtifactText):
    """Draft the venture and funding use. The app adds projections and validation assumptions."""

    sections: list[Paragraph] = Field(min_length=1, max_length=7)

    def reviewed_narrative(self) -> dict:
        # Reserve these topics for the app-authored assumptions, even if the model puts them in its draft.
        title = "Funding proposal" if _FUNDING_UNVERIFIED.search(self.title) else self.title
        sections = [section for section in self.sections if not _FUNDING_UNVERIFIED.search(section)]
        return {"title": title, "sections": sections}


class SchemeExplanation(Input):
    explanation: Paragraph
    evidence_ids: list[Short] = Field(min_length=1, max_length=12)


class AssistantAnswer(Input):
    answer: Paragraph
