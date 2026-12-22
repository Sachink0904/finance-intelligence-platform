# Finance Intelligence Platform

An auditable financial-operations API for reconciling bank activity against an internal ledger, surfacing explainable anomalies, and routing exceptions through human review.

[![CI](https://github.com/Sachink0904/finance-intelligence-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/Sachink0904/finance-intelligence-platform/actions/workflows/ci.yml)

## Why this exists

Finance teams often compare exports from multiple systems manually. That creates slow month-end close cycles and makes duplicate payments, amount drift, and missing entries harder to spot. This project turns those checks into a repeatable workflow while keeping the decision trail inspectable.

## Capabilities

- Deterministic bank-to-ledger reconciliation using external references, amount, and configurable date tolerance.
- Explicit exception categories: unmatched bank entries, unmatched ledger entries, amount mismatches, and duplicate bank references.
- Explainable anomaly rules for unusually large transactions, weekend activity, and repeated references.\n- Optional LLM review agent that turns supplied findings into evidence-grounded reviewer guidance; it cannot approve transactions or move funds.
- Human review queue with approve/reject decisions and append-only audit events.
- REST API, container setup, sample CSV, and automated tests.

## Architecture

```mermaid
flowchart LR
  A[Bank export] --> C[Reconciliation engine]
  B[Ledger export] --> C
  C --> D[Matched records]
  C --> E[Exception queue]
  E --> F[Anomaly rules]
  E --> G[Human review API]
  G --> H[(SQLite audit store)]
```

The reconciliation and anomaly engines are deterministic Python modules. The API is a thin FastAPI boundary. Review decisions are persisted separately from computed findings so a reviewer never silently changes source transactions.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,ai]"
uvicorn finops.main:app --reload
```

Open http://127.0.0.1:8000/docs.

Run tests:

```bash
pytest
```

Or run with Docker:

```bash
docker compose up --build
```

## API walkthrough

```bash
curl -X POST http://localhost:8000/v1/reconcile \
  -H 'Content-Type: application/json' \
  -d '{"bank":[{"id":"B-1","reference":"INV-100","amount":125.50,"currency":"INR","date":"2026-12-01"}],"ledger":[{"id":"L-1","reference":"INV-100","amount":125.50,"currency":"INR","date":"2026-12-01"}]}'
```

- `POST /v1/reconcile` — compare two transaction collections.
- `POST /v1/anomalies` — evaluate transparent risk rules.
- `POST /v1/reviews` — record a human decision against an exception.
- `GET /v1/reviews` — list recorded decisions.
- `GET /v1/audit` — inspect review audit events.\n- `POST /v1/agent/explain` — optional LLM-assisted explanation of supplied findings (requires `OPENAI_API_KEY`; set `FINOPS_LLM_MODEL` to override the default model).

## Design decisions and limitations

- Amounts use decimal arithmetic; floating-point comparisons are avoided.
- Currency is part of the match key. Cross-currency conversion is intentionally out of scope.
- Matching is reference-first and deterministic. Fuzzy entity resolution is not enabled because uncertain matches should be reviewed, not silently accepted.
- The default store is SQLite for local evaluation. A production deployment should use PostgreSQL, migrations, managed secrets, authentication/RBAC, and tenant isolation.
- The current anomaly rules are examples, not a substitute for a validated fraud model. Thresholds should be calibrated to an organisation's data and policies.
- The optional language-model agent is grounded only in submitted findings and is advisory. It does not approve transactions, alter records, or move funds. Reviewers remain responsible for validating its suggestions.

## Security

Do not place real financial or personal data in sample requests, logs, or issues. Configure secrets outside source control. This repository is an engineering demonstration and is not certified for regulated production use.

## Repository map

```
src/finops/       API, domain schemas, reconciliation, anomaly rules, persistence
tests/            Unit and API tests
data/             Synthetic sample transactions
docs/             Design notes
.github/          CI workflow
```

## Roadmap

- PostgreSQL adapter and schema migrations
- Tenant-aware identity and role-based permissions
- Import adapters for common bank and ERP formats
- Evidence-linked policy configuration and reviewer assignment
- Metrics for reconciliation coverage and exception ageing

## License

MIT. See [LICENSE](LICENSE).
