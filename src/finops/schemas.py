from datetime import date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field

class Transaction(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    id: str = Field(min_length=1, max_length=80)
    reference: str = Field(min_length=1, max_length=120)
    amount: Decimal
    currency: str = Field(min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")
    date: date

class ReconcileRequest(BaseModel):
    bank: list[Transaction]
    ledger: list[Transaction]
    date_tolerance_days: int = Field(default=2, ge=0, le=30)

class Finding(BaseModel):
    code: str
    severity: str
    transaction_id: str
    explanation: str
    evidence: dict

class ReviewRequest(BaseModel):
    finding_id: str = Field(min_length=1, max_length=160)
    decision: str = Field(pattern=r"^(approved|rejected)$")
    reviewer: str = Field(min_length=1, max_length=120)
    note: str = Field(default="", max_length=1000)

class AgentExplainRequest(BaseModel):
    question: str = Field(default="Explain the highest-priority findings and what a reviewer should verify.", max_length=1000)
    findings: list[dict] = Field(min_length=1, max_length=20)
