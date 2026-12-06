from datetime import datetime
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship
from ..dependencies.database import Base

class OrderTracking(Base):
    __tablename__ = "order_tracking"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False, unique=True, index=True)
    stage = Column(String(40), nullable=False, default="order_received")
    estimated_time_remaining = Column(Integer, nullable=False, default=30)
    status_desc = Column(String(40), nullable=True)
    updated_at = Column(DateTime, nullable=False, default=datetime.now)

    order = relationship("Order")