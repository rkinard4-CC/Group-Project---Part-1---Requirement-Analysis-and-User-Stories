from ..models.promotions import Promotion
from datetime import datetime
from decimal import Decimal
from sqlalchemy import func
from fastapi import HTTPException

def check_if_valid(db, code):
    code = code.strip().lower()

    promotion = db.query(Promotion).filter(func.lower(Promotion.code) == code).first()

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

    return discount.round(discount, 2)


def apply_promo(db, code, total):
    
    promotion = check_if_valid(db, code)

    total = Decimal(str(total))

    if total < 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid total"
        )

    if not 0 <= promotion.discount_percent <=100
        raise HTTPException(
            status_code=400,
            detail="This discount percentage is too high."
        )

    discount = calc_discount(total, promotion.discount_percent)

    final_total = total - discount
    
    return {
        "Promotion_id": Promotion_id,
        "Code": promotion.code,
        "Original_Total": total,
        "Discount_Percent": promotion.discount_percent,
        "Discount_Amount": discount,
        "Final_Total": final_total.
    }