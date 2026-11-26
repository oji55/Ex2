"""Tests for the Finance Tracker API."""

import pytest

from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


@pytest.fixture(autouse=True)
def reset_expenses():
    import app as app_module

    app_module.expenses.clear()
    app_module.next_id = 1


def test_home(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.get_json()["message"] == "Finance Tracker API"


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "healthy"


def test_get_expenses_empty(client):
    response = client.get("/expenses")
    assert response.status_code == 200
    assert response.get_json() == {"expenses": [], "count": 0}


def test_add_expense(client):
    response = client.post(
        "/expenses", json={"description": "Lunch", "amount": 12.5}
    )
    assert response.status_code == 201
    assert response.get_json() == {"id": 1, "description": "Lunch", "amount": 12.5}


def test_add_expense_invalid(client):
    response = client.post("/expenses", json={"description": "Lunch"})
    assert response.status_code == 400
    response = client.post(
        "/expenses", json={"description": "Lunch", "amount": -5}
    )
    assert response.status_code == 400


def test_get_expense(client):
    client.post("/expenses", json={"description": "Coffee", "amount": 3})
    response = client.get("/expenses/1")
    assert response.status_code == 200
    assert response.get_json()["description"] == "Coffee"


def test_get_expense_not_found(client):
    response = client.get("/expenses/999")
    assert response.status_code == 404


def test_delete_expense(client):
    client.post("/expenses", json={"description": "Book", "amount": 20})
    response = client.delete("/expenses/1")
    assert response.status_code == 200
    assert response.get_json()["message"] == "expense deleted"
    assert client.get("/expenses").get_json()["count"] == 0
