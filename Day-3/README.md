# Day 3 — Your first AI agent

`task.py` builds a LangChain agent with two tools:

- `estimate_emi`: deterministic calculation using a rate supplied by the user.
- `search_loan_information`: retrieves the configured sample policy.
- `check_request_status`: reads only records belonging to the current chat account.

The console chat keeps message history for the current process. The agent must not invent lender-specific terms, assess eligibility, make a credit decision, or collect credentials.

```powershell
python Day-3\task.py
```
