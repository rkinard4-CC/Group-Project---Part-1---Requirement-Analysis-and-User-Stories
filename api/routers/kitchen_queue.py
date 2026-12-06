from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..controllers import kitchen_queue as controller
from ..schemas import kitchen_queue as schema
from ..dependencies.database import get_db

router = APIRouter(
    tags=['Kitchen Queue'],
    prefix="/kitchen"
)


@router.get("/queue", response_model=list[schema.QueueOrder])
def read_queue(db: Session = Depends(get_db)):
    return controller.read_queue(db)


@router.put("/orders/{order_id}/status", response_model=schema.QueueOrder)
def update_status(order_id: int, request: schema.StatusUpdate, db: Session = Depends(get_db)):
    return controller.update_status(db=db, order_id=order_id, request=request)
