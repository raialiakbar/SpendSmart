import csv
import io
from datetime import date
from decimal import Decimal

from app.extensions import db
from app.models import Transaction
from tests.conftest import create_user, login


def add_transaction(app, user_id, **fields):
    data = {"type": "expense", "amount": Decimal("10.00"), "category": "Food", "date": date(2026, 11, 1)}
    data.update(fields)
    with app.app_context():
        db.session.add(Transaction(user_id=user_id, **data))
        db.session.commit()


def read_csv(response):
    return list(csv.reader(io.StringIO(response.get_data(as_text=True))))


def test_export_requires_login(client):
    response = client.get("/transactions/export.csv")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_export_returns_csv_file(app, client):
    user_id = create_user(app)
    add_transaction(app, user_id, amount=Decimal("12.5"), description="Groceries", payment_method="card")
    login(client)

    response = client.get("/transactions/export.csv")

    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert "attachment" in response.headers["Content-Disposition"]
    rows = read_csv(response)
    assert rows[0] == ["date", "type", "category", "amount", "currency", "description", "payment_method"]
    assert rows[1] == ["2026-11-01", "expense", "Food", "12.50", "EUR", "Groceries", "card"]


def test_export_only_contains_own_transactions(app, client):
    alice_id = create_user(app)
    bob_id = create_user(app, username="bob", email="bob@example.com")
    add_transaction(app, alice_id, description="alice item")
    add_transaction(app, bob_id, description="bob item")
    login(client)

    rows = read_csv(client.get("/transactions/export.csv"))

    descriptions = [row[5] for row in rows[1:]]
    assert descriptions == ["alice item"]


def test_export_escapes_formulas(app, client):
    user_id = create_user(app)
    add_transaction(app, user_id, description="=1+1")
    login(client)

    rows = read_csv(client.get("/transactions/export.csv"))

    assert rows[1][5] == "'=1+1"
