from decimal import Decimal

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, event
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from ..controllers import item_management as controller
from ..dependencies.database import Base
from ..models import model_loader 
from ..models import menu_items as model
from ..models import order_details, orders
from ..schemas import menu_items as schema


@pytest.fixture
def db():
    """A fresh in-memory SQLite database for each test, so tests never touch MySQL."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    # SQLite ignores foreign keys unless they are switched on.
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


def make_item(db, name="Turkey Club", **overrides):
    """Create a menu item through the controller and return it."""
    data = {
        "name": name,
        "description": "Turkey, bacon, lettuce, tomato",
        "price": Decimal("8.99"),
        "calories": 650,
        "category": "Sandwiches",
    }
    data.update(overrides)
    return controller.create(db, schema.MenuItemCreate(**data))


# ---------------------------------------------------------------------------
# create
# ---------------------------------------------------------------------------

def test_create_saves_item_and_assigns_id(db):
    item = make_item(db)

    assert item.id is not None
    assert item.name == "Turkey Club"
    assert item.price == Decimal("8.99")
    assert item.calories == 650
    assert db.query(model.MenuItem).count() == 1


def test_create_with_only_required_fields(db):
    item = controller.create(db, schema.MenuItemCreate(name="Water", price=Decimal("1.00")))

    assert item.description is None
    assert item.calories is None
    assert item.category is None


def test_create_duplicate_name_returns_409(db):
    make_item(db, name="BLT")

    with pytest.raises(HTTPException) as exc:
        make_item(db, name="BLT")

    assert exc.value.status_code == 409
    # The failed insert was rolled back, so the session still works.
    assert db.query(model.MenuItem).count() == 1


def test_create_database_error_returns_500_and_rolls_back(mocker):
    db = mocker.Mock()
    db.commit.side_effect = SQLAlchemyError("connection lost")

    with pytest.raises(HTTPException) as exc:
        controller.create(db, schema.MenuItemCreate(name="BLT", price=Decimal("6.50")))

    assert exc.value.status_code == 500
    assert "connection lost" not in exc.value.detail  # no raw DB errors leak out
    db.rollback.assert_called_once()


# ---------------------------------------------------------------------------
# read_all / read_one
# ---------------------------------------------------------------------------

def test_read_all_empty_menu(db):
    assert controller.read_all(db) == []


def test_read_all_returns_every_item(db):
    make_item(db, name="BLT")
    make_item(db, name="Veggie Wrap")

    names = {item.name for item in controller.read_all(db)}

    assert names == {"BLT", "Veggie Wrap"}


def test_read_one_returns_matching_item(db):
    created = make_item(db)

    found = controller.read_one(db, created.id)

    assert found.id == created.id
    assert found.name == "Turkey Club"


def test_read_one_missing_item_returns_404(db):
    with pytest.raises(HTTPException) as exc:
        controller.read_one(db, 999)

    assert exc.value.status_code == 404


# ---------------------------------------------------------------------------
# update
# ---------------------------------------------------------------------------

def test_update_changes_only_fields_sent(db):
    item = make_item(db)

    updated = controller.update(db, item.id, schema.MenuItemUpdate(price=Decimal("9.49")))

    assert updated.price == Decimal("9.49")
    assert updated.name == "Turkey Club"  # untouched
    assert updated.calories == 650        # untouched


def test_update_can_clear_optional_field(db):
    item = make_item(db)

    updated = controller.update(db, item.id, schema.MenuItemUpdate(description=None))

    assert updated.description is None


def test_update_cannot_change_id(db):
    item = make_item(db)
    original_id = item.id

    # MenuItemUpdate has no id field, so an id sent by a client is dropped.
    request = schema.MenuItemUpdate(**{"id": 500, "name": "Club Deluxe"})
    updated = controller.update(db, item.id, request)

    assert updated.id == original_id
    assert updated.name == "Club Deluxe"


def test_update_missing_item_returns_404(db):
    with pytest.raises(HTTPException) as exc:
        controller.update(db, 999, schema.MenuItemUpdate(price=Decimal("1.00")))

    assert exc.value.status_code == 404


def test_update_to_existing_name_returns_409(db):
    make_item(db, name="BLT")
    wrap = make_item(db, name="Veggie Wrap")

    with pytest.raises(HTTPException) as exc:
        controller.update(db, wrap.id, schema.MenuItemUpdate(name="BLT"))

    assert exc.value.status_code == 409
    assert controller.read_one(db, wrap.id).name == "Veggie Wrap"


# ---------------------------------------------------------------------------
# delete
# ---------------------------------------------------------------------------

def test_delete_removes_item(db):
    item = make_item(db)

    response = controller.delete(db, item.id)

    assert response.status_code == 204
    assert db.query(model.MenuItem).count() == 0


def test_delete_missing_item_returns_404(db):
    with pytest.raises(HTTPException) as exc:
        controller.delete(db, 999)

    assert exc.value.status_code == 404


def test_delete_item_used_in_an_order_returns_409(db):
    item = make_item(db)
    order = orders.Order(customer_name="Jane", tracking_number="TRK-1", order_type="takeout")
    db.add(order)
    db.commit()
    db.add(order_details.OrderDetail(order_id=order.id, menu_item_id=item.id, amount=2))
    db.commit()

    with pytest.raises(HTTPException) as exc:
        controller.delete(db, item.id)

    assert exc.value.status_code == 409
    # The item and the order line are both untouched.
    assert controller.read_one(db, item.id) is not None
    detail = db.query(order_details.OrderDetail).one()
    assert detail.menu_item_id == item.id
