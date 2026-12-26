from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_and_readiness():
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/health/ready").json()["status"] == "ready"


def test_categories_and_empty_search():
    categories = client.get("/api/v1/categories").json()
    assert categories["success"] is True
    assert [item["id"] for item in categories["data"]] == ["students", "farmers", "housing", "jobs"]
    response = client.get("/api/v1/schemes", params={"category": "students"}).json()
    assert response["success"] is True
    assert response["meta"]["total"] == 1
    assert response["data"][0]["scheme_id"] == "IN-CENTRAL-STUDENT-PMUSP-CSSS"


def test_missing_auth_returns_contract_error():
    response = client.get("/api/v1/profile")
    assert response.status_code == 401
    payload = response.json()
    assert payload["success"] is False
    assert payload["error"]["code"] == "AUTH_REQUIRED"


def test_discovery_returns_honest_empty_result():
    response = client.post("/api/v1/discovery/matches", json={"category": "jobs", "profile": {}})
    assert response.status_code == 200
    assert response.json()["data"] == []
