from datetime import date, datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from sqlalchemy.orm import Session

from ..models.payments import Payment


CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def get_sales_analytics(
    db_session: Session,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> dict:
    query = db_session.query(Payment).filter(
        Payment.transaction_status == "completed"
    )

    if start_date is not None:
        query = query.filter(
            Payment.payment_date >= datetime.combine(start_date, time.min)
        )

    if end_date is not None:
        day_after_end = end_date + timedelta(days=1)
        query = query.filter(
            Payment.payment_date < datetime.combine(day_after_end, time.min)
        )

    payments = query.order_by(Payment.payment_date.asc()).all()

    total_revenue = ZERO
    revenue_by_payment_type = {}
    daily_totals = {}

    for payment in payments:
        amount = Decimal(str(payment.amount)).quantize(
            CENT, rounding=ROUND_HALF_UP
        )
        payment_type = payment.payment_type.strip().lower()
        payment_day = payment.payment_date.date()

        total_revenue = (total_revenue + amount).quantize(CENT)

        revenue_by_payment_type[payment_type] = (
            revenue_by_payment_type.get(payment_type, ZERO) + amount
        ).quantize(CENT)

        if payment_day not in daily_totals:
            daily_totals[payment_day] = {
                "revenue": ZERO,
                "completed_payment_count": 0,
            }

        daily_totals[payment_day]["revenue"] = (
            daily_totals[payment_day]["revenue"] + amount
        ).quantize(CENT)
        daily_totals[payment_day]["completed_payment_count"] += 1

    daily_sales = [
        {
            "date": day,
            "revenue": values["revenue"],
            "completed_payment_count": values["completed_payment_count"],
        }
        for day, values in sorted(daily_totals.items())
    ]

    return {
        "start_date": start_date,
        "end_date": end_date,
        "total_revenue": total_revenue,
        "completed_payment_count": len(payments),
        "revenue_by_payment_type": revenue_by_payment_type,
        "daily_sales": daily_sales,
    }