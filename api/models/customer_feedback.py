from datetime import datetime
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from ..dependencies.database import Base

class CustomerFeedback(Base):
    __tablename__ = "customer_feedback"

    id = Column(Integer, primary_key = True, index = True, autoincrement = True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable = True, index = True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable = True, index = True)
    sentiment = Column(String(20), nullable = False, default = "neutral")
    topic = Column(String(40), nullable = False, default = "general")
    rating = Column(Integer, nullable = True)
    comment = Column(Text, nullable = False)
    created_at = Column(DateTime, nullable = False, default = datetime.now)

    order = relationship("Order")
    customer = relationship("Customer")