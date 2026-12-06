def filter_menu(db, category=None, name=None, min_price=None, max_price=None, max_calories=None):
    
    query= db.query(MenuItem)

    if category is not None:
        query = query.filter(MenuItem.category == category)

    if name is not None:
        name = name.lower()

        query = query.filter(func.lower(MenuItem.name).contains(name))
    
    if min_price is not None:
        query = query.filter(MenuItem.price >= min_price)

    if max_price is not None:
        query = query.filter(MenuItem.price <= max_price)

    if max_calories is not None:
        query = query.filter(MenuItem.calories <= max_calories)
    
    return query.all()

def filter_menu()