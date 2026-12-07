from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..controllers.sales_analytics import get_sales_analytics
from ..dependencies.database import get_db
from ..schemas.sales_analytics import SalesAnalyticsResponse


router = APIRouter(
    prefix="/sales-analytics",
    tags=["Sales Analytics"],
)


@router.get("/", response_model=SalesAnalyticsResponse)
def read_sales_analytics(
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    db_session: Session = Depends(get_db),
) -> SalesAnalyticsResponse:
    if start_date is not None and end_date is not None and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="start_date must be on or before end_date",
        )

    return get_sales_analytics(
        db_session=db_session,
        start_date=start_date,
        end_date=end_date,
    )