from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from ..controllers.customer_feedback import (
    CustomerFeedbackValidationError,
    create_customer_feedback,
    list_store_feedback,
)
from ..dependencies.database import get_db
from ..schemas.customer_feedback import (
    CustomerFeedbackCreate,
    CustomerFeedbackItem,
    StoreFeedbackSummary,
)

router = APIRouter(prefix = "/feedback", tags = ["Customer Feedback"])

@router.post(
    "/",
    response_model = CustomerFeedbackItem,
    status_code = status.HTTP_201_CREATED,
)
def submit_customer_feedback(
    feedback_input: CustomerFeedbackCreate,
    db_session: Session = Depends(get_db),
) -> CustomerFeedbackItem:
    try:
        created_item = create_customer_feedback(
            db_session = db_session,
            comment = feedback_input.comment,
            sentiment = feedback_input.sentiment,
            topic = feedback_input.topic,
            rating = feedback_input.rating,
            order_id = feedback_input.order_id,
            customer_id = feedback_input.customer_id,
        )
        return created_item
    except CustomerFeedbackValidationError as e:
        raise HTTPException(
            status_code = status.HTTP_400_BAD_REQUEST,
            detail = str(e),
        ) from e

@router.get(
    "/store",
    response_model = StoreFeedbackSummary,
    status_code = status.HTTP_200_OK,
)
def get_store_feedback_overview(
    sentiment: Optional[str] = Query(default = None),
    topic: Optional[str] = Query(default = None),
    db_session: Session = Depends(get_db),
) -> StoreFeedbackSummary:
    try:
        summary_data = list_store_feedback(
            db_session = db_session,
            sentiment = sentiment,
            topic = topic,
        )
        return summary_data
    except CustomerFeedbackValidationError as e:
        raise HTTPException(
            status_code = status.HTTP_400_BAD_REQUEST,
            detail = str(e),
        ) from e