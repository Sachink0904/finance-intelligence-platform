from fastapi.testclient import TestClient
from finops.main import app

def test_health():
    assert TestClient(app).get("/health").json()["status"] == "ok"

def test_reconcile_endpoint():
    client = TestClient(app)
    payload = {"bank":[{"id":"B1","reference":"R1","amount":"25.00","currency":"INR","date":"2026-12-01"}],
               "ledger":[{"id":"L1","reference":"R1","amount":"25.00","currency":"INR","date":"2026-12-02"}]}
    response = client.post("/v1/reconcile", json=payload)
    assert response.status_code == 200
    assert response.json()["matched_count"] == 1

def test_review_creates_audit_event(monkeypatch, tmp_path):
    monkeypatch.setenv("FINOPS_DB_PATH", str(tmp_path / "test.db"))
    client = TestClient(app)
    response = client.post("/v1/reviews", json={"finding_id":"LARGE_VALUE:B1",
        "decision":"approved","reviewer":"reviewer@example.test","note":"Verified invoice."})
    assert response.status_code == 201
    assert response.json()["decision"] == "approved"
    assert client.get("/v1/audit").json()["items"][0]["event_type"] == "review.recorded"

def test_agent_requires_explicit_provider_configuration(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    response = TestClient(app).post("/v1/agent/explain", json={
        "question":"Explain this finding",
        "findings":[{"finding_id":"LARGE_VALUE:B1","severity":"high","evidence":{"amount":"150000"}}]
    })
    assert response.status_code == 503
    assert "OPENAI_API_KEY" in response.json()["detail"]
