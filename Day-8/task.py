"""Day 8: Supervisor routes requests to specialist workflow nodes."""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from loan_agent.workflow import build_workflow

load_dotenv()
if not os.getenv("GROQ_API_KEY"):
    sys.exit("GROQ_API_KEY not found. Copy .env.example to .env and add your key.")

SPECIALISTS = {
    "information": "Policy information",
    "emi": "EMI calculator",
    "apply": "Application intake",
    "collect_application": "Application intake",
    "status": "Request status",
    "human": "Human support hand-off",
    "other": "General guidance",
}


def main():
    supervisor = build_workflow()
    customer_id = "console-supervisor-demo"
    config = {"configurable": {"thread_id": customer_id}}
    print("Supervisor + specialist nodes (type 'exit' to quit).")
    while True:
        message = input("\nYou: ").strip()
        if message.lower() in {"exit", "quit"}:
            break
        if not message:
            continue
        result = supervisor.invoke(
            {"messages": [HumanMessage(message)], "customer_id": customer_id},
            config,
        )
        intent = result.get("intent", "other")
        print(f"[supervisor -> {SPECIALISTS.get(intent, 'General guidance')}]")
        print(f"Assistant: {result['messages'][-1].content}")


if __name__ == "__main__":
    main()
