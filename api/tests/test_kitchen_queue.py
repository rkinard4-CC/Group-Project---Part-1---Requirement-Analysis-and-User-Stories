from datetime import datetime
from decimal import Decimal

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, event
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from ..controllers import kitchen_queue as controller
from ..dependencies.database import Base
from ..models import model_loader
from ..models import menu_items, order_details, orders
from ..schemas import kitchen_queue as schema


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(bind=engine)
    session = sessionmaker(bind=engine, autocommit=False, autoflush=False)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def make_order(db, tracking="TRK-1", status="pending", order_date=None):
    order = orders.Order(
        customer_name="Jane",
        tracking_number=tracking,
        order_type="takeout",
        status=status,
        order_date=order_date or datetime(2026, 12, 6, 12, 0),
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


def test_queue_is_empty_with_no_orders(db):
    assert controller.read_queue(db) == []


def test_queue_only_shows_active_orders(db):
    make_order(db, "TRK-1", status="pending")
    make_order(db, "TRK-2", status="preparing")
    make_order(db, "TRK-3", status="ready")
    make_order(db, "TRK-4", status="completed")
    make_order(db, "TRK-5", status="cancelled")

    tracking = {o.tracking_number for o in controller.read_queue(db)}

    assert tracking == {"TRK-1", "TRK-2"}


def test_queue_is_oldest_first(db):
    make_order(db, "LATE", order_date=datetime(2026, 12, 6, 12, 30))
    make_order(db, "EARLY", order_date=datetime(2026, 12, 6, 12, 0))

    tracking = [o.tracking_number for o in controller.read_queue(db)]

    assert tracking == ["EARLY", "LATE"]


def test_queue_includes_items_to_make(db):
    item = menu_items.MenuItem(name="BLT", price=Decimal("6.50"))
    db.add(item)
    order = make_order(db)
    db.add(order_details.OrderDetail(order_id=order.id, menu_item_id=item.id, amount=2))
    db.commit()

    [queued] = controller.read_queue(db)
    ticket = schema.QueueOrder.model_validate(queued)

    assert ticket.order_details[0].amount == 2
    assert ticket.order_details[0].menu_item.name == "BLT"



@pytest.mark.parametrize("current, new", [
    ("pending", "preparing"),
    ("preparing", "ready"),
    ("ready", "completed"),
    ("pending", "cancelled"),
    ("preparing", "cancelled"),
])
def test_allowed_status_changes(db, current, new):
    order = make_order(db, status=current)

    updated = controller.update_status(db, order.id, schema.StatusUpdate(status=new))

    assert updated.status == new


@pytest.mark.parametrize("current, new", [
    ("pending", "ready"),
    ("ready", "preparing"),
    ("ready", "cancelled"),
    ("completed", "pending"),
    ("cancelled", "preparing"),
])
def test_disallowed_status_changes_return_409(db, current, new):
    order = make_order(db, status=current)

    with pytest.raises(HTTPException) as exc:
        controller.update_status(db, order.id, schema.StatusUpdate(status=new))

    assert exc.value.status_code == 409
    db.refresh(order)
    assert order.status == current


def test_update_status_missing_order_returns_404(db):
    with pytest.raises(HTTPException) as exc:
        controller.update_status(db, 999, schema.StatusUpdate(status="preparing"))

    assert exc.value.status_code == 404


def test_unknown_status_is_rejected_by_schema():
    with pytest.raises(ValueError):
        schema.StatusUpdate(status="burnt")


def test_update_status_database_error_returns_500_and_rolls_back(mocker):
    db = mocker.Mock()
    db.query.return_value.filter.return_value.first.return_value = orders.Order(status="pending")
    db.commit.side_effect = SQLAlchemyError("connection lost")

    with pytest.raises(HTTPException) as exc:
        controller.update_status(db, 1, schema.StatusUpdate(status="preparing"))

    assert exc.value.status_code == 500
    db.rollback.assert_called_once()
