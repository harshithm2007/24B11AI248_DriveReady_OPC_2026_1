# Day 5 — Memory and RAG

`loan_agent/knowledge.py` retrieves matching sections from the local sample policy, so answers are grounded in project content and work offline. `loan_agent/store.py` is the durable memory for request IDs and statuses; LangGraph's chat checkpoint is short-term and in-memory.

This intentionally does **not** create a personal profile or retain general chat history. Only a submitted, consented request is stored.

```powershell
python Day-5\task.py
```
