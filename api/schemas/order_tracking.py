from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field

class OrderStageUpdate(BaseModel):
    stage: str = Field(..., min_length = 1, max_length = 40)
    estimated_time_remaining: Optional[int] = Field(default = None, ge = 0, le = 300)
    status_desc: Optional[str] = Field(default = None, max_length = 200)

class OrderTrackingResponse(BaseModel):
    model_config = ConfigDict(from_attributes = True)

    order_id: int
    stage: str
    stage_label: str
    progress_percent: int
    estimated_time_remaining: int
    status_desc: Optional[str] = None
    updated_at: Optional[datetime] = None