from fastapi.testclient import TestClient
import pytest
from ..dependencies.database import Base

Base.metadata.create_all = lambda *args, **kwargs: None

from ..controllers import orders as controller
from ..main import app
from ..models import orders as model
from ..schemas import orders as schema

# Create a test client for the app
client = TestClient(app)


@pytest.fixture
def db_session(mocker):
    return mocker.Mock()


def test_create_order(db_session):
    # Create a sample order
    order_data = {
        "customer_name": "John Doe",
        "description": "Test order"
    }

    order_object = model.Order(**order_data)

    # Call the create function
    created_order = controller.create(db_session, order_object)

    # Assertions
    assert created_order is not None
    assert created_order.customer_name == "John Doe"
    assert created_order.description == "Test order"

def test_create_guest_order_without_account(db_session):
    # Created a sample guest request
    guest_request = schema.GuestOrderCreate(
        customer_name = "Guest Customer",
        order_type = "takeout",
        description = "No account needed"
    )

    created_order = controller.create_guest_order(db_session, guest_request)

    assert isinstance(created_order, model.Order)
    assert created_order.customer_id is None
    assert created_order.customer_name == "Guest Customer"
    assert created_order.order_type == "takeout"
    assert created_order.status == "pending"
    assert created_order.tracking_number.startswith("GUEST-")
    db_session.add.assert_called_once_with(created_order)
    db_session.commit.assert_called_once()