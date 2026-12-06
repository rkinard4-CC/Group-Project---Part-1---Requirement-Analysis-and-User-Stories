from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..controllers.payments import (
    PaymentConflictError,
    PaymentNotFoundError,
    PaymentValidationError,
    get_order_payment_status,
    get_store_owner_revenue,
    process_order_payment,
)
from ..dependencies.database import get_db
from ..schemas.payments import (
    OrderPaymentStatusResponse,
    PaymentCreate,
    PaymentResponse,
    StoreOwnerRevenueResponse,
)

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.post(
    "/",
    response_model=PaymentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_payment(
    payment_input: PaymentCreate,
    db_session: Session = Depends(get_db),
) -> PaymentResponse:
    try:
        saved_payment = process_order_payment(
            db_session=db_session,
            order_id=payment_input.order_id,
            amount=payment_input.amount,
            payment_method=payment_input.payment_method,
            transaction_ref=payment_input.transaction_ref,
        )
        return saved_payment
    except PaymentNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except PaymentValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except PaymentConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.get(
    "/order/{order_id}",
    response_model=OrderPaymentStatusResponse,
    status_code=status.HTTP_200_OK,
)
def read_order_payment_status(
    order_id: int,
    db_session: Session = Depends(get_db),
) -> OrderPaymentStatusResponse:
    try:
        order_status_data = get_order_payment_status(
            db_session=db_session,
            order_id=order_id,
        )
        return order_status_data
    except PaymentNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.get(
    "/summary",
    response_model=StoreOwnerRevenueResponse,
    status_code=status.HTTP_200_OK,
)
def read_store_owner_revenue(
    payment_method: Optional[str] = Query(default=None),
    db_session: Session = Depends(get_db),
) -> StoreOwnerRevenueResponse:
    revenue_data = get_store_owner_revenue(
        db_session=db_session,
        payment_method=payment_method,
    )
    return revenue_data