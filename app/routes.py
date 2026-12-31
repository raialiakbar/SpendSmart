from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.auth import login_required
from app.dashboard import get_summary
from app.extensions import db
from app.models import Budget, CATEGORIES, User
from app.recurrence import post_due_transactions
from app.transactions import parse_amount


main = Blueprint("main", __name__)


@main.route("/")
def index():
    # Logged-in users go straight to their dashboard
    if session.get("user_id") and db.session.get(User, session["user_id"]):
        return redirect(url_for("main.dashboard"))
    return render_template("index.html")


@main.route("/dashboard")
@login_required
def dashboard():
    post_due_transactions(session["user_id"])
    summary = get_summary(session["user_id"])
    spending = summary["spending"]
    return render_template(
        "dashboard.html", summary=summary, spending=spending,
        currency=spending["currency"],
    )


@main.route("/budgets", methods=["GET", "POST"])
@login_required
def save_budget():
    user_id = session["user_id"]
    if request.method == "GET":
        return render_template(
            "budget_form.html", categories=CATEGORIES,
            currency=db.session.get(User, user_id).currency,
        )

    data, errors = {}, []
    parse_amount(request.form, data, errors)
    category = request.form.get("category", "")
    if category and category not in CATEGORIES:
        errors.append("Please choose a valid category.")
    if errors:
        for error in errors:
            flash(error, "error")
        return render_template(
            "budget_form.html", categories=CATEGORIES,
            currency=db.session.get(User, user_id).currency,
        ), 400

    budget = Budget.query.filter_by(user_id=user_id, category=category).first()
    if budget is None:
        budget = Budget(user_id=user_id, category=category)
        db.session.add(budget)
    budget.amount = data["amount"]
    db.session.commit()
    flash("Monthly budget saved.", "success")
    return redirect(url_for("main.dashboard"))


@main.post("/budgets/<int:budget_id>/delete")
@login_required
def delete_budget(budget_id):
    budget = Budget.query.filter_by(id=budget_id, user_id=session["user_id"]).first_or_404()
    db.session.delete(budget)
    db.session.commit()
    flash("Budget removed.", "success")
    return redirect(url_for("main.dashboard"))
