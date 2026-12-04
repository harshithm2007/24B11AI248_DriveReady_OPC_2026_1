"""Day 6: Loan support workflow with LangGraph."""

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


def main():
    app = build_workflow()
    diagram = app.get_graph().draw_mermaid()
    graph_path = Path(__file__).parent / "graph.md"
    graph_path.write_text(f"```mermaid\n{diagram}\n```\n", encoding="utf-8")
    print(f"Workflow diagram saved to {graph_path.name}.\n{diagram}")
    customer_id = "console-demo"
    config = {"configurable": {"thread_id": customer_id}}
    print("\nChat with the workflow (type 'exit' to quit).")
    print("Try an EMI with a lender-quoted rate, a policy question, or a request for human review.")
    while True:
        text = input("\nYou: ").strip()
        if text.lower() in {"exit", "quit"}:
            break
        if not text:
            continue
        result = app.invoke(
            {"messages": [HumanMessage(text)], "customer_id": customer_id},
            config,
        )
        print(f"[supervisor route] {result.get('intent', 'other')}")
        print(f"Assistant: {result['messages'][-1].content}")


if __name__ == "__main__":
    main()
