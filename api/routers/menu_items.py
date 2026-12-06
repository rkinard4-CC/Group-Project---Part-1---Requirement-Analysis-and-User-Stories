from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from ..controllers import item_management as controller
from ..schemas import menu_items as schema
from ..dependencies.database import get_db
from typing import Annotated
from fastapi import FastAPI, Query



router = APIRouter(
    tags=['Menu Items'],
    prefix="/menu_items"
)

@router.post("/", response_model=schema.MenuItem, status_code=status.HTTP_201_CREATED)
def create(request: schema.MenuItemCreate, db: Session = Depends(get_db)):
    return controller.create(db=db, request=request)

@router.get("/", response_model=list[schema.MenuItem])
def read_all(filters: Annotated[schema.MenuItemFilter, Query()], db: Session = Depends(get_db)):
    return controller.read_filtered(db, filters)


@router.get("/{item_id}", response_model=schema.MenuItem)
def read_one(item_id: int, db: Session = Depends(get_db)):
    return controller.read_one(db, item_id=item_id)


@router.put("/{item_id}", response_model=schema.MenuItem)
def update(item_id: int, request: schema.MenuItemUpdate, db: Session = Depends(get_db)):
    return controller.update(db=db, request=request, item_id=item_id)


@router.delete("/{item_id}")
def delete(item_id: int, db: Session = Depends(get_db)):
    return controller.delete(db=db, item_id=item_id)
