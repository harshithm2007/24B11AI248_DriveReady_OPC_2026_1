import math
from types import SimpleNamespace

import pytest
from pydantic import ValidationError
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver

from loan_agent.knowledge import LoanKnowledge
from loan_agent.models import LoanApplication, calculate_emi
from loan_agent.store import LoanStore
from loan_agent.tools import check_request_status, estimate_emi, search_loan_information
from loan_agent.workflow import LoanUnderstanding, build_workflow


def valid_application(**changes):
    values = {
        "applicant_name": "Asha Rao",
        "phone": "+91 98765 43210",
        "loan_type": "education",
        "amount": 500_000,
        "term_months": 60,
        "purpose": "Tuition fees",
        "consent": True,
    }
    values.update(changes)
    return values


def test_emi_calculation_handles_zero_and_positive_interest():
    assert calculate_emi(120_000, 0, 12) == 10_000
    assert calculate_emi(500_000, 12, 60) == pytest.approx(11_122.22, abs=0.01)


@pytest.mark.parametrize(
    "values",
    [
        {"principal": 0, "annual_rate_percent": 12, "term_months": 12},
        {"principal": math.inf, "annual_rate_percent": 12, "term_months": 12},
        {"principal": 1000, "annual_rate_percent": 61, "term_months": 12},
        {"principal": 1000, "annual_rate_percent": 12, "term_months": True},
        {"principal": True, "annual_rate_percent": 12, "term_months": 12},
    ],
)
def test_emi_rejects_invalid_inputs(values):
    with pytest.raises(ValueError):
        calculate_emi(**values)


def test_application_validation_normalizes_phone_and_requires_consent():
    application = LoanApplication.model_validate(valid_application())
    assert application.phone == "9876543210"

    with pytest.raises(ValidationError):
        LoanApplication.model_validate(valid_application(consent=False))
    with pytest.raises(ValidationError):
        LoanApplication.model_validate(valid_application(applicant_name="  "))
    with pytest.raises(ValidationError):
        LoanApplication.model_validate(valid_application(phone="12345"))
    with pytest.raises(ValidationError):
        LoanApplication.model_validate(valid_application(amount=float("nan")))


def test_store_scopes_status_and_owner_review_to_pending_requests(tmp_path):
    store = LoanStore(data_folder=tmp_path)
    request_id = store.create_application("telegram-42", valid_application())

    assert request_id == "LN000001"
    assert store.get_application(request_id, "telegram-99") is None
    assert store.get_application(request_id, "telegram-42")["status"] == "PENDING_OWNER_REVIEW"
    with pytest.raises(ValueError):
        store.set_application_status(request_id, "APPROVED")
    assert store.set_application_status(request_id, "OWNER_ACCEPTED_FOR_FOLLOW_UP")
    assert not store.set_application_status(request_id, "NEEDS_INFORMATION")

    with pytest.raises(ValidationError):
        store.create_application("telegram-42", valid_application(consent=False))


def test_policy_search_returns_only_matching_configured_sections():
    knowledge = LoanKnowledge()
    matches = knowledge.search("Are there lender rates?")
    assert matches
    assert any("Rates, fees and eligibility" in result for result in matches)
    assert knowledge.search("volcanoes and dinosaurs") == []


def test_shared_tools_are_registered_and_status_is_customer_scoped(tmp_path, monkeypatch):
    store = LoanStore(data_folder=tmp_path)
    request_id = store.create_application("chat-owner", valid_application())
    monkeypatch.setattr("loan_agent.tools.LoanStore", lambda: store)

    estimate = estimate_emi.invoke(
        {"principal": 500_000, "annual_rate_percent": 12, "term_months": 60}
    )
    info = search_loan_information.invoke({"question": "interest rates"})
    hidden = check_request_status.invoke(
        {"application_id": request_id},
        {"configurable": {"customer_id": "different-chat"}},
    )
    visible = check_request_status.invoke(
        {"application_id": request_id},
        {"configurable": {"customer_id": "chat-owner"}},
    )

    assert "Illustrative EMI" in estimate
    assert "Rates, fees and eligibility" in info
    assert "No request" in hidden
    assert "PENDING_OWNER_REVIEW" in visible


class FakeStructuredModel:
    def __init__(self, schema, responses):
        self.schema = schema
        self.responses = responses

    def invoke(self, messages):
        return self.schema.model_validate(self.responses.pop(0))


class FakeChatModel:
    def __init__(self, structured_responses):
        self.structured_responses = list(structured_responses)
        self.response_inputs = []

    def with_structured_output(self, schema):
        return FakeStructuredModel(schema, self.structured_responses)

    def invoke(self, messages):
        self.response_inputs.append(messages)
        return SimpleNamespace(content="A human can help with that.")


def test_workflow_requires_consent_before_sending_or_storing_details(tmp_path):
    store = LoanStore(data_folder=tmp_path)
    llm = FakeChatModel([])
    workflow = build_workflow(llm=llm, store=store, checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": "chat-1"}}

    result = workflow.invoke(
        {
            "messages": [HumanMessage("I want to apply for a loan. My number is 9876543210.")],
            "customer_id": "chat-1",
        },
        config,
    )

    assert "explicitly consent" in result["facts"]
    assert store.applications() == []
    assert "9876543210" not in repr(llm.response_inputs)


def test_workflow_saves_only_after_consent_and_required_fields(tmp_path):
    store = LoanStore(data_folder=tmp_path)
    llm = FakeChatModel([
        {
            "intent": "collect_application",
            "consent": True,
        },
        {
            "intent": "collect_application",
            "applicant_name": "Asha Rao",
            "phone": "9876543210",
            "loan_type": "education",
            "amount": 500_000,
            "term_months": 60,
            "purpose": "Tuition fees",
        },
    ])
    workflow = build_workflow(llm=llm, store=store, checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": "chat-2"}}
    initial = {"customer_id": "chat-2"}

    prompted = workflow.invoke(
        {**initial, "messages": [HumanMessage("I want to apply for a personal loan.")]},
        config,
    )
    assert prompted["facts"].startswith("Before sharing details")
    assert store.applications() == []

    requested = workflow.invoke(
        {**initial, "messages": [HumanMessage("I consent")]},
        config,
    )
    assert requested["details"] == {"consent": True}
    assert store.applications() == []

    completed = workflow.invoke(
        {**initial, "messages": [HumanMessage("Asha Rao, 9876543210, education, Rs 500000, 60 months, tuition fees")]},
        config,
    )
    application = store.get_application(completed["application_id"], "chat-2")
    assert completed["application_created"] is True
    assert application["status"] == "PENDING_OWNER_REVIEW"
    assert application["phone"] == "9876543210"
