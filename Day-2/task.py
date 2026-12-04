"""Day 2: Rule-based loan information prompts, structured data and EMI math."""

import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from pydantic import BaseModel, Field

from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from loan_agent.models import calculate_emi

load_dotenv()
if not os.getenv("GROQ_API_KEY"):
    sys.exit("GROQ_API_KEY not found. Copy .env.example to .env and add your key.")


class EMIRequest(BaseModel):
    principal: float = Field(gt=0, description="Requested loan principal in rupees")
    annual_rate_percent: float = Field(ge=0, le=60, description="Annual rate explicitly stated by user")
    term_months: int = Field(gt=0, le=360, description="Loan term as a number of months")


llm = ChatGroq(model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"), temperature=0)
rules = ChatPromptTemplate.from_messages([
    ("system", """You are an informational loan support assistant.
Only explain generic loan concepts or facts supplied to you. Do not invent lender-specific
rates, fees, eligibility rules, or guarantees. For product-specific questions, refer to a human.
Reply briefly and in the customer's language."""),
    ("human", "{question}"),
])

print("PART A: Prompt with explicit loan-safety rules")
for question in ("What is a fixed interest rate?", "Will I definitely be approved?"):
    print(f"\nCustomer: {question}\nAssistant: { (rules | llm).invoke({'question': question}).content }")

print("\nPART B: Structured extraction and Python EMI calculation")
message = "Illustrate a Rs 500000 loan for 60 months at 12 percent annual interest"
request: EMIRequest = llm.with_structured_output(
    EMIRequest,
    method="json_schema",
    strict=True,
).invoke(
    f"Extract only the amount, annual rate and term from this message. Convert years to months. "
    f"Do not infer missing values: {message}"
)
monthly = calculate_emi(request.principal, request.annual_rate_percent, request.term_months)
print(f"Extracted: {request.model_dump()}")
print(f"Illustrative EMI: Rs {monthly:,.2f}/month")
print("This illustration is not a lender quote or approval and excludes fees.")
