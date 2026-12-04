# Day 8 — AI workforce with a supervisor

`Day-8/task.py` demonstrates the supervisor router dispatching work to specialist workflow nodes:

| Specialist | Responsibility |
|---|---|
| Information | Retrieve the configured policy only |
| EMI calculator | Calculate from user-provided inputs |
| Application intake | Validate and save only with consent |
| Request status | Read only requests belonging to the current chat |
| Human support | Hand off decisions and unsupported questions |

There is no autonomous underwriter. Every applicant-facing answer is grounded in policy or deterministic Python output.

```powershell
python Day-8\task.py
```
