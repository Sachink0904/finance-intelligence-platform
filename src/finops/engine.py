from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from .schemas import Transaction, Finding

def reconcile(bank: list[Transaction], ledger: list[Transaction], tolerance: int = 2) -> dict:
    """Reference-first, currency-aware matching with explicit ambiguity reporting."""
    bank_refs = Counter((t.reference, t.currency) for t in bank)
    ledger_index: dict[tuple[str, str], list[Transaction]] = defaultdict(list)
    for item in ledger:
        ledger_index[(item.reference, item.currency)].append(item)

    matches, exceptions, used_ledger = [], [], set()
    for item in bank:
        key = (item.reference, item.currency)
        candidates = [x for x in ledger_index.get(key, []) if x.id not in used_ledger]
        if bank_refs[key] > 1:
            exceptions.append({"type": "duplicate_bank_reference", "bank_id": item.id,
                               "reference": item.reference, "currency": item.currency})
            continue
        if not candidates:
            exceptions.append({"type": "unmatched_bank", "bank_id": item.id,
                               "reference": item.reference})
            continue
        exact = [x for x in candidates if x.amount == item.amount]
        if not exact:
            exceptions.append({"type": "amount_mismatch", "bank_id": item.id,
                               "ledger_ids": [x.id for x in candidates],
                               "bank_amount": str(item.amount),
                               "ledger_amounts": [str(x.amount) for x in candidates]})
            continue
        in_window = [x for x in exact if abs((x.date - item.date).days) <= tolerance]
        if len(in_window) != 1:
            exceptions.append({"type": "date_mismatch" if not in_window else "ambiguous_match",
                               "bank_id": item.id, "ledger_ids": [x.id for x in exact],
                               "tolerance_days": tolerance})
            continue
        chosen = in_window[0]
        used_ledger.add(chosen.id)
        matches.append({"bank_id": item.id, "ledger_id": chosen.id,
                        "reference": item.reference, "amount": str(item.amount),
                        "currency": item.currency, "date_delta_days": (chosen.date-item.date).days})

    for item in ledger:
        if item.id not in used_ledger and not any(e.get("type") == "amount_mismatch" and item.id in e.get("ledger_ids", []) for e in exceptions):
            exceptions.append({"type": "unmatched_ledger", "ledger_id": item.id,
                               "reference": item.reference})
    return {"matched_count": len(matches), "exception_count": len(exceptions),
            "matches": matches, "exceptions": exceptions}

def detect_anomalies(transactions: list[Transaction], large_amount: Decimal = Decimal("100000")) -> list[Finding]:
    findings = []
    seen = Counter(t.reference for t in transactions)
    for t in transactions:
        if abs(t.amount) >= large_amount:
            findings.append(Finding(code="LARGE_VALUE", severity="high", transaction_id=t.id,
                explanation=f"Absolute amount is at or above configured threshold {large_amount}.",
                evidence={"amount": str(t.amount), "threshold": str(large_amount)}))
        if t.date.weekday() >= 5:
            findings.append(Finding(code="WEEKEND_ACTIVITY", severity="low", transaction_id=t.id,
                explanation="Transaction date falls on a weekend; verify expected processing calendar.",
                evidence={"date": t.date.isoformat(), "weekday": t.date.strftime("%A")}))
        if seen[t.reference] > 1:
            findings.append(Finding(code="REPEATED_REFERENCE", severity="medium", transaction_id=t.id,
                explanation="Reference occurs more than once in the submitted batch.",
                evidence={"reference": t.reference, "occurrences": seen[t.reference]}))
    return findings
