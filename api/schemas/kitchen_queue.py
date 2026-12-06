from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict


OrderStatus = Literal["pending", "preparing", "ready", "completed", "cancelled"]


class StatusUpdate(BaseModel):
    status: OrderStatus


class QueueMenuItem(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


class QueueLine(BaseModel):
    amount: int
    menu_item: Optional[QueueMenuItem] = None

    model_config = ConfigDict(from_attributes=True)


class QueueOrder(BaseModel):
    id: int
    tracking_number: str
    customer_name: str
    order_type: str
    status: str
    order_date: Optional[datetime] = None
    description: Optional[str] = None
    order_details: list[QueueLine] = []

    model_config = ConfigDict(from_attributes=True)
