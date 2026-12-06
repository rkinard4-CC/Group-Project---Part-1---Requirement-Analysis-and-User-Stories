from datetime import datetime
from types import SimpleNamespace
from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from ..controllers.order_tracking import (
    OrderTrackingNotFoundError,
    OrderTrackingValidationError,
    get_order_tracking,
    update_order_tracking,
)
from ..dependencies.database import get_db
from ..routers.order_tracking import router as tracking_router

@pytest.fixture
def db_session(mocker):
    mock_session = mocker.Mock()
    return mock_session

@pytest.fixture
def client(db_session):
    app_instance = FastAPI()
    app_instance.include_router(tracking_router)

    def override_get_db():
        yield db_session

    app_instance.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app_instance)
    return test_client

def configure_tracking_queries(mock_session, order_record, tracking_record):
    def handle_query(model_cls):
        query_mock = mock_session.query.return_value
        filter_mock = query_mock.filter.return_value

        model_name = getattr(model_cls, "__name__", None)
        if model_name == "Order":
            filter_mock.first.return_value = order_record
        elif model_name == "OrderTracking":
            filter_mock.first.return_value = tracking_record
        else:
            filter_mock.first.return_value = None

        return query_mock

    mock_session.query.side_effect = handle_query

def test_get_order_tracking_endpoint_success(client):
    payload = {
        "order_id": 12,
        "stage": "cooking",
        "stage_label": "Cooking & Plating",
        "progress_percent": 70,
        "estimated_time_remaining": 10,
        "status_desc": "On the grill",
        "updated_at": datetime(2026, 12, 5, 22, 0, 0),
    }

    with patch(
        "api.routers.order_tracking.get_order_tracking",
        return_value=payload,
    ):
        response = client.get("/tracking/12")

    assert response.status_code == 200
    body = response.json()
    assert body["order_id"] == 12
    assert body["stage"] == "cooking"
    assert body["estimated_time_remaining"] == 10
    assert body["status_desc"] == "On the grill"

def test_get_order_tracking_endpoint_not_found(client):
    with patch(
        "api.routers.order_tracking.get_order_tracking",
        side_effect=OrderTrackingNotFoundError("Order 99 not found"),
    ):
        response = client.get("/tracking/99")

    assert response.status_code == 404

def test_update_order_tracking_endpoint_invalid_stage_returns_400(client):
    with patch(
        "api.routers.order_tracking.update_order_tracking",
        side_effect=OrderTrackingValidationError("Invalid order stage"),
    ):
        response = client.put(
            "/tracking/12",
            json={"stage": "flying_drone"},
        )

    assert response.status_code == 400

def test_get_order_tracking_defaults_when_no_tracking_row_exists(db_session):
    existing_order = SimpleNamespace(id=15)
    configure_tracking_queries(
        mock_session=db_session,
        order_record=existing_order,
        tracking_record=None,
    )

    result = get_order_tracking(db_session=db_session, order_id=15)

    assert result["order_id"] == 15
    assert result["stage"] == "order_received"
    assert result["progress_percent"] == 20
    assert result["estimated_time_remaining"] == 30
    assert result["status_desc"] == "Order received and queued for kitchen"

def test_update_order_tracking_creates_new_record(db_session):
    existing_order = SimpleNamespace(id=15)
    configure_tracking_queries(
        mock_session=db_session,
        order_record=existing_order,
        tracking_record=None,
    )

    with patch("api.controllers.order_tracking.OrderTracking") as mock_tracking_cls:
        created_record = SimpleNamespace(
            order_id=15,
            stage="preparing",
            estimated_time_remaining=14,
            status_desc="Chopping ingredients",
            updated_at=datetime(2026, 12, 5, 22, 0, 0),
        )
        mock_tracking_cls.return_value = created_record

        result = update_order_tracking(
            db_session=db_session,
            order_id=15,
            stage="preparing",
            estimated_time_remaining=14,
            status_desc="Chopping ingredients",
        )

    assert result["stage"] == "preparing"
    assert result["progress_percent"] == 45
    assert result["estimated_time_remaining"] == 14
    assert result["status_desc"] == "Chopping ingredients"
    db_session.add.assert_called_once_with(created_record)
    db_session.commit.assert_called_once()

def test_update_order_tracking_completed_sets_zero_time(db_session):
    existing_order = SimpleNamespace(id=15)
    configure_tracking_queries(
        mock_session=db_session,
        order_record=existing_order,
        tracking_record=None,
    )

    with patch("api.controllers.order_tracking.OrderTracking") as mock_tracking_cls:
        completed_record = SimpleNamespace(
            order_id=15,
            stage="completed",
            estimated_time_remaining=0,
            status_desc="Picked up",
            updated_at=datetime(2026, 12, 5, 22, 0, 0),
        )
        mock_tracking_cls.return_value = completed_record

        result = update_order_tracking(
            db_session=db_session,
            order_id=15,
            stage="completed",
            estimated_time_remaining=12,
            status_desc="Picked up",
        )

    assert result["stage"] == "completed"
    assert result["progress_percent"] == 100
    assert result["estimated_time_remaining"] == 0
    assert result["status_desc"] == "Picked up"
    db_session.add.assert_called_once_with(completed_record)
    db_session.commit.assert_called_once()

def test_update_order_tracking_missing_order_raises_not_found(db_session):
    configure_tracking_queries(
        mock_session=db_session,
        order_record=None,
        tracking_record=None,
    )

    with pytest.raises(OrderTrackingNotFoundError):
        update_order_tracking(
            db_session=db_session,
            order_id=999,
            stage="cooking",
        )