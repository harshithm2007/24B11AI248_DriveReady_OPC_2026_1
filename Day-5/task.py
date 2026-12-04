"""Day 5: RAG over loan policy and durable application status."""

import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from loan_agent.knowledge import LoanKnowledge
from loan_agent.store import LoanStore


def main():
    knowledge = LoanKnowledge()
    print("Policy retrieval (offline keyword search):")
    for question in ("Do you have an interest rate?", "Can I send bank documents?", "Is a request approved?"):
        print(f"\nQ: {question}")
        print("\n".join(knowledge.search(question)) or "No verified matching information.")

    store = LoanStore()
    print(f"\nDurable application records: {len(store.applications())} ({store.backend})")
    print("Do not store chat history or documents. The graph's short-term conversation memory is session-scoped.")


if __name__ == "__main__":
    main()
