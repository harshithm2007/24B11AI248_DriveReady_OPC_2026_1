"""LangGraph workflow with a supervisor router and human-reviewed loan intake."""

import os
import re
from typing import Annotated, Literal, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field, ValidationError

from loan_agent.knowledge import LoanKnowledge
from loan_agent.models import LoanApplication, LoanType, calculate_emi
from loan_agent.store import LoanStore

Intent = Literal[
    "information", "emi", "apply", "collect_application", "status", "human",
    "consent_declined", "other",
]


class LoanUnderstanding(BaseModel):
    intent: Intent
    language: str = "English"
    applicant_name: str | None = None
    phone: str | None = None
    loan_type: LoanType | None = None
    amount: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    term_months: int | None = Field(default=None, gt=0, le=360)
    purpose: str | None = None
    consent: bool = False
    annual_rate_percent: float | None = Field(default=None, ge=0, le=60)
    application_id: str | None = None


class EMIInputs(BaseModel):
    amount: float | None = Field(default=None, gt=0)
    term_months: int | None = Field(default=None, gt=0, le=360)
    annual_rate_percent: float | None = Field(default=None, ge=0, le=60)


class WorkflowState(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    intent: str
    language: str
    details: dict
    customer_id: str
    application_id: str
    application_created: bool
    consent_prompted: bool
    facts: str


SYSTEM_PROMPT = """You are an informational loan application support assistant, not a lender.
Never assess or predict eligibility, recommend borrowing, promise an interest rate, approve or decline.
Use only retrieved policy facts. For EMI, calculate only when the customer provides the rate.
For an application, collect only name, Indian mobile number, loan type, requested amount,
repayment term in months, purpose, and explicit consent. Never request IDs, bank/card numbers,
passwords, OTPs, or document uploads. A customer saying yes counts as consent only when the
previous assistant message explicitly asked for consent.
An application is only a request for human review, never a formal lender application or offer.
Classify a message that answers requested application details as collect_application.
If the customer asks something unrelated while details are pending, handle that request instead.
Return structured values only; do not infer missing financial or personal details."""

RESPONSE_RULES = """Write a concise reply in the requested language using only the facts below.
Do not present estimates as offers, application requests as formal submissions, or human review
as approval. Never add unsupported lender terms, rates, eligibility rules, or response times.
Do not repeat sensitive details unnecessarily."""


def build_workflow(llm=None, store: LoanStore | None = None, checkpointer=None):
    model = llm or ChatGroq(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
        temperature=0,
    )
    loan_store = store or LoanStore()
    knowledge = LoanKnowledge()

    def understand(state: WorkflowState) -> dict:
        messages = state["messages"]
        last_user_index = max(
            index for index, message in enumerate(messages) if isinstance(message, HumanMessage)
        )
        previous_reply = next(
            (
                message.content for message in reversed(messages[:last_user_index])
                if isinstance(message, AIMessage)
            ),
            "",
        )
        current_text = str(messages[last_user_index].content)
        details = dict(state.get("details") or {})
        if not details.get("consent"):
            if state.get("consent_prompted"):
                affirmative = re.search(r"\b(i consent|i agree|yes|agree)\b", current_text, re.I)
                negative = re.search(r"\b(no|not|don't|do not|decline)\b", current_text, re.I)
                if negative:
                    return {
                        "intent": "consent_declined",
                        "language": state.get("language", "English"),
                        "details": {},
                        "application_created": False,
                    }
                if not affirmative or negative:
                    if re.search(
                        r"\b(rate|interest|fee|eligibility|policy|privacy|document|status|emi|meaning|explain)\b",
                        current_text,
                        re.I,
                    ):
                        if re.search(r"\bstatus\b", current_text, re.I):
                            intent = "status"
                        elif re.search(r"\b(human|owner|support)\b", current_text, re.I):
                            intent = "human"
                        else:
                            intent = "information"
                        return {
                            "intent": intent,
                            "language": state.get("language", "English"),
                            "details": {},
                            "application_created": False,
                        }
                    return {
                        "intent": "apply",
                        "language": state.get("language", "English"),
                        "details": {},
                        "application_created": False,
                    }
            else:
                application_request = re.search(
                    r"\b(?:apply|application|request|borrow)\b.{0,50}\bloan\b"
                    r"|\bloan\b.{0,50}\b(?:apply|application)\b"
                    r"|\bi\s+(?:want|need)\s+(?:to\s+)?(?:apply|borrow|a\s+loan)\b",
                    current_text,
                    re.I,
                )
                contact_number = re.search(r"\b(?:\+?91[\s-]?)?[6-9]\d{9}\b", current_text)
                if application_request or (contact_number and re.search(r"\bloan\b", current_text, re.I)):
                    return {
                        "intent": "apply",
                        "language": "English",
                        "details": {},
                        "application_created": False,
                    }
        parsed: LoanUnderstanding = model.with_structured_output(LoanUnderstanding).invoke(
            [
                SystemMessage(SYSTEM_PROMPT),
                HumanMessage(
                    "Application fields already collected: "
                    f"{', '.join(details.keys()) or 'none'}\n"
                    f"Assistant's last message: {previous_reply or '(none)'}\n"
                    f"Customer's new message: {current_text}"
                ),
            ]
        )
        updates = parsed.model_dump(exclude_none=True)
        if details.get("consent") or parsed.consent:
            for field in ("applicant_name", "phone", "loan_type", "amount", "term_months", "purpose"):
                if updates.get(field) is not None:
                    details[field] = updates[field]
            if parsed.consent:
                details["consent"] = True
        return {
            "intent": parsed.intent,
            "language": parsed.language or "English",
            "details": details,
            "application_id": parsed.application_id or state.get("application_id", ""),
            "application_created": False,
        }

    def information(state: WorkflowState) -> dict:
        question = str(state["messages"][-1].content)
        facts = knowledge.search(question)
        if not facts:
            answer_facts = "No matching lender-specific information is configured. A verified human contact must answer."
        else:
            answer_facts = "\n".join(facts)
        return {"facts": answer_facts}

    def emi(state: WorkflowState) -> dict:
        current: EMIInputs = model.with_structured_output(EMIInputs).invoke(
            [
                SystemMessage(
                    "Extract only the requested loan amount, annual interest rate in percent, "
                    "and term_months from the customer's message. Convert years to whole months. "
                    "Do not invent missing values."
                ),
                HumanMessage(str(state["messages"][-1].content)),
            ]
        )
        if current.amount is None or current.annual_rate_percent is None or current.term_months is None:
            return {
                "facts": "To calculate an illustration, provide the amount, term in months (or years), "
                         "and annual rate quoted by your lender. No lender rate is configured."
            }
        try:
            monthly = calculate_emi(current.amount, current.annual_rate_percent, current.term_months)
        except ValueError as error:
            return {"facts": f"Cannot calculate this estimate: {error}"}
        total = round(monthly * current.term_months, 2)
        return {
            "facts": (
                f"Illustrative fixed-rate EMI: Rs {monthly:,.2f}/month for "
                f"{current.term_months} months. Assumed annual rate: "
                f"{current.annual_rate_percent:g}%. Total of instalments: Rs {total:,.2f}. "
                "This excludes fees and other charges and is not an offer; confirm terms with a lender."
            )
        }

    def application_intake(state: WorkflowState) -> dict:
        details = dict(state.get("details") or {})
        if not details.get("consent"):
            return {
                "details": {},
                "consent_prompted": True,
                "facts": (
                    "Before sharing details: this demo sends your message to Groq for extraction and "
                    "stores your name, phone, request type, amount, term and purpose for human follow-up. "
                    "Do you explicitly consent? Do not send identity or bank documents, account/card "
                    "numbers, passwords, or OTPs."
                ),
            }
        required = ("applicant_name", "phone", "loan_type", "amount", "term_months", "purpose")
        missing = [field.replace("_", " ") for field in required if not details.get(field)]
        if missing:
            return {
                "details": details,
                "facts": (
                    "This is only a request for human review. Ask the customer for: "
                    + ", ".join(missing)
                    + ". Do not request identity or bank documents, account/card numbers, passwords, or OTPs."
                ),
            }
        try:
            application = LoanApplication.model_validate(details)
        except ValidationError as error:
            problems = "; ".join(
                f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
                for item in error.errors()
            )
            return {"details": details, "facts": f"Please correct these details before saving: {problems}"}
        customer_id = str(state.get("customer_id") or "")
        if not customer_id:
            return {"details": details, "facts": "I cannot save this request without a chat account identifier."}
        application_id = loan_store.create_application(customer_id, application.model_dump())
        return {
            "application_id": application_id,
            "application_created": True,
            "consent_prompted": False,
            "details": {},
            "facts": (
                f"Request {application_id} was saved for human review. This is not a formal lender "
                "application, approval, or offer. A human owner must review it."
            ),
        }

    def status(state: WorkflowState) -> dict:
        app_id = (state.get("application_id") or "").strip()
        customer_id = str(state.get("customer_id") or "")
        if not app_id:
            found = loan_store.applications_for(customer_id)
            if not found:
                return {"facts": "No saved requests were found for this chat account."}
            app_id = str(found[-1]["application_id"])
        application = loan_store.get_application(app_id, customer_id)
        if application is None:
            return {"facts": "No request with that ID was found for this chat account."}
        return {
            "facts": (
                f"Request {application['application_id']} status: {application['status']}. "
                "A pending request is not an approval."
            )
        }

    def human(state: WorkflowState) -> dict:
        contact = os.getenv("OWNER_CONTACT", "").strip()
        destination = f" Use this verified contact: {contact}." if contact else " No verified contact is configured yet."
        return {"facts": "This needs a human. Do not promise a response time or decide the request." + destination}

    def consent_declined(state: WorkflowState) -> dict:
        return {
            "details": {},
            "consent_prompted": False,
            "facts": "No application details were saved. You can continue with general questions; you do not have to apply.",
        }

    def other(state: WorkflowState) -> dict:
        return {
            "facts": "I can explain the configured information, estimate EMI using a rate you provide, "
                     "collect a consented review request, check its status, or connect you to a human."
        }

    def respond(state: WorkflowState) -> dict:
        answer = model.invoke(
            [
                SystemMessage(f"{RESPONSE_RULES}\nReply in {state.get('language', 'English')}."),
                HumanMessage(f"Verified facts: {state.get('facts', '')}"),
            ]
        )
        return {"messages": [AIMessage(str(answer.content))]}

    handlers = {
        "information": information,
        "emi": emi,
        "apply": application_intake,
        "collect_application": application_intake,
        "status": status,
        "human": human,
        "consent_declined": consent_declined,
        "other": other,
    }

    graph = StateGraph(WorkflowState)
    graph.add_node("supervisor", understand)
    for name, handler in handlers.items():
        graph.add_node(name, handler)
        graph.add_edge(name, "respond")
    graph.add_node("respond", respond)
    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges(
        "supervisor",
        lambda state: state.get("intent", "other"),
        {name: name for name in handlers},
    )
    graph.add_edge("respond", END)
    return graph.compile(checkpointer=checkpointer or InMemorySaver())
