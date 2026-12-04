"""Day 4: Pydantic validation and Sheets/CSV persistence."""

import sys
from pathlib import Path

from dotenv import load_dotenv
from pydantic import ValidationError

load_dotenv()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from loan_agent.models import LoanApplication, calculate_emi
from loan_agent.store import LoanStore
from loan_agent.tools import check_request_status, estimate_emi, search_loan_information


def main():
    store = LoanStore()
    print(f"Application storage: {store.backend}")
    print(f"Existing requests: {len(store.applications())}")
    print(
        "Registered read/calculation tools: "
        + ", ".join(tool.name for tool in (estimate_emi, search_loan_information, check_request_status))
    )

    sample = {
        "applicant_name": "Asha Rao",
        "phone": "+91 98765 43210",
        "loan_type": "education",
        "amount": 500000,
        "term_months": 60,
        "purpose": "Tuition fees",
        "consent": True,
    }
    application = LoanApplication.model_validate(sample)
    print(f"Validated request fields: {application.model_dump(exclude={'consent'})}")
    print("No demo application was saved.")

    try:
        LoanApplication.model_validate({**sample, "phone": "12345"})
    except ValidationError as error:
        print(f"Invalid phone rejected: {error.errors()[0]['msg']}")

    print(f"Illustrative EMI at 12%: Rs {calculate_emi(500000, 12, 60):,.2f}/month")
    print("The rate is a classroom assumption, not a lender quote.")


if __name__ == "__main__":
    main()
