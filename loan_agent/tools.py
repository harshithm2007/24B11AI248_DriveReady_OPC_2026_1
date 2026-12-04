"""Read-only and calculation tools shared by the introductory agent."""

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from loan_agent.knowledge import LoanKnowledge
from loan_agent.models import calculate_emi
from loan_agent.store import LoanStore


@tool
def estimate_emi(principal: float, annual_rate_percent: float, term_months: int) -> str:
    """Calculate an illustrative EMI using an annual rate explicitly supplied by the user."""
    monthly = calculate_emi(principal, annual_rate_percent, term_months)
    return (
        f"Illustrative EMI: Rs {monthly:,.2f}/month. Not a lender quote or approval; "
        "fees and lender-specific terms are excluded."
    )


@tool
def search_loan_information(question: str) -> str:
    """Retrieve configured facts about the demo's rates, privacy and application process."""
    return "\n".join(LoanKnowledge().search(question)) or "No matching verified information is configured."


@tool
def check_request_status(application_id: str, config: RunnableConfig) -> str:
    """Read the status of an application belonging to the current chat account only."""
    customer_id = str(config.get("configurable", {}).get("customer_id", ""))
    if not customer_id:
        return "Request status is unavailable without a chat account identifier."
    application = LoanStore().get_application(application_id, customer_id)
    if application is None:
        return "No request with that ID was found for this chat account."
    return f"{application_id}: {application['status']} (human follow-up status only)."
