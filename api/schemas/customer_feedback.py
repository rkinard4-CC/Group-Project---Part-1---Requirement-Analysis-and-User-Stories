from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field

class CustomerFeedbackCreate(BaseModel):
    order_id: Optional[int] = Field(default = None, ge = 1)
    customer_id: Optional[int] = Field(default = None, ge = 1)
    sentiment: str = Field(default = "neutral", min_length = 1, max_length = 20)
    topic: str = Field(default = "general", min_length = 1, max_length = 40)
    rating: Optional[int] = Field(default = None, ge = 1, le = 5)
    comment: str = Field(..., min_length = 1, max_length = 1000)

class CustomerFeedbackItem(BaseModel):
    model_config = ConfigDict(from_attributes = True)

    id: int
    order_id: Optional[int] = None
    customer_id: Optional[int] = None
    sentiment: str
    topic: str
    rating: Optional[int] = None
    comment: str
    created_at: Optional[datetime] = None

class StoreFeedbackSummary(BaseModel):
    total_count: int
    liked_count: int
    disliked_count: int
    neutral_count: int
    average_rating: Optional[float] = None
    topic_breakdown: dict
    feedback_items: List[CustomerFeedbackItem]