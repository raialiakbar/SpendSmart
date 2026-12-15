from datetime import date, timedelta
from decimal import Decimal

from app.dashboard import monthly_spending
from app.models import Budget, Transaction, WeeklySchedule
from conftest import create_user, login


def entry(amount, day=None, **fields):
    return dict(amount=amount, date=(day or date.today()).isoformat(),
                category="Food", **fields)


def test_monthly_limits_and_warnings(app, logged_in_client):
    client = logged_in_client
    client.post("/budgets", data={"amount": "10", "category": "Food"})
    client.post("/budgets", data={"amount": "20"})
    client.post("/transactions/new", data=entry("10"))
    client.post("/transactions/new", data=entry("50", type="income"))
    assert b"budget exceeded" not in client.get("/dashboard").data
    response = client.post("/transactions/new", data=entry("0.01"), follow_redirects=True)
    assert b"budget exceeded by" in response.data
    page = client.get("/dashboard").data
    assert page.count(b"budget exceeded") == 1
    assert b"0.01 EUR" in page
    client.post("/budgets", data={"amount": "11", "category": "Food"})
    assert b"budget exceeded" not in client.get("/dashboard").data
    with app.app_context():
        assert Budget.query.count() == 2
        budget_id = Budget.query.filter_by(category="Food").one().id
    client.post(f"/budgets/{budget_id}/delete")
    with app.app_context():
        assert Budget.query.count() == 1


def test_invalid_budgets(app, logged_in_client):
    for amount in ["0", "-1", "NaN", "1.001", "100000000"]:
        logged_in_client.post("/budgets", data={"amount": amount})
    logged_in_client.post("/budgets", data={"amount": "1", "category": "Unknown"})
    with app.app_context():
        assert Budget.query.count() == 0


def test_forecast_uses_only_elapsed_days_and_current_expenses(app):
    user_id = create_user(app)
    with app.app_context():
        entries = [
            Transaction(type="expense", amount=Decimal("10"), category="Food", date=day)
            for day in [date(2024, 1, 31), date(2024, 2, 1),
                        date(2024, 2, 10), date(2024, 2, 11)]
        ]
        entries.append(Transaction(type="income", amount=Decimal("200"), date=date(2024, 2, 2)))
        result = monthly_spending(user_id, entries, date(2024, 2, 10))
        assert result["spent"] == 20
        assert result["estimate"] == 58


def test_weekly_catch_up_and_stop(app, logged_in_client):
    client = logged_in_client
    today = date.today()
    start = today - timedelta(days=14)
    client.post("/transactions/new", data=entry("5", start, repeat="weekly",
                                                description="Lunch", payment_method="cash"))
    assert client.get("/transactions/export.csv").data.count(b"Lunch") == 3
    client.get("/dashboard")
    assert b"Stop repeating" in client.get("/transactions/").data
    with app.app_context():
        schedule = WeeklySchedule.query.one()
        assert schedule.next_due == today + timedelta(days=7)
        schedule_id = schedule.id
        assert [t.date for t in Transaction.query.order_by(Transaction.date)] == [
            start, today - timedelta(days=7), today
        ]
    client.post(f"/transactions/weekly/{schedule_id}/stop")
    with app.app_context():
        assert WeeklySchedule.query.count() == 0
        assert Transaction.query.count() == 3


def test_plans_are_private(app, logged_in_client):
    client = logged_in_client
    client.post("/budgets", data={"amount": "1"})
    client.post("/transactions/new", data=entry("5", repeat="weekly", description="Private"))
    with app.app_context():
        budget_id = Budget.query.one().id
        schedule_id = WeeklySchedule.query.one().id
    client.post("/logout")
    create_user(app, "bob", "bob@example.com")
    login(client, "bob")
    assert b"Private" not in client.get("/transactions/").data
    assert b"budget exceeded" not in client.get("/dashboard").data
    assert client.post(f"/budgets/{budget_id}/delete").status_code == 404
    assert client.post(f"/transactions/weekly/{schedule_id}/stop").status_code == 404


def test_future_weekly_income_waits_for_start_date(app, logged_in_client):
    client = logged_in_client
    assert b"All categories" in client.get("/budgets").data
    tomorrow = date.today() + timedelta(days=1)
    client.post("/transactions/new", data=entry("50", tomorrow, type="income", repeat="weekly"))
    client.get("/dashboard")
    with app.app_context():
        assert Transaction.query.count() == 0
        assert WeeklySchedule.query.one().next_due == tomorrow
