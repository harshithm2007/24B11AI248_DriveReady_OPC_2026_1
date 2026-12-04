# Day 4 — Tools, Pydantic and Google Sheets

Shared implementation is in `loan_agent/`:

- `models.py` validates consented application fields, Indian mobile numbers and EMI inputs.
- `store.py` writes applications to the Google Sheets `LoanApplications` tab or a local CSV.
- `tools.py` provides reusable policy, EMI and customer-scoped status tools.
- `Day-4/task.py` demonstrates validation and displays the selected storage backend without saving a fake application.

Set `GOOGLE_SHEET_ID` and `GOOGLE_CREDENTIALS_FILE` in `.env` to enable Sheets. Leave them unset to use `loan_agent/data/loan_applications.csv`.

```powershell
python Day-4\task.py
```

The sample stores minimal request data only after explicit consent. Do not use real identity or banking data in this classroom demo.
