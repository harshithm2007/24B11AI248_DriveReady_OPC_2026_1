"""Validated loan intake data and deterministic EMI calculations."""

import math
import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


LoanType = Literal["personal", "education", "home", "vehicle", "business", "other"]


class LoanApplication(BaseModel):
    applicant_name: str = Field(min_length=2, max_length=80)
    phone: str = Field(description="Indian mobile number with 10 digits")
    loan_type: LoanType
    amount: float = Field(gt=0, le=100_000_000, allow_inf_nan=False)
    term_months: int = Field(gt=0, le=360)
    purpose: str = Field(min_length=3, max_length=300)
    consent: bool = Field(description="Explicit consent to store these details for review")

    @field_validator("applicant_name", "purpose")
    @classmethod
    def strip_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("this field cannot be blank")
        return cleaned

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        digits = re.sub(r"\D", "", value)
        if len(digits) == 12 and digits.startswith("91"):
            digits = digits[2:]
        if len(digits) != 10 or digits[0] not in "6789":
            raise ValueError("enter a valid 10-digit Indian mobile number")
        return digits

    @field_validator("amount", "term_months", mode="before")
    @classmethod
    def reject_boolean_numbers(cls, value):
        if isinstance(value, bool):
            raise ValueError("boolean values are not valid numeric application details")
        return value

    @model_validator(mode="after")
    def require_consent(self):
        if not self.consent:
            raise ValueError("explicit consent is required before saving an application")
        return self


def calculate_emi(principal: float, annual_rate_percent: float, term_months: int) -> float:
    """Return a standard fixed-rate monthly EMI; this is an estimate, not an offer."""
    if any(isinstance(value, bool) or not isinstance(value, (int, float))
           for value in (principal, annual_rate_percent)):
        raise ValueError("loan amount and annual rate must be numbers")
    values = (principal, annual_rate_percent)
    if any(not math.isfinite(value) for value in values):
        raise ValueError("loan amount and annual rate must be finite numbers")
    if principal <= 0:
        raise ValueError("loan amount must be greater than zero")
    if not 0 <= annual_rate_percent <= 60:
        raise ValueError("annual rate must be between 0 and 60 percent")
    if isinstance(term_months, bool) or not isinstance(term_months, int) or not 1 <= term_months <= 360:
        raise ValueError("term must be a whole number of months from 1 to 360")

    monthly_rate = annual_rate_percent / 1200
    if monthly_rate == 0:
        return round(principal / term_months, 2)
    factor = (1 + monthly_rate) ** term_months
    return round(principal * monthly_rate * factor / (factor - 1), 2)
