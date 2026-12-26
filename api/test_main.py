from fastapi.testclient import TestClient
from main import app

def test_health():
    with TestClient(app) as c:
        assert c.get("/api/health").json() == {"status": "ok"}

def test_products():
    with TestClient(app) as c:
        assert len(c.get("/api/products").json()) == 6

def test_order_total():
    with TestClient(app) as c:
        r = c.post("/api/orders", json={"items": [{"id": 1, "quantity": 2}]})
        assert r.status_code == 201 and r.json()["total"] == 798

def test_invalid_order():
    with TestClient(app) as c:
        assert c.post("/api/orders", json={"items": [{"id": 99, "quantity": 1}]}).status_code == 404
        assert c.post("/api/orders", json={"items": []}).status_code == 422
