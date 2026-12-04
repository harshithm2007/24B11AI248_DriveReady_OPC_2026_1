# Day 7 — Hand-offs and owner review

Run the owner console to inspect pending requests and record one of three follow-up statuses:

- `OWNER_ACCEPTED_FOR_FOLLOW_UP`
- `DECLINED_BY_OWNER`
- `NEEDS_INFORMATION`

These are administrative follow-up states, not credit approval or rejection. Only a human operator should run this local console.

```powershell
python Day-7\task.py
```

The Telegram owner buttons in Day 9 are restricted to `OWNER_CHAT_ID`. A human must handle product-specific terms, eligibility, complaints, and requests to correct or delete personal data.
