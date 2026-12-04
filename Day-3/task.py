"""Day 3: Agent tools and short-term conversation history."""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage
from langchain_groq import ChatGroq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from loan_agent.tools import check_request_status, estimate_emi, search_loan_information

load_dotenv()
if not os.getenv("GROQ_API_KEY"):
    sys.exit("GROQ_API_KEY not found. Copy .env.example to .env and add your key.")

llm = ChatGroq(model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"), temperature=0)


agent = create_agent(
    llm,
    tools=[estimate_emi, search_loan_information, check_request_status],
    system_prompt=(
        "You are an informational loan support assistant, not a lender or financial adviser. "
        "Use tools for calculations and policy facts. Never assess eligibility, promise approval, "
        "invent rates, or ask for IDs, bank details, passwords, OTPs, or documents. "
        "Only check status for the current chat account. "
        "A calculation is only illustrative."
    ),
)


def main():
    print("Loan support agent. Ask about configured information or an EMI using a lender-quoted rate.")
    customer_id = "console-demo"
    config = {"configurable": {"thread_id": customer_id, "customer_id": customer_id}}
    history = []
    while True:
        text = input("\nYou (type 'exit' to quit): ").strip()
        if text.lower() in {"exit", "quit"}:
            break
        if not text:
            continue
        history.append(HumanMessage(text))
        result = agent.invoke({"messages": history}, config)
        history = result["messages"]
        print(f"Assistant: {history[-1].content}")


if __name__ == "__main__":
    main()
