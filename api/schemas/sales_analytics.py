from datetime import date
from decimal import Decimal
from pydantic import BaseModel


class DailySales(BaseModel):
    date: date
    total_sales: Decimal
    order_count: int


class SalesAnalytics(BaseModel):
    start_date: date | None = None
    end_date: date | None = None
    total_sales: Decimal
    order_count: int
    average_order_value: Decimal
    daily_sales: list[DailySales]