
from datetime import date
from decimal import Decimal

from app.dashboard import get_summary
from app.extensions import db
from app.models import Transaction
from tests.conftest import create_user


def test_dashboard_returns_zero_totals_for_new_user(app):
    user_id = create_user(app)

    with app.app_context():
        summary = get_summary(user_id)

        assert summary["total_income"] == Decimal("0")
        assert summary["total_expenses"] == Decimal("0")
        assert summary["balance"] == Decimal("0")
        assert summary["transaction_count"] == 0
        assert summary["top_category"] is None
        assert summary["top_category_total"] == Decimal("0")


def test_dashboard_calculates_income_expenses_and_balance(app):
    user_id = create_user(app)

    with app.app_context():
        db.session.add_all([
            Transaction(
                user_id=user_id,
                type="income",
                amount=Decimal("2000.00"),
                category="Salary",
                date=date(2026, 11, 1),
            ),
            Transaction(
                user_id=user_id,
                type="expense",
                amount=Decimal("100.00"),
                category="Food",
                date=date(2026, 11, 5),
            ),
            Transaction(
                user_id=user_id,
                type="expense",
                amount=Decimal("50.00"),
                category="Food",
                date=date(2026, 11, 10),
            ),
            Transaction(
                user_id=user_id,
                type="expense",
                amount=Decimal("200.00"),
                category="Rent",
                date=date(2026, 12, 1),
            ),
        ])
        db.session.commit()

        summary = get_summary(user_id)

        assert summary["total_income"] == Decimal("2000.00")
        assert summary["total_expenses"] == Decimal("350.00")
        assert summary["balance"] == Decimal("1650.00")
        assert summary["transaction_count"] == 4

        assert summary["top_category"] == "Rent"
        assert summary["top_category_total"] == Decimal("200.00")

        assert summary["chart_data"] == {
            "income": 2000.0,
            "expenses": 350.0,
        }

        assert summary["monthly_chart_data"]["labels"] == [
            "2026-11",
            "2026-12",
        ]

        assert summary["monthly_chart_data"]["values"] == [
            150.0,
            200.0,
        ]
