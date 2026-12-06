from sqlalchemy.orm import Session
from fastapi import HTTPException, status, Response
from ..models import orders as model
from sqlalchemy.exc import SQLAlchemyError
from decimal import Decimal
from .promos import check_if_valid
import uuid


def create(db: Session, request):
    tracking_number = generate_tracking_number()

    if hasattr(request, "order_type") and request.order_type:
        order_type = request.order_type
    else:
        order_type = "takeout"

    if hasattr(request, "total_price") and request.total_price is not None:
        total_price = request.total_price
    else:
        total_price = Decimal("0.00")


    promo_id = getattr(request, "promotion_id", None)
    promotion = check_if_valid(db, promo_id)

    new_item = model.Order(
        customer_id=getattr(request, "customer_id", None),
        promotion_id= promotion.id,
        customer_name=request.customer_name,
        tracking_number=tracking_number,
        status="pending",
        order_type=order_type,
        total_price=total_price,
        description=request.description
    )

    try:
        db.add(new_item)
        db.commit()
        db.refresh(new_item)
    except SQLAlchemyError as e:
        db.rollback()
        if "orig" in e.__dict__:
            error = str(e.__dict__["orig"])
        else:
            error = str(e)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)

    return new_item


def read_all(db: Session):
    try:
        result = db.query(model.Order).all()
    except SQLAlchemyError as e:
        if "orig" in e.__dict__:
            error = str(e.__dict__["orig"])
        else:
            error = str(e)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)
    return result


def read_one(db: Session, item_id):
    try:
        item = db.query(model.Order).filter(model.Order.id == item_id).first()
        if not item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Id not found!")
    except HTTPException:
        raise
    except SQLAlchemyError as e:
        if "orig" in e.__dict__:
            error = str(e.__dict__["orig"])
        else:
            error = str(e)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)
    return item


def update(db: Session, item_id, request):
    try:
        item = db.query(model.Order).filter(model.Order.id == item_id)
        if not item.first():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Id not found!")
        promo_id = getattr(request, "promotion_id", None)
        promotion = check_if_valid(db, promo_id)
        update_data = request.model_dump(exclude_unset=True)
        item.update(update_data, synchronize_session=False)
        db.commit()
    except HTTPException:
        raise
    except SQLAlchemyError as e:
        if "orig" in e.__dict__:
            error = str(e.__dict__["orig"])
        else:
            error = str(e)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)
    return item.first()


def delete(db: Session, item_id):
    try:
        item = db.query(model.Order).filter(model.Order.id == item_id)
        if not item.first():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Id not found!")
        item.delete(synchronize_session=False)
        db.commit()
    except HTTPException:
        raise
    except SQLAlchemyError as e:
        if "orig" in e.__dict__:
            error = str(e.__dict__['orig'])
        else:
            error = str(e)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

def generate_tracking_number() -> str:
    unique_token = uuid.uuid4().hex[:8].upper()
    return f"GUEST-{unique_token}"

def create_guest_order(db: Session, request):
    tracking_number = generate_tracking_number()

    new_order = model.Order(
        customer_id = None,
        promotion_id = request.promotion_id,
        customer_name = request.customer_name,
        tracking_number = tracking_number,
        status = "pending",
        order_type = request.order_type,
        total_price = Decimal("0.00"),
        description = request.description
    )

    try:
        db.add(new_order)
        db.commit()
        db.refresh(new_order)
    except SQLAlchemyError as e:
        db.rollback()
        if "orig" in e.__dict__:
            error = str(e.__dict__['orig'])
        else:
            error = str(e)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error)

    return new_order