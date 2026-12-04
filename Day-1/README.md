# Day 1 — LLMs and your first API call

`task.py` loads a Groq key from `.env`, asks an LLM to explain EMI, prints token usage, and compares two temperatures using a loan-support assistant naming prompt.

Create a key in Groq Console, place it in the project-root `.env` as `GROQ_API_KEY=...`, then run:

```powershell
python Day-1\task.py
```

Never commit `.env` or paste a real key into source files. Answers vary by model and run.
