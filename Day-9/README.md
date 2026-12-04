# Day 9 — Telegram, Google Sheets and Gmail capstone

`task.py` connects the Day 6 workflow to Telegram. `/start` explains the bot's scope and safety limits; `/myid` returns the Telegram user ID for owner setup. Consented requests go to the configured Google Sheet or local CSV. The bot sends a private owner notification with review buttons; callbacks are authorized against `OWNER_CHAT_ID` and status changes are accepted only while a request is pending.

Optional Gmail sends the owner only a request ID, not the applicant's personal details. Configure:

```text
TELEGRAM_BOT_TOKEN=
OWNER_CHAT_ID=
GOOGLE_SHEET_ID=
GOOGLE_CREDENTIALS_FILE=credentials.json
GMAIL_ADDRESS=
GMAIL_APP_PASSWORD=
OWNER_EMAIL=
```

Create the bot with BotFather. Send `/myid` to the bot to obtain your Telegram user ID, then set it as `OWNER_CHAT_ID` to enable review buttons. Gmail requires a Google **App Password**; never use your account password. Leave Gmail settings blank to disable email notifications.

```powershell
python Day-9\task.py
```

Do not upload ID documents or request OTPs, passwords, bank/card details, or account credentials. This is a classroom prototype; use a verified lender channel for real applications and terms. Owner review records follow-up only and does not approve a loan.
