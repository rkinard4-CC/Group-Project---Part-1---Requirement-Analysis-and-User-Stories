from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field

class PaymentCreate(BaseModel):
    order_id: int = Field(..., gt=0)
    amount: Decimal = Field(..., gt=Decimal("0.00"), max_digits=10, decimal_places=2)
    payment_method: str = Field(..., min_length=1, max_length=50)
    transaction_ref: Optional[str] = Field(default=None, max_length=120)

class PaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: int
    amount: Decimal
    payment_type: str
    transaction_status: str
    transaction_ref: Optional[str] = None
    created_at: Optional[datetime] = None

class OrderPaymentStatusResponse(BaseModel):
    order_id: int
    order_total: Decimal
    amount_paid: Decimal
    balance_due: Decimal
    is_paid: bool
    payments: list[PaymentResponse]

class StoreOwnerRevenueResponse(BaseModel):
    total_collected_revenue: Decimal
    completed_payment_count: int
    revenue_by_method: dict[str, Decimal]