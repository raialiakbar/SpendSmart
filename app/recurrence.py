from datetime import date, timedelta

from app.extensions import db
from app.models import Transaction, WeeklySchedule


WEEK = timedelta(weeks=1)


def post_due_transactions(user_id, today=None):
    today = today or date.today()
    schedules = WeeklySchedule.query.filter_by(user_id=user_id).filter(
        WeeklySchedule.next_due <= today
    ).all()
    for schedule in schedules:
        due = schedule.next_due
        next_due = due + ((today - due) // WEEK + 1) * WEEK
        # Claim this range atomically so concurrent page loads cannot post it twice.
        claimed = WeeklySchedule.query.filter_by(
            id=schedule.id, user_id=user_id, next_due=due
        ).update({"next_due": next_due}, synchronize_session=False)
        if claimed:
            while due <= today:
                db.session.add(Transaction(
                    user_id=user_id, date=due, type=schedule.type,
                    amount=schedule.amount, category=schedule.category,
                    description=schedule.description, payment_method=schedule.payment_method,
                ))
                due += WEEK
    if schedules:
        db.session.commit()
