
"""Dashboard calculations for an individual user."""

from calendar import monthrange
from datetime import date
from collections import defaultdict
from decimal import Decimal

from app.models import Budget, Transaction, User
from app.extensions import db


def get_summary(user_id):
    """Calculate dashboard totals and chart data for one user."""

    user_transactions = Transaction.query.filter_by(
        user_id=user_id
    ).all()

    total_income = Decimal("0")
    total_expenses = Decimal("0")

    expenses_by_category = defaultdict(Decimal)
    expenses_by_month = defaultdict(Decimal)

    for transaction in user_transactions:
        if transaction.type == "income":
            total_income += transaction.amount

        elif transaction.type == "expense":
            total_expenses += transaction.amount

            expenses_by_category[transaction.category] += (
                transaction.amount
            )

            month_key = transaction.date.strftime("%Y-%m")
            expenses_by_month[month_key] += transaction.amount

    top_category = max(
        expenses_by_category,
        key=expenses_by_category.get,
        default=None,
    )

    top_category_total = (
        expenses_by_category[top_category]
        if top_category is not None
        else Decimal("0")
    )

    sorted_months = sorted(expenses_by_month)

    chart_data = {
        "income": float(total_income),
        "expenses": float(total_expenses),
    }

    category_chart_data = {
        "labels": list(expenses_by_category.keys()),
        "values": [
            float(amount)
            for amount in expenses_by_category.values()
        ],
    }

    monthly_chart_data = {
        "labels": sorted_months,
        "values": [
            float(expenses_by_month[month])
            for month in sorted_months
        ],
    }

    return {
        "spending": monthly_spending(user_id, user_transactions),
        "total_income": total_income,
        "total_expenses": total_expenses,
        "balance": total_income - total_expenses,
        "transaction_count": len(user_transactions),
        "recent": sorted(user_transactions, key=lambda t: (t.date, t.id), reverse=True)[:6],
        "top_category": top_category,
        "top_category_total": top_category_total,
        "chart_data": chart_data,
        "category_chart_data": category_chart_data,
        "monthly_chart_data": monthly_chart_data,
    }


def monthly_spending(user_id, transactions, today=None):
    today = today or date.today()
    first = today.replace(day=1)
    days = monthrange(today.year, today.month)[1]
    totals = defaultdict(Decimal)
    for entry in transactions:
        if entry.type == "expense" and first <= entry.date <= today:
            totals[""] += entry.amount
            totals[entry.category] += entry.amount

    budgets = Budget.query.filter_by(user_id=user_id).order_by(Budget.category).all()
    return {
        "month": today.strftime("%B %Y"),
        "currency": db.session.get(User, user_id).currency,
        "spent": totals[""],
        "elapsed": today.day,
        "days": days,
        "estimate": (totals[""] * days / today.day).quantize(Decimal("0.01")),
        "budgets": [
            {"budget": budget, "spent": totals[budget.category],
             "over": totals[budget.category] - budget.amount}
            for budget in budgets
        ],
    }
