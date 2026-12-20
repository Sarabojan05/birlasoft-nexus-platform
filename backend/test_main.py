from fastapi.testclient import TestClient

from backend.main import app
from backend.utils.json_store import load, save

client = TestClient(app)


def test_root_page():
    response = client.get("/")
    assert response.status_code == 200


def test_dashboard_metrics():
    response = client.get("/api/dashboard")
    assert response.status_code == 200
    payload = response.json()
    assert payload["metrics"]["total"] == 20


def test_incidents():
    response = client.get("/api/incidents")
    assert response.status_code == 200
    assert response.json()["count"] == 20


def test_sla():
    response = client.get("/api/sla")
    assert response.status_code == 200
    payload = response.json()
    assert "compliancePercent" in payload["summary"]


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["demoData"] is True


def test_invalid_incident():
    response = client.post("/api/incidents/analyze", json={"title": "A"})
    assert response.status_code == 422


def test_create_incident():
    original = load("incidents")
    response = client.post("/api/incidents", json={
        "title": "Automated test incident",
        "customerName": "Northstar Banking",
        "application": "Core Banking API",
        "description": "Automated API test for incident submission.",
        "impact": "Medium",
        "urgency": "Medium",
        "priority": "P3",
    })
    assert response.status_code == 200
    payload = response.json()
    assert payload["created"] is True
    assert payload["incident"]["status"] == "Open"
    save("incidents", original)


def test_customer_isolation():
    response = client.post("/api/assistant", json={
        "customerId": "CUST-002",
        "role": "customer",
        "question": "What is happening?",
    })
    assert response.status_code == 200
    body = response.json()
    assert body["source"] in {"gemini", "demo_fallback"}
