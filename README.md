# DriveReady AI Agents — Loan Support OPC

This project follows the Day 1–9 schedule in the Aditya University AI Agents timetable. The idea is now a **loan application support assistant**: it explains the sample policy, calculates an illustrative EMI only from a rate the user provides, collects a consented request for a human follow-up, and checks its status.

It is **not a lender or financial adviser**. It does not assess creditworthiness, recommend borrowing, promise rates, or approve/decline loans. The included sample policy intentionally contains no real lender terms. Never send identity documents, bank/card numbers, passwords, or OTPs.

## Day-by-day

| Day | Training topic | Project output |
|---|---|---|
| [Day 1](Day-1/) | LLMs and first API call | Groq call about loan concepts |
| [Day 2](Day-2/) | Prompts, JSON and Python | Structured EMI input + Python calculation |
| [Day 3](Day-3/) | First AI agent | Agent tools for policy retrieval and EMI |
| [Day 4](Day-4/) | Tools, Pydantic and Google Sheets | Validated request model + Sheets/CSV store |
| [Day 5](Day-5/) | Memory and RAG | Offline policy retrieval + persistent request records |
| [Day 6](Day-6/) | LangGraph workflows | Supervisor, routed workflow, staged consented intake |
| [Day 7](Day-7/) | Hand-offs and owner approval | Private human review actions; no automated credit decision |
| [Day 8](Day-8/) | AI workforce with supervisor | Information, EMI, intake, status and support specialists |
| [Day 9](Day-9/) | Telegram, Sheets and Gmail capstone | Telegram bot, owner review buttons, optional Gmail alerts |

## Setup (Windows)

From the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Set up `.env` from `.env.example` and add a Groq key. If `.env` already exists, edit only the settings you need rather than overwriting it. The example file has no credentials; `.env`, Google credentials and local data are ignored by Git.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Days 1–3 and 6/8/9 make live Groq calls. Days 4/5/7 can run offline. By default, applications are stored in `loan_agent/data/loan_applications.csv`. To use Sheets, create a private service account, share the target spreadsheet with it, then set `GOOGLE_SHEET_ID` and `GOOGLE_CREDENTIALS_FILE`. The app creates a `LoanApplications` tab.

For Day 9, configure `TELEGRAM_BOT_TOKEN` from BotFather and optionally `OWNER_CHAT_ID`. Gmail alerts are optional: set `GMAIL_ADDRESS`, `GMAIL_APP_PASSWORD` (an app password, not the account password), and `OWNER_EMAIL`. Email notifications contain the request ID only. The private Telegram owner notification includes the applicant name, request type, amount and term. Configure a verified human contact in `OWNER_CONTACT` if you have one.

## Run a day

Run from the project root, for example:

```powershell
python Day-4\task.py
python Day-6\task.py
python Day-7\task.py
python Day-9\task.py
python -m pytest -q
```

## Data and safety

After an explicit consent prompt, the demo sends request messages to Groq for extraction and stores only a request's name, phone, type, amount, term and purpose, plus chat account ID, status and timestamp. Use a private Sheet, restrict access, and delete test data. This sample storage is not production-ready for lending or regulated financial data. Owner review statuses mean follow-up only; they are not a lender's credit decision.
