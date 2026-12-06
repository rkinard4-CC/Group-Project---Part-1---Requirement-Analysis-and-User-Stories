from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from ..controllers.order_tracking import (
    OrderTrackingNotFoundError,
    OrderTrackingValidationError,
    get_order_tracking,
    update_order_tracking
)
from ..dependencies.database import get_db
from ..schemas.order_tracking import OrderStageUpdate, OrderTrackingResponse

router = APIRouter(prefix = "/tracking", tags = ["Order Tracking"])

@router.get(
    "/{order_id}",
    response_model=OrderTrackingResponse,
    status_code=status.HTTP_200_OK,
)
def read_order_tracking(
        order_id: int,
        db_session: Session = Depends(get_db)
) -> OrderTrackingResponse:
    try:
        tracking_data = get_order_tracking(db_session = db_session, order_id = order_id)
        return tracking_data
    except OrderTrackingNotFoundError as e:
        raise HTTPException(status_code = status.HTTP_404_NOT_FOUND, detail = str(e)) from e

@router.put(
    "/{order_id}",
    response_model=OrderTrackingResponse,
    status_code=status.HTTP_200_OK,
)
def set_order_tracking_stage(
    order_id: int,
    stage_input: OrderStageUpdate,
    db_session: Session = Depends(get_db),
) -> OrderTrackingResponse:
    try:
        updated_data = update_order_tracking(
            db_session=db_session,
            order_id=order_id,
            stage=stage_input.stage,
            estimated_time_remaining=stage_input.estimated_time_remaining,
            status_desc=stage_input.status_desc,
        )
        return updated_data
    except OrderTrackingNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e
    except OrderTrackingValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e