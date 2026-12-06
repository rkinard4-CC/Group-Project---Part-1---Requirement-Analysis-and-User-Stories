from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from fastapi import HTTPException, status, Response
from .filter_menu_items import filter_menu
from ..models import menu_items as model
from ..models.order_details import OrderDetail
from ..schemas import menu_items as schema


def _get_or_404(db: Session, item_id: int) -> model.MenuItem:
    item = db.query(model.MenuItem).filter(model.MenuItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")
    return item


def create(db: Session, request: schema.MenuItemCreate):
    new_item = model.MenuItem(**request.model_dump())
    try:
        db.add(new_item)
        db.commit()
        db.refresh(new_item)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                            detail=f"A menu item named '{request.name}' already exists")
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="Could not create menu item")
    return new_item


def read_all(db: Session):
    try:
        return db.query(model.MenuItem).all()
    except SQLAlchemyError:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="Could not load menu items")


def read_one(db: Session, item_id: int):
    try:
        return _get_or_404(db, item_id)
    except SQLAlchemyError:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="Could not load menu item")

def read_filtered(db: Session, filters: schema.MenuItemFilter):
    return filter_menu(db, filters)
    

def update(db: Session, item_id: int, request: schema.MenuItemUpdate):
    try:
        item = _get_or_404(db, item_id)
        for key, value in request.model_dump(exclude_unset=True).items():
            setattr(item, key, value)
        db.commit()
        db.refresh(item)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                            detail="Another menu item already uses that name")
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="Could not update menu item")
    return item


def delete(db: Session, item_id: int):
    try:
        item = _get_or_404(db, item_id)
        in_orders = db.query(OrderDetail).filter(OrderDetail.menu_item_id == item_id).first()
        if in_orders:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                                detail="This item appears in existing orders and can't be removed")
        db.delete(item)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="Could not delete menu item")
    return Response(status_code=status.HTTP_204_NO_CONTENT)