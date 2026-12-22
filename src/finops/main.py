from decimal import Decimal
from fastapi import FastAPI, HTTPException
from .engine import reconcile, detect_anomalies
from .schemas import ReconcileRequest, Transaction, ReviewRequest, AgentExplainRequest
from .store import record_review, list_reviews, list_audit\nfrom .agent import explain_findings

app = FastAPI(title="Finance Intelligence Platform", version="0.1.0",
              description="Auditable transaction reconciliation and explainable anomaly review.")

@app.get("/health")
def health():
    return {"status": "ok", "service": "finance-intelligence-platform"}

@app.post("/v1/reconcile")
def run_reconciliation(request: ReconcileRequest):
    bank_ids = [x.id for x in request.bank]
    ledger_ids = [x.id for x in request.ledger]
    if len(bank_ids) != len(set(bank_ids)) or len(ledger_ids) != len(set(ledger_ids)):
        raise HTTPException(422, "Transaction IDs must be unique within each input collection.")
    return reconcile(request.bank, request.ledger, request.date_tolerance_days)

@app.post("/v1/anomalies")
def run_anomaly_detection(transactions: list[Transaction], large_amount: Decimal = Decimal("100000")):
    if large_amount <= 0:
        raise HTTPException(422, "large_amount must be positive.")
    if len({t.id for t in transactions}) != len(transactions):
        raise HTTPException(422, "Transaction IDs must be unique.")
    return {"finding_count": len(findings := detect_anomalies(transactions, large_amount)), "findings": findings}

@app.post("/v1/reviews", status_code=201)
def create_review(request: ReviewRequest):
    return record_review(request.finding_id, request.decision, request.reviewer, request.note)

@app.get("/v1/reviews")
def reviews():
    return {"items": list_reviews()}

@app.get("/v1/audit")
def audit():
    return {"items": list_audit()}

@app.post("/v1/agent/explain")
def agent_explain(request: AgentExplainRequest):
    """Generate evidence-grounded reviewer guidance; never makes a financial decision."""
    try:
        return explain_findings(request.findings, request.question)
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc
    except Exception as exc:
        raise HTTPException(502, "Explanation service failed; no review decision was made.") from exc
