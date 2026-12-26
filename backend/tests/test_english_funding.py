import pytest
from app import workflows
from app.schemas import ArtifactText, EnglishFundingNarrative


@pytest.mark.parametrize("claim", [
    "Ambient storage eliminates the need for refrigeration.",
    "The product has proven shelf stability and high nutritional value.",
    "The lender will approve this proposal.",
])
def test_unverified_english_funding_claims_are_excluded(claim):
    draft = EnglishFundingNarrative(title=claim, sections=[claim, "Pilot the product with local retailers."])
    assert draft.reviewed_narrative() == {
        "title": "Funding proposal", "sections": ["Pilot the product with local retailers."],
    }


def test_english_funding_workflow_adds_explicit_assumptions(monkeypatch):
    def generate(_subject, _workflow, prompt, schema):
        expected = EnglishFundingNarrative if "Output language: English" in prompt else ArtifactText
        assert schema is expected
        return schema(title="Funding proposal", sections=["Test demand with a small trial batch."])

    monkeypatch.setattr(workflows, "generate", generate)
    state = {"intent": "artifact", "context": {"artifact_kind": "funding_proposal"},
             "subject": "test", "steps": 1}
    english = workflows.run_generation({**state, "language": "en"})["output"]["sections"]
    assert english[0] == "Test demand with a small trial batch."
    assert "Assumptions to validate" in english[1]
    assert "shelf life" in english[1] and "nutrition claims" in english[1]
    assert "Funding approval is not guaranteed" in english[1]
    assert len(workflows.run_generation({**state, "language": "mr"})["output"]["sections"]) == 1
