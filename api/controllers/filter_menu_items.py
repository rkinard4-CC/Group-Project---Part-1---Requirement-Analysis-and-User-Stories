from ..schemas.menu_items import MenuItemFilter
from ..models.menu_items import  MenuItem
from sqlalchemy import func

def filter_menu(db, filters: MenuItemFilter):
    
    query= db.query(MenuItem)

    if filters.category is not None:
        query = query.filter(MenuItem.category == filters.category)

    if filters.name is not None:
        name = filters.name.lower()

        query = query.filter(func.lower(MenuItem.name).contains(name))
    
    if filters.min_price is not None:
        query = query.filter(MenuItem.price >= filters.min_price)

    if filters.max_price is not None:
        query = query.filter(MenuItem.price <= filters.max_price)

    if filters.max_calories is not None:
        query = query.filter(MenuItem.calories <= filters.max_calories)
    
    return query.all()