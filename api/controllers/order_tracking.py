from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session
from ..models.order_tracking import OrderTracking
from ..models.orders import Order

STAGE_DEFINITIONS = {
    "order_received": {
        "label": "Order Received",
        "progress": 20,
        "default_time": 30,
    },
    "preparing": {
        "label": "Preparing Food",
        "progress": 45,
        "default_time": 20,
    },
    "cooking": {
        "label": "Cooking & Plating",
        "progress": 70,
        "default_time": 10,
    },
    "ready_for_pickup": {
        "label": "Ready for Pickup / Handoff",
        "progress": 90,
        "default_time": 5,
    },
    "completed": {
        "label": "Completed",
        "progress": 100,
        "default_time": 0,
    },
}

class OrderTrackingNotFoundError(Exception):
    pass

class OrderTrackingValidationError(Exception):
    pass

def normalize_stage(raw_stage: str) -> str:
    stage = raw_stage.strip().lower().replace(" ", "_")
    if stage not in STAGE_DEFINITIONS:
        valid_stages = ", ".join(STAGE_DEFINITIONS.keys())
        raise OrderTrackingValidationError(f"Invalid order stage '{raw_stage}'")
    else:
        return stage

def resolve_time_remaining(
        stage: str,
        requested_time: Optional[int]
) -> int:
    stage_info = STAGE_DEFINITIONS[stage]
    if stage == "completed":
        return 0
    else:
        pass

    if requested_time is not None:
        if requested_time < 0:
            raise OrderTrackingValidationError(f"Requested time is less than 0")
        else:
            return requested_time
    else:
        default_time = int(stage_info["default_time"])
        return default_time

def format_tracking_payload(
        order_id: int,
        stage: str,
        time_remaining: int,
        status_desc: Optional[str],
        updated_at: Optional[datetime]
) -> dict:
    stage_info = STAGE_DEFINITIONS[stage]
    stage_label = str(stage_info["label"])
    progress_percent = int(stage_info["progress"])
    resolved_time: datetime

    if updated_at is not None:
        resolved_time = updated_at
    else:
        resolved_time = datetime.now()

    return {
        "order_id": order_id,
        "stage": stage,
        "stage_label": stage_label,
        "progress_percent": progress_percent,
        "estimated_time_remaining": time_remaining,
        "status_desc": status_desc,
        "updated_at": resolved_time
    }

def get_order_tracking(db_session: Session, order_id: int) -> dict:
    target_order = db_session.query(Order).filter(Order.id == order_id).first()

    if target_order is None:
        raise OrderTrackingNotFoundError(f"Order {order_id} not found")
    else:
        pass

    tracking_record = (db_session.query(OrderTracking).filter(OrderTracking.order_id == order_id).first())

    if tracking_record is not None:
        stage = normalize_stage(str(tracking_record.stage))
        time_remaining = resolve_time_remaining(stage = stage, requested_time = tracking_record.estimated_time_remaining)
        return format_tracking_payload(
            order_id = order_id,
            stage = stage,
            time_remaining = time_remaining,
            status_desc = tracking_record.status_desc,
            updated_at = tracking_record.updated_at
        )
    else:
        initial_stage = "order_received"
        default_time = int(STAGE_DEFINITIONS[initial_stage]["default_time"])
        return format_tracking_payload(
            order_id = order_id,
            stage = initial_stage,
            time_remaining = default_time,
            status_desc = "Order received and queued for kitchen",
            updated_at = datetime.now()
        )

def update_order_tracking(
    db_session: Session,
    order_id: int,
    stage: str,
    estimated_time_remaining: Optional[int] = None,
    status_desc: Optional[str] = None,
) -> dict:
    target_order = db_session.query(Order).filter(Order.id == order_id).first()
    if target_order is None:
        raise OrderTrackingNotFoundError(f"Order {order_id} not found")
    else:
        pass

    normalized_stage = normalize_stage(stage)
    time_remaining = resolve_time_remaining(stage = normalized_stage, requested_time = estimated_time_remaining)

    desc: Optional[str]
    if status_desc is not None and status_desc.strip() != "":
        desc = status_desc.strip()
    else:
        desc = None

    now_time = datetime.now()
    tracking_record = (db_session.query(OrderTracking).filter(OrderTracking.order_id == order_id).first())

    if tracking_record is not None:
        tracking_record.stage = normalized_stage
        tracking_record.estimated_time_remaining = time_remaining
        tracking_record.status_desc = desc
        tracking_record.updated_at = now_time
    else:
        tracking_record = OrderTracking(
            order_id=order_id,
            stage=normalized_stage,
            estimated_time_remaining=time_remaining,
            status_desc=desc,
            updated_at=now_time,
        )
        db_session.add(tracking_record)

    db_session.commit()
    db_session.refresh(tracking_record)

    return format_tracking_payload(
        order_id=order_id,
        stage=normalized_stage,
        time_remaining=time_remaining,
        status_desc=desc,
        updated_at=tracking_record.updated_at,
    )