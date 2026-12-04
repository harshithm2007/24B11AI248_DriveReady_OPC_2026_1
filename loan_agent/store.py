"""Google Sheets or local CSV storage for consented loan applications."""

import csv
import os
from datetime import datetime
from pathlib import Path
from typing import Any

from loan_agent.models import LoanApplication


APPLICATION_HEADERS = [
    "application_id", "created_at", "customer_id", "applicant_name", "phone",
    "loan_type", "amount", "term_months", "purpose", "status",
]
TERMINAL_STATUSES = {
    "OWNER_ACCEPTED_FOR_FOLLOW_UP",
    "DECLINED_BY_OWNER",
    "NEEDS_INFORMATION",
}


def _find_credentials(name: str) -> Path | None:
    configured = Path(name)
    candidates = (configured, Path(__file__).parent.parent / configured.name)
    return next((candidate for candidate in candidates if candidate.is_file()), None)


def _number(value: Any) -> Any:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return value
    return int(number) if number.is_integer() else number


class LoanStore:
    def __init__(self, data_folder: Path | None = None):
        sheet_id = os.getenv("GOOGLE_SHEET_ID", "").strip()
        credential_name = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json").strip()
        credentials = _find_credentials(credential_name or "credentials.json") if sheet_id else None
        if sheet_id and not credentials:
            raise FileNotFoundError(
                f"Google credentials file not found: {credential_name or 'credentials.json'}"
            )
        if sheet_id:
            import gspread

            spreadsheet = gspread.service_account(filename=str(credentials)).open_by_key(sheet_id)
            try:
                self.worksheet = spreadsheet.worksheet("LoanApplications")
            except gspread.WorksheetNotFound:
                self.worksheet = spreadsheet.add_worksheet(
                    title="LoanApplications", rows=1000, cols=len(APPLICATION_HEADERS)
                )
                self.worksheet.append_row(APPLICATION_HEADERS)
            self.backend = "Google Sheets"
            self.path = None
        else:
            folder = data_folder or Path(__file__).parent / "data"
            folder.mkdir(parents=True, exist_ok=True)
            self.path = folder / "loan_applications.csv"
            if not self.path.exists():
                with self.path.open("w", newline="", encoding="utf-8") as file:
                    csv.writer(file).writerow(APPLICATION_HEADERS)
            self.worksheet = None
            self.backend = f"local CSV ({self.path})"

    def applications(self) -> list[dict[str, Any]]:
        if self.worksheet is not None:
            rows = self.worksheet.get_all_records()
        else:
            with self.path.open(newline="", encoding="utf-8") as file:
                rows = list(csv.DictReader(file))
        normalized = []
        for row in rows:
            cleaned = dict(row)
            for key in ("amount", "term_months"):
                cleaned[key] = _number(cleaned.get(key, ""))
            normalized.append(cleaned)
        return normalized

    def create_application(self, customer_id: str, application: LoanApplication | dict[str, Any]) -> str:
        if not str(customer_id).strip():
            raise ValueError("customer_id is required to scope application access")
        validated = LoanApplication.model_validate(application)
        rows = self.applications()
        next_number = max(
            (int(row["application_id"][2:]) for row in rows
             if str(row.get("application_id", "")).startswith("LN")
             and str(row["application_id"])[2:].isdigit()),
            default=0,
        ) + 1
        application_id = f"LN{next_number:06d}"
        row = {
            "application_id": application_id,
            "created_at": datetime.now().astimezone().isoformat(timespec="minutes"),
            "customer_id": str(customer_id),
            **validated.model_dump(),
            "status": "PENDING_OWNER_REVIEW",
        }
        values = [row.get(header, "") for header in APPLICATION_HEADERS]
        if self.worksheet is not None:
            self.worksheet.append_row(values)
        else:
            with self.path.open("a", newline="", encoding="utf-8") as file:
                csv.writer(file).writerow(values)
        return application_id

    def get_application(self, application_id: str, customer_id: str | None = None) -> dict[str, Any] | None:
        target = application_id.strip().upper()
        return next(
            (
                row for row in self.applications()
                if str(row["application_id"]).upper() == target
                and (customer_id is None or str(row["customer_id"]) == str(customer_id))
            ),
            None,
        )

    def applications_for(self, customer_id: str) -> list[dict[str, Any]]:
        return [row for row in self.applications() if str(row["customer_id"]) == str(customer_id)]

    def set_application_status(self, application_id: str, status: str) -> bool:
        status = status.strip().upper()
        if status not in TERMINAL_STATUSES:
            raise ValueError(f"status must be one of {', '.join(sorted(TERMINAL_STATUSES))}")
        row = self.get_application(application_id)
        if row is None or row["status"] != "PENDING_OWNER_REVIEW":
            return False
        if self.worksheet is not None:
            records = self.worksheet.get_all_records()
            row_index = next(
                i for i, record in enumerate(records, start=2)
                if str(record["application_id"]).upper() == application_id.strip().upper()
            )
            self.worksheet.update_cell(row_index, APPLICATION_HEADERS.index("status") + 1, status)
        else:
            rows = self.applications()
            for record in rows:
                if str(record["application_id"]).upper() == application_id.strip().upper():
                    record["status"] = status
            with self.path.open("w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=APPLICATION_HEADERS)
                writer.writeheader()
                writer.writerows(rows)
        return True
