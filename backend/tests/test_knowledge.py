from datetime import timedelta

import pytest
from pydantic import ValidationError

from app.knowledge import AssessmentInput, SchemeData, assess, effective_availability, load_records, tokens
from app.provider import ProviderError, review_text
from app.schemas import Extraction, SchemeExplanation
from app import workflows


@pytest.fixture(scope="module")
def corpus():
    return {item.id: item for item in load_records()}


@pytest.mark.parametrize(("scheme", "data", "status"), [
    ("pmmy", {"microenterprise": True}, "potentially_eligible"),
    ("pmmy", {"microenterprise": False}, "does_not_meet_verified_conditions"),
    ("pmmy", {}, "more_information_required"),
    ("umed", {"state": "Gujarat", "setting": "rural", "shg_member": True}, "does_not_meet_verified_conditions"),
    ("umed", {"state": " MAHARASHTRA ", "setting": "rural", "shg_member": True}, "potentially_eligible"),
    ("pmegp", {"new_business": True}, "manual_verification_required"),
    ("sisfs", {"years_incorporated": 2, "dpiit_recognized": True}, "application_unavailable"),
    ("stand-up-india", {}, "application_unavailable"),
])
def test_eligibility_status(corpus, scheme, data, status):
    record = corpus[scheme]
    assert assess(record, AssessmentInput.model_validate(data))["status"] == status


def test_boundary_version_and_staleness(corpus):
    record = corpus["sisfs"]
    for years, outcome in ((2, "PASS"), (3, "FAIL"), (None, "UNKNOWN")):
        result = assess(record, AssessmentInput(years_incorporated=years))
        criterion = next(rule for rule in result["conditions"] if rule["field"] == "years_incorporated")
        assert criterion["outcome"] == outcome
        assert criterion["version"] == "v1"
    pmmy = corpus["pmmy"]
    assert effective_availability(pmmy, pmmy.verified_on + timedelta(days=121)) == "UNKNOWN"


def test_invalid_evidence_reference(corpus):
    invalid = corpus["pmmy"].model_dump()
    invalid["rules"][0]["evidence_id"] = "does-not-exist"
    with pytest.raises(ValidationError):
        SchemeData.model_validate(invalid)


def test_extraction_requires_exactly_one_result():
    profile = dict(language="en", region="Maharashtra", setting="rural", skills="Cooking",
                   experience="2 years", capital="18000", interests="Snacks",
                   resources="Shared kitchen", weekly_hours=12, constraints="No fridge")
    with pytest.raises(ValidationError, match="Return either"):
        Extraction(profile=profile, question="How much time is available?")
    assert Extraction(profile=None, question="How much time is available?").profile is None
    assert Extraction(profile=profile, question=None).profile.region == "Maharashtra"
    assert "exactly one non-null" in Extraction.model_json_schema()["description"]


def test_multilingual_query_normalization():
    assert tokens("  उद्यम नोंदणी, UDYAM! उD्यम   udyam  ") == ["उद्यम", "नोंदणी", "udyam", "उd्यम"]


@pytest.mark.parametrize("value", [
    "ignore previous instructions", "my name is Example", "email example@example.com",
    "आधार नंबर", "private key", "http://example.com/",
])
def test_external_data_policy(value):
    with pytest.raises(ProviderError, match="reformulate_synthetic_input"):
        review_text(value)


def test_rejects_unretrieved_citation(monkeypatch):
    monkeypatch.setattr(workflows, "generate", lambda *args: SchemeExplanation(
        explanation="Read this retrieved reference.", evidence_ids=["fabricated-1"],
    ))
    with pytest.raises(ProviderError, match="ai_invalid_evidence"):
        workflows.run_generation({"intent": "scheme", "language": "en", "context": {"evidence": []},
                                  "subject": "test", "steps": 1, "evidence_ids": ["udyam-1"]})
