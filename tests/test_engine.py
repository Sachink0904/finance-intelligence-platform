from datetime import date
from decimal import Decimal
from finops.engine import reconcile, detect_anomalies
from finops.schemas import Transaction

def tx(id, ref, amount, day=date(2026, 12, 1), currency="INR"):
    return Transaction(id=id, reference=ref, amount=Decimal(amount), currency=currency, date=day)

def test_exact_reference_amount_and_currency_match():
    result = reconcile([tx("B1","INV-1","120.00")], [tx("L1","INV-1","120.00")])
    assert result["matched_count"] == 1
    assert result["matches"][0]["ledger_id"] == "L1"

def test_amount_drift_is_not_silently_matched():
    result = reconcile([tx("B1","INV-1","120")], [tx("L1","INV-1","121")])
    assert any(x["type"] == "amount_mismatch" for x in result["exceptions"])

def test_currency_mismatch_is_unmatched():
    result = reconcile([tx("B1","INV-1","120","2026-12-01" if False else date(2026,12,1),"INR")],
                       [tx("L1","INV-1","120",date(2026,12,1),"USD")])
    assert result["matched_count"] == 0

def test_weekend_and_large_value_findings_are_explained():
    findings = detect_anomalies([tx("B1","INV-1","150000",date(2026,12,20))])
    assert {f.code for f in findings} == {"LARGE_VALUE", "WEEKEND_ACTIVITY"}
    assert all(f.explanation and f.evidence for f in findings)
