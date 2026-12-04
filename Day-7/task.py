"""Day 7: Human hand-off and owner review of demo requests."""

import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from loan_agent.store import LoanStore

def main():
    store = LoanStore()
    pending = [row for row in store.applications() if row["status"] == "PENDING_OWNER_REVIEW"]
    print(f"Storage: {store.backend}")
    if not pending:
        print("No requests are waiting for owner review.")
        return
    print("Pending requests (the owner, not the agent, reviews each one):")
    for row in pending:
        print(
            f"{row['application_id']} | {row['applicant_name']} | {row['loan_type']} | "
            f"Rs {row['amount']:,.0f} | {row['term_months']} months"
        )
    application_id = input("\nRequest ID to review (Enter to exit): ").strip()
    if not application_id:
        return
    if store.get_application(application_id) is None:
        sys.exit("Request ID not found.")
    print("1) Record owner accepted for follow-up")
    print("2) Record owner declined this follow-up request")
    print("3) Request more information")
    choice = input("Choose 1, 2, or 3: ").strip()
    statuses = {
        "1": "OWNER_ACCEPTED_FOR_FOLLOW_UP",
        "2": "DECLINED_BY_OWNER",
        "3": "NEEDS_INFORMATION",
    }
    if choice not in statuses:
        sys.exit("No status change made; choose 1, 2, or 3.")
    if not store.set_application_status(application_id, statuses[choice]):
        sys.exit("No status change made; the request may already have been reviewed.")
    print("Owner review status recorded. This is not a lender's credit decision.")


if __name__ == "__main__":
    main()
