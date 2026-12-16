import csv
import io
from datetime import date
from decimal import Decimal, InvalidOperation

from flask import (
    Blueprint,
    Response,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.auth import login_required
from app.extensions import db
from app.models import CATEGORIES, PAYMENT_METHODS, TRANSACTION_TYPES, Transaction, WeeklySchedule
from app.recurrence import post_due_transactions
from app.dashboard import monthly_spending

transactions = Blueprint("transactions", __name__, url_prefix="/transactions")


def parse_amount(form, data, errors):
    raw_amount = form.get("amount", "").strip().replace(",", ".")

    if not raw_amount:
        errors.append("Please enter an amount.")
    else:
        try:
            amount = Decimal(raw_amount)
            if not amount.is_finite():
                errors.append("Please enter a valid amount.")
            elif amount <= 0:
                errors.append("Amount must be greater than 0.")
            elif amount.as_tuple().exponent < -2:
                errors.append("Amount can have at most 2 decimal places.")
            elif amount >= Decimal("100000000"):
                errors.append("Amount is too large.")
            else:
                data["amount"] = amount
        except InvalidOperation:
            errors.append("Please enter a valid amount.")


def parse_transaction_form(form):
    errors = []
    data = {}

    transaction_type = form.get("type", "expense")
    if transaction_type not in TRANSACTION_TYPES:
        errors.append("Please choose expense or income.")
    else:
        data["type"] = transaction_type

    parse_amount(form, data, errors)

    category = form.get("category", "").strip()
    if category not in CATEGORIES:
        errors.append("Please choose a category.")
    else:
        data["category"] = category

    raw_date = form.get("date", "").strip()
    if not raw_date:
        errors.append("Please enter a date.")
    else:
        try:
            data["date"] = date.fromisoformat(raw_date)
        except ValueError:
            errors.append("Please enter a valid date.")

    description = form.get("description", "").strip()
    if len(description) > 255:
        errors.append("Description can be at most 255 characters.")
    else:
        data["description"] = description or None

    payment_method = form.get("payment_method", "").strip()
    if payment_method and payment_method not in PAYMENT_METHODS:
        errors.append("Please choose a valid payment method.")
    else:
        data["payment_method"] = payment_method or None

    return data, errors


@transactions.route("/")
@login_required
def list_transactions():
    post_due_transactions(session["user_id"])
    user_transactions = (
        Transaction.query.filter_by(user_id=session["user_id"])
        .order_by(Transaction.date.desc(), Transaction.id.desc())
        .all()
    )
    return render_template(
        "transactions.html",
        transactions=user_transactions,
        schedules=WeeklySchedule.query.filter_by(user_id=session["user_id"]).order_by(
            WeeklySchedule.next_due
        ).all(),
        spending=monthly_spending(session["user_id"], user_transactions),
        transaction_types=TRANSACTION_TYPES,
    )


def csv_safe(value):
    # Stop spreadsheet apps from running text like "=SUM(...)" as a formula
    text = "" if value is None else str(value)
    if text.startswith(("=", "+", "-", "@")):
        return "'" + text
    return text


@transactions.route("/export.csv")
@login_required
def export_csv():
    post_due_transactions(session["user_id"])
    user_transactions = (
        Transaction.query.filter_by(user_id=session["user_id"])
        .order_by(Transaction.date.desc(), Transaction.id.desc())
        .all()
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["date", "type", "category", "amount", "currency", "description", "payment_method"])
    for transaction in user_transactions:
        writer.writerow([
            transaction.date.isoformat(),
            transaction.type,
            transaction.category,
            f"{transaction.amount:.2f}",
            transaction.user.currency,
            csv_safe(transaction.description),
            transaction.payment_method or "",
        ])

    filename = f"spendsmart-transactions-{date.today().isoformat()}.csv"
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


def get_own_transaction_or_404(transaction_id):
    return Transaction.query.filter_by(
        id=transaction_id, user_id=session["user_id"]
    ).first_or_404()


def render_form(form, title, status=200):
    return render_template(
        "transaction_form.html",
        form=form,
        title=title,
        categories=CATEGORIES,
        payment_methods=PAYMENT_METHODS,
        transaction_types=TRANSACTION_TYPES,
    ), status


@transactions.route("/new", methods=["GET", "POST"])
@login_required
def add_transaction():
    if request.method == "POST":
        data, errors = parse_transaction_form(request.form)

        weekly = request.form.get("repeat") == "weekly"
        if errors:
            for error in errors:
                flash(error, "error")
            return render_form(request.form, "Add transaction", 400)

        if weekly:
            start = data.pop("date")
            db.session.add(WeeklySchedule(
                user_id=session["user_id"], next_due=start, **data
            ))
            db.session.flush()
            post_due_transactions(session["user_id"])
            flash("Weekly schedule added.", "success")
        else:
            db.session.add(Transaction(user_id=session["user_id"], **data))
            flash(f"{TRANSACTION_TYPES[data['type']]} added.", "success")
        db.session.commit()
        return redirect(url_for("transactions.list_transactions"))

    transaction_type = request.args.get("type", "expense")
    if transaction_type not in TRANSACTION_TYPES:
        transaction_type = "expense"
    form = {"type": transaction_type, "date": date.today().isoformat()}
    return render_form(form, f"Add {transaction_type}")


@transactions.route("/<int:transaction_id>/edit", methods=["GET", "POST"])
@login_required
def edit_transaction(transaction_id):
    transaction = get_own_transaction_or_404(transaction_id)

    if request.method == "POST":
        data, errors = parse_transaction_form(request.form)

        if errors:
            for error in errors:
                flash(error, "error")
            return render_form(request.form, "Edit transaction", 400)

        for field, value in data.items():
            setattr(transaction, field, value)
        db.session.commit()

        flash("Transaction updated.", "success")
        return redirect(url_for("transactions.list_transactions"))

    form = {
        "type": transaction.type,
        "amount": f"{transaction.amount:.2f}",
        "category": transaction.category,
        "date": transaction.date.isoformat(),
        "description": transaction.description or "",
        "payment_method": transaction.payment_method or "",
    }
    return render_form(form, "Edit transaction")


@transactions.route("/<int:transaction_id>/delete", methods=["POST"])
@login_required
def delete_transaction(transaction_id):
    transaction = get_own_transaction_or_404(transaction_id)
    db.session.delete(transaction)
    db.session.commit()

    flash("Transaction deleted.", "success")
    return redirect(url_for("transactions.list_transactions"))


@transactions.post("/weekly/<int:schedule_id>/stop")
@login_required
def stop_weekly(schedule_id):
    schedule = WeeklySchedule.query.filter_by(
        id=schedule_id, user_id=session["user_id"]
    ).first_or_404()
    db.session.delete(schedule)
    db.session.commit()
    flash("Weekly repeats stopped. Existing entries are unchanged.", "success")
    return redirect(url_for("transactions.list_transactions"))
