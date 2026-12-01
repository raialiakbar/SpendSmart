"""Tests that users only see their own data and that pages need a login
(US-44 and US-45)."""

from decimal import Decimal

from app.extensions import db
from app.models import Transaction
from tests.conftest import create_user, login


def add_transaction(app, user_id, type_, category, amount, description=""):
    with app.app_context():
        db.session.add(
            Transaction(
                user_id=user_id,
                type=type_,
                category=category,
                amount=Decimal(amount),
                description=description,
            )
        )
        db.session.commit()


def test_dashboard_only_counts_own_transactions(app, client):
    alice_id = create_user(app, "alice", "alice@example.com")
    bob_id = create_user(app, "bob", "bob@example.com")
    add_transaction(app, alice_id, "income", "Salary", "1000.00")
    add_transaction(app, alice_id, "expense", "Food", "40.00")
    add_transaction(app, bob_id, "income", "Salary", "7777.00")
    add_transaction(app, bob_id, "expense", "Shopping", "5555.00")

    login(client, "alice")
    response = client.get("/dashboard")

    assert response.status_code == 200
    assert b"1000.00" in response.data
    assert b"960.00" in response.data  # alice's balance
    assert b"7777" not in response.data
    assert b"5555" not in response.data
    assert b"Shopping" not in response.data


def test_transaction_list_hides_other_users_data(app, client):
    alice_id = create_user(app, "alice", "alice@example.com")
    bob_id = create_user(app, "bob", "bob@example.com")
    add_transaction(app, alice_id, "expense", "Food", "12.00", "Alice lunch")
    add_transaction(app, bob_id, "expense", "Rent", "650.00", "Bob rent")

    login(client, "bob")
    response = client.get("/transactions/")

    assert b"Bob rent" in response.data
    assert b"Alice lunch" not in response.data


def test_logged_out_user_cannot_open_protected_pages(client):
    for url in ["/dashboard", "/transactions/", "/transactions/new"]:
        response = client.get(url)
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/login")


def test_logged_out_user_cannot_create_a_transaction(app, client):
    data = {"amount": "10", "category": "Food", "date": "2026-11-01"}

    response = client.post("/transactions/new", data=data)

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
    with app.app_context():
        assert Transaction.query.count() == 0