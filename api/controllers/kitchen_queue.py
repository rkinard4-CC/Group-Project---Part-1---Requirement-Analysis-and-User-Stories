from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from fastapi import HTTPException, status

from ..models import orders as model
from ..schemas import kitchen_queue as schema


ACTIVE_STATUSES = ("pending", "preparing")


ALLOWED_TRANSITIONS = {
    "pending": {"preparing", "cancelled"},
    "preparing": {"ready", "cancelled"},
    "ready": {"completed"},
    "completed": set(),
    "cancelled": set(),
}


def _get_order_or_404(db: Session, order_id: int) -> model.Order:
    order = db.query(model.Order).filter(model.Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return order


def read_queue(db: Session):
    try:
        return (
            db.query(model.Order)
            .filter(model.Order.status.in_(ACTIVE_STATUSES))
            .order_by(model.Order.order_date, model.Order.id)
            .all()
        )
    except SQLAlchemyError:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="Could not load the kitchen queue")


def update_status(db: Session, order_id: int, request: schema.StatusUpdate):
    try:
        order = _get_order_or_404(db, order_id)
        current = order.status
        if request.status not in ALLOWED_TRANSITIONS.get(current, set()):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                                detail=f"Can't move an order from '{current}' to '{request.status}'")
        order.status = request.status
        db.commit()
        db.refresh(order)
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="Could not update order status")
    return order
