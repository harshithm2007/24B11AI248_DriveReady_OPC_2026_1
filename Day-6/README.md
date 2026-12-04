# Day 6 — Workflows with LangGraph

`loan_agent/workflow.py` builds a fixed graph: structured understanding/supervisor → specialist node → grounded response. Specialist nodes handle policy retrieval, EMI calculation, application intake, request status and human hand-off. Python performs validation, persistence and calculations.

Application intake is staged across messages. It saves only after all required details and explicit consent are present. A submitted request remains pending human follow-up; it is not a formal lender application or approval.

```powershell
python Day-6\task.py
```

The script writes a Mermaid diagram to `graph.md`. The checkpointer preserves chat state only during this run; saved application records remain in CSV/Sheets.
