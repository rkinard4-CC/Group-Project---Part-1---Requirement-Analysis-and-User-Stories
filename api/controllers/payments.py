from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional
from sqlalchemy.orm import Session
from ..models.orders import Order
from ..models.payments import Payment
from .promos import apply_promo

ZERO = Decimal("0.00")
TWO_PLACES = Decimal("0.01")

class PaymentNotFoundError(Exception):
    pass

class PaymentValidationError(Exception):
    pass

class PaymentConflictError(Exception):
    pass

def to_currency_decimal(val: object) -> Decimal:
    if val is None:
        return ZERO
    else:
        pass

    if isinstance(val, Decimal):
        decimal_value = val
    else:
        decimal_value = Decimal(str(val))

    quantized_value = decimal_value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    return quantized_value

def sum_completed_payments(payment_records: list[Payment]) -> Decimal:
    total_paid = ZERO
    for payment_item in payment_records:
        if payment_item.transaction_status == "completed":
            item_amount = to_currency_decimal(payment_item.amount)
            total_paid = (total_paid + item_amount).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        else:
            continue
    return total_paid

def get_order_total(db: Session, target_order: Order) -> Decimal:
    raw_total = getattr(target_order, "total_amount", None)
    order_total = to_currency_decimal(raw_total)
    promo = getattr(target_order, "promotion_id", None)
    if promo:
        return apply_promo (db, promo, order_total)
    else:
        return order_total

def process_order_payment(
        db_session: Session,
        order_id: int,
        amount: Decimal,
        payment_method: str,
        transaction_ref: Optional[str] = None
) -> Payment:
    target_order = db_session.query(Order).filter(Order.id == order_id).first()
    if target_order is None:
        raise PaymentNotFoundError(f"Order {order_id} not found")
    else:
        pass

    cleaned_method = payment_method.strip().lower()
    if cleaned_method == "":
        raise PaymentValidationError("Payment method is required")
    else:
        pass

    payment_amount = to_currency_decimal(amount)
    if payment_amount <= ZERO:
        raise PaymentValidationError(f"Payment amount must be greater than zero")
    else:
        pass

    order_total = get_order_total(db_session, target_order)
    existing_payments = (
        db_session.query(Payment).filter(Payment.order_id == order_id).all()
    )
    already_paid = sum_completed_payments(existing_payments)
    remaining_balance = (order_total - already_paid).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)

    if order_total > ZERO and remaining_balance <= ZERO:
        raise PaymentConflictError(f"Order {order_id} already paid in full")
    else:
        pass

    if order_total > ZERO and payment_amount > remaining_balance:
        raise PaymentValidationError(f"Payment amount ({payment_amount:.2f}) exceeds remaining balance ({remaining_balance:.2f})")
    else:
        pass

    cleaned_ref: Optional[str]
    if transaction_ref is not None and transaction_ref.strip() != "":
        cleaned_ref = transaction_ref.strip()
    else:
        cleaned_ref = None

    new_payment = Payment(
        order_id = order_id,
        amount = payment_amount,
        payment_type = cleaned_method,
        transaction_status = "completed",
        transaction_ref = cleaned_ref,
        payment_date = datetime.now()
    )

    db_session.add(new_payment)
    db_session.commit()
    db_session.refresh(new_payment)
    return new_payment

def get_order_payment_status(
        db_session: Session,
        order_id: int
) -> dict:
    target_order = db_session.query(Order).filter(Order.id == order_id).first()
    if target_order is None:
        raise PaymentNotFoundError(f"Order {order_id} not found")
    else:
        pass

    order_payments = (
        db_session.query(Payment).filter(Payment.order_id == order_id).order_by(Payment.id.asc()).all()
    )
    order_total = get_order_total(db_session, target_order)
    amount_paid = sum_completed_payments(order_payments)
    raw_balance = (order_total - amount_paid).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)

    balance_due: Decimal
    if raw_balance > ZERO:
        balance_due = raw_balance
    else:
        balance_due = ZERO

    is_paid: bool
    if order_total > ZERO and balance_due == ZERO:
        is_paid = True
    else:
        is_paid = False

    return {
        "order_id": target_order.id,
        "order_total": order_total,
        "amount_paid": amount_paid,
        "balance_due": balance_due,
        "is_paid": is_paid,
        "payments": order_payments,
    }

def get_store_owner_revenue(
    db_session: Session,
    payment_method: Optional[str] = None
) -> dict:
    method_filter: Optional[str]
    if payment_method is not None and payment_method.strip() != "":
        method_filter = payment_method.strip().lower()
    else:
        method_filter = None

    query = db_session.query(Payment).filter(Payment.status == "completed")
    if method_filter is not None:
        query = query.filter(Payment.payment_method == method_filter)
    else:
        pass

    completed_records = query.all()

    total_collected_revenue = ZERO
    completed_payment_count = 0
    revenue_by_method: dict[str, Decimal] = {}

    for payment_record in completed_records:
        payment_value = to_currency_decimal(payment_record.amount)
        payment_type = str(payment_record.payment_method).strip().lower()

        total_collected_revenue = (total_collected_revenue + payment_value).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        completed_payment_count = completed_payment_count + 1

        if payment_type in revenue_by_method:
            existing_total = revenue_by_method[payment_type]
            revenue_by_method[payment_type] = (existing_total + payment_value).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        else:
            revenue_by_method[payment_type] = payment_value

    return {
        "total_collected_revenue": total_collected_revenue,
        "completed_payment_count": completed_payment_count,
        "revenue_by_method": revenue_by_method,
    }