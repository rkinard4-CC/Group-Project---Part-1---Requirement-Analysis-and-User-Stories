from ..models.promotions import Promotion
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy import func
from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from fastapi import HTTPException, status, Response
from .filter_menu_items import filter_menu
from ..schemas import promotion as schema



def check_if_valid(db, id):
    
    promotion = db.query(Promotion).filter(Promotion.id == id).first()

    if promotion is None:
        raise HTTPException(
            status_code=404,
            detail="This is an invalid promo code."
        )

    if not promotion.is_active:
        raise HTTPException(
            status_code=400,
            detail="This promo code is no longer active."
        )

    if promotion.expiration_date is not None:
        if promotion.expiration_date <= datetime.now():
            raise HTTPException(
                status_code=400,
                detail="This promo code has expired."
            )

    return promotion

def calc_discount(total, discount_percent):
    total = Decimal(str(total))
    discount_percent = Decimal(str(discount_percent))

    discount = total * (discount_percent / 100)

    return discount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def apply_promo(db, id, total):
    
    promotion = check_if_valid(db, id)

    total = Decimal(str(total))

    if total < 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid total"
        )

    if not 0 <= promotion.discount_percent <=100:
        raise HTTPException(
            status_code=400,
            detail="This discount percentage is too high."
        )

    discount = calc_discount(total, promotion.discount_percent)

    final_total = total - discount
    
    return final_total




def _get_or_404(db: Session, item_id: int) -> Promotion:
    item = db.query(Promotion).filter(Promotion.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="promotion not found")
    return item


def create(db: Session, request: schema.PromotionCreate):
    new_item = Promotion(**request.model_dump())
    try:
        db.add(new_item)
        db.commit()
        db.refresh(new_item)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                            detail=f"A promotion named '{request.code}' already exists")
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="Could not create promotion")
    return new_item


def read_all(db: Session):
    try:
        return db.query(Promotion).all()
    except SQLAlchemyError:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="Could not load promotions")


def read_one(db: Session, item_id: int):
    try:
        return _get_or_404(db, item_id)
    except SQLAlchemyError:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="Could not load promotion")

def update(db: Session, item_id: int, request: schema.PromotionUpdate):
    try:
        item = _get_or_404(db, item_id)
        for key, value in request.model_dump(exclude_unset=True).items():
            setattr(item, key, value)
        db.commit()
        db.refresh(item)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                            detail="Another promotion already uses that name")
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="Could not update promotion")
    return item


def delete(db: Session, item_id: int):
    try:
        item = _get_or_404(db, item_id)
        db.delete(item)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="Could not delete promotion")
    return Response(status_code=status.HTTP_204_NO_CONTENT)