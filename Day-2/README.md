# Day 2 — Prompts, structured data and Python

`task.py` uses a rule-driven loan-support prompt, asks Groq to extract a principal, user-supplied annual rate and term into a Pydantic model, then calculates EMI in Python.

The sample uses a hypothetical rate for classroom demonstration only. The output is not a lender quote, approval, or recommendation. Missing or unsupported rates must not be invented.

```powershell
python Day-2\task.py
```
