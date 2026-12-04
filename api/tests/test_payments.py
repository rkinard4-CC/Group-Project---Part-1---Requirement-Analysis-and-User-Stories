from datetime import datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from ..controllers.payments import (
    PaymentConflictError,
    PaymentNotFoundError,
    PaymentValidationError,
    get_order_payment_status,
    get_store_owner_revenue,
    process_order_payment,
)
from ..dependencies.database import get_db
from ..models.payments import Payment
from ..routers.payments import router as payments_router


@pytest.fixture
def db_session(mocker):
    mock_session = mocker.Mock()
    return mock_session

@pytest.fixture
def client(db_session):
    app = FastAPI()
    app.include_router(payments_router)

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)
    return test_client

def _configure_session_queries(mock_session, order_record, payment_records):
    def handle_query(model_cls):
        query_mock = mock_session.query.return_value
        filter_mock = query_mock.filter.return_value
        order_by_mock = filter_mock.order_by.return_value

        if model_cls.__name__ == "Order":
            filter_mock.first.return_value = order_record
        elif model_cls is Payment:
            filter_mock.all.return_value = payment_records
            order_by_mock.all.return_value = payment_records
        else:
            filter_mock.first.return_value = None
            filter_mock.all.return_value = []
            order_by_mock.all.return_value = []

        return query_mock

    mock_session.query.side_effect = handle_query

def test_create_payment_success(client, db_session):
    created_payment = {
        "id": 1,
        "order_id": 10,
        "amount": Decimal("25.50"),
        "payment_method": "card",
        "status": "completed",
        "transaction_ref": "txn_001",
        "created_at": datetime(2026, 12, 4, 12, 0, 0),
    }

    with patch(
        "api.routers.payments.process_order_payment",
        return_value=created_payment,
    ) as mock_process_payment:
        response = client.post(
            "/payments/",
            json={
                "order_id": 10,
                "amount": "25.50",
                "payment_method": "card",
                "transaction_ref": "txn_001",
            },
        )

    assert response.status_code == 201
    response_data = response.json()
    assert response_data["order_id"] == 10
    assert Decimal(str(response_data["amount"])) == Decimal("25.50")
    mock_process_payment.assert_called_once_with(
        db_session=db_session,
        order_id=10,
        amount=Decimal("25.50"),
        payment_method="card",
        transaction_ref="txn_001",
    )

def test_create_payment_invalid_decimal_scale_returns_422(client):
    response = client.post(
        "/payments/",
        json={
            "order_id": 10,
            "amount": "25.555",
            "payment_method": "card",
        },
    )

    assert response.status_code == 422

def test_create_payment_order_not_found_returns_404(client):
    with patch(
        "api.routers.payments.process_order_payment",
        side_effect=PaymentNotFoundError("Order 99 not found"),
    ):
        response = client.post(
            "/payments/",
            json={
                "order_id": 99,
                "amount": "15.00",
                "payment_method": "cash",
            },
        )

    assert response.status_code == 404


def test_create_payment_overpayment_returns_400(client):
    with patch(
        "api.routers.payments.process_order_payment",
        side_effect=PaymentValidationError("Payment amount exceeds remaining balance"),
    ):
        response = client.post(
            "/payments/",
            json={
                "order_id": 10,
                "amount": "200.00",
                "payment_method": "card",
            },
        )

    assert response.status_code == 400

def test_create_payment_already_paid_returns_409(client):
    with patch(
        "api.routers.payments.process_order_payment",
        side_effect=PaymentConflictError("Order 10 is already paid in full"),
    ):
        response = client.post(
            "/payments/",
            json={
                "order_id": 10,
                "amount": "5.00",
                "payment_method": "cash",
            },
        )

    assert response.status_code == 409

def test_get_order_payment_status_success(client):
    status_data = {
        "order_id": 10,
        "order_total": Decimal("40.00"),
        "amount_paid": Decimal("15.00"),
        "balance_due": Decimal("25.00"),
        "is_paid": False,
        "payments": [],
    }

    with patch(
        "api.routers.payments.get_order_payment_status",
        return_value=status_data,
    ):
        response = client.get("/payments/order/10")

    assert response.status_code == 200
    response_data = response.json()
    assert Decimal(str(response_data["order_total"])) == Decimal("40.00")
    assert Decimal(str(response_data["amount_paid"])) == Decimal("15.00")
    assert Decimal(str(response_data["balance_due"])) == Decimal("25.00")
    assert response_data["is_paid"] is False

def test_get_order_payment_status_not_found_returns_404(client):
    with patch(
        "api.routers.payments.get_order_payment_status",
        side_effect=PaymentNotFoundError("Order 404 not found"),
    ):
        response = client.get("/payments/order/404")

    assert response.status_code == 404

def test_get_store_owner_revenue_summary_with_method_filter(client, db_session):
    revenue_data = {
        "total_collected_revenue": Decimal("350.00"),
        "completed_payment_count": 9,
        "revenue_by_method": {
            "card": Decimal("350.00"),
        },
    }

    with patch(
        "api.routers.payments.get_store_owner_revenue",
        return_value=revenue_data,
    ) as mock_revenue:
        response = client.get("/payments/summary?payment_method=card")

    assert response.status_code == 200
    response_data = response.json()
    assert Decimal(str(response_data["total_collected_revenue"])) == Decimal("350.00")
    assert response_data["completed_payment_count"] == 9
    mock_revenue.assert_called_once_with(
        db_session=db_session,
        payment_method="card",
    )

def test_process_order_payment_controller_success(db_session):
    existing_order = SimpleNamespace(id=4, total_amount=Decimal("30.00"))
    existing_payment = Payment(
        id=1,
        order_id=4,
        amount=Decimal("10.00"),
        payment_method="cash",
        status="completed",
    )
    _configure_session_queries(
        mock_session=db_session,
        order_record=existing_order,
        payment_records=[existing_payment],
    )

    saved_payment = process_order_payment(
        db_session=db_session,
        order_id=4,
        amount=Decimal("12.346"),
        payment_method="card",
        transaction_ref="txn_004",
    )

    assert saved_payment.amount == Decimal("12.35")
    assert saved_payment.payment_method == "card"
    db_session.add.assert_called_once_with(saved_payment)
    db_session.commit.assert_called_once()

def test_process_order_payment_controller_missing_order_raises_not_found(db_session):
    _configure_session_queries(
        mock_session=db_session,
        order_record=None,
        payment_records=[],
    )

    with pytest.raises(PaymentNotFoundError):
        process_order_payment(
            db_session=db_session,
            order_id=999,
            amount=Decimal("20.00"),
            payment_method="card",
        )

def test_process_order_payment_controller_blank_method_raises_validation_error(
    db_session,
):
    existing_order = SimpleNamespace(id=4, total_amount=Decimal("30.00"))
    _configure_session_queries(
        mock_session=db_session,
        order_record=existing_order,
        payment_records=[],
    )

    with pytest.raises(PaymentValidationError):
        process_order_payment(
            db_session=db_session,
            order_id=4,
            amount=Decimal("15.00"),
            payment_method="   ",
        )

def test_process_order_payment_controller_rejects_non_positive_amount(db_session):
    existing_order = SimpleNamespace(id=4, total_amount=Decimal("30.00"))
    _configure_session_queries(
        mock_session=db_session,
        order_record=existing_order,
        payment_records=[],
    )

    with pytest.raises(PaymentValidationError):
        process_order_payment(
            db_session=db_session,
            order_id=4,
            amount=Decimal("0.00"),
            payment_method="card",
        )

def test_process_order_payment_controller_rejects_overpayment(db_session):
    existing_order = SimpleNamespace(id=4, total_amount=Decimal("30.00"))
    existing_payment = Payment(
        id=1,
        order_id=4,
        amount=Decimal("25.00"),
        payment_method="card",
        status="completed",
    )
    _configure_session_queries(
        mock_session=db_session,
        order_record=existing_order,
        payment_records=[existing_payment],
    )

    with pytest.raises(PaymentValidationError):
        process_order_payment(
            db_session=db_session,
            order_id=4,
            amount=Decimal("5.01"),
            payment_method="card",
        )

def test_process_order_payment_controller_rejects_settled_order(db_session):
    existing_order = SimpleNamespace(id=4, total_amount=Decimal("30.00"))
    full_payment = Payment(
        id=1,
        order_id=4,
        amount=Decimal("30.00"),
        payment_method="card",
        status="completed",
    )
    _configure_session_queries(
        mock_session=db_session,
        order_record=existing_order,
        payment_records=[full_payment],
    )

    with pytest.raises(PaymentConflictError):
        process_order_payment(
            db_session=db_session,
            order_id=4,
            amount=Decimal("5.00"),
            payment_method="cash",
        )

def test_get_order_payment_status_controller_partial_payment(db_session):
    existing_order = SimpleNamespace(id=6, total_amount=Decimal("50.00"))
    partial_payment = Payment(
        id=1,
        order_id=6,
        amount=Decimal("18.25"),
        payment_method="card",
        status="completed",
    )
    _configure_session_queries(
        mock_session=db_session,
        order_record=existing_order,
        payment_records=[partial_payment],
    )

    result = get_order_payment_status(db_session=db_session, order_id=6)

    assert result["order_total"] == Decimal("50.00")
    assert result["amount_paid"] == Decimal("18.25")
    assert result["balance_due"] == Decimal("31.75")
    assert result["is_paid"] is False

def test_get_order_payment_status_controller_settled(db_session):
    existing_order = SimpleNamespace(id=7, total_amount=Decimal("45.00"))
    payment_one = Payment(
        id=1,
        order_id=7,
        amount=Decimal("20.00"),
        payment_method="cash",
        status="completed",
    )
    payment_two = Payment(
        id=2,
        order_id=7,
        amount=Decimal("25.00"),
        payment_method="card",
        status="completed",
    )
    _configure_session_queries(
        mock_session=db_session,
        order_record=existing_order,
        payment_records=[payment_one, payment_two],
    )

    result = get_order_payment_status(db_session=db_session, order_id=7)

    assert result["order_total"] == Decimal("45.00")
    assert result["amount_paid"] == Decimal("45.00")
    assert result["balance_due"] == Decimal("0.00")
    assert result["is_paid"] is True

def test_get_store_owner_revenue_controller_totals(db_session):
    completed_payment = Payment(
        id=1,
        order_id=7,
        amount=Decimal("45.00"),
        payment_method="card",
        status="completed",
    )
    pending_payment = Payment(
        id=2,
        order_id=8,
        amount=Decimal("30.00"),
        payment_method="cash",
        status="pending",
    )
    _configure_session_queries(
        mock_session=db_session,
        order_record=None,
        payment_records=[completed_payment, pending_payment],
    )

    summary = get_store_owner_revenue(db_session=db_session)

    assert summary["total_collected_revenue"] == Decimal("45.00")
    assert summary["completed_payment_count"] == 1
    assert summary["revenue_by_method"] == {"card": Decimal("45.00")}