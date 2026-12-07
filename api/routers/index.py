from . import orders, order_details, kitchen_queue, menu_items, promos, payments, sales_analytics



def load_routes(app):
    app.include_router(orders.router)
    app.include_router(order_details.router)
    app.include_router(kitchen_queue.router)
    app.include_router(menu_items.router)
    app.include_router(promos.router)
    app.include_router(payments.router)
    app.include_router(sales_analytics.router)