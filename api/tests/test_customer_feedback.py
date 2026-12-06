from datetime import datetime
from types import SimpleNamespace
from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from ..controllers.customer_feedback import (
    CustomerFeedbackValidationError,
    create_customer_feedback,
    list_store_feedback,
)
from ..dependencies.database import get_db
from ..routers.customer_feedback import router as feedback_router

@pytest.fixture
def db_session(mocker):
    mock_session = mocker.Mock()
    return mock_session

@pytest.fixture
def client(db_session):
    app_instance = FastAPI()
    app_instance.include_router(feedback_router)

    def override_get_db():
        yield db_session

    app_instance.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app_instance)
    return test_client

def test_submit_customer_feedback_endpoint_success(client):
    created_payload = SimpleNamespace(
        id = 1,
        order_id = 24,
        customer_id = None,
        sentiment = "liked",
        topic = "food_quality",
        rating = 5,
        comment = "Crispy fries and hot burger",
        created_at = datetime(2026, 12, 5, 22, 10, 0),
    )

    with patch(
        "api.routers.customer_feedback.create_customer_feedback",
        return_value = created_payload,
    ):
        response = client.post(
            "/feedback/",
            json = {
                "order_id": 24,
                "sentiment": "liked",
                "topic": "food_quality",
                "rating": 5,
                "comment": "Crispy fries and hot burger",
            },
        )

    assert response.status_code == 201
    body = response.json()
    assert body["sentiment"] == "liked"
    assert body["topic"] == "food_quality"
    assert body["comment"] == "Crispy fries and hot burger"

def test_get_store_feedback_overview_endpoint_success(client):
    overview_payload = {
        "total_count": 3,
        "liked_count": 2,
        "disliked_count": 1,
        "neutral_count": 0,
        "average_rating": 4.0,
        "topic_breakdown": {"pricing": 1, "food_quality": 2},
        "feedback_items": [],
    }

    with patch(
        "api.routers.customer_feedback.list_store_feedback",
        return_value = overview_payload,
    ):
        response = client.get("/feedback/store?sentiment=disliked")

    assert response.status_code == 200
    body = response.json()
    assert body["total_count"] == 3
    assert body["disliked_count"] == 1

def test_create_customer_feedback_saves_opinion(db_session):
    with patch("api.controllers.customer_feedback.CustomerFeedback") as mock_feedback_cls:
        created_record = SimpleNamespace(
            id = 7,
            order_id = 30,
            customer_id = None,
            sentiment = "disliked",
            topic = "pricing",
            rating = 2,
            comment = "Combo price felt high",
            created_at = datetime(2026, 12, 5, 22, 12, 0),
        )
        mock_feedback_cls.return_value = created_record

        result = create_customer_feedback(
            db_session = db_session,
            comment = "Combo price felt high",
            sentiment = "negative",
            topic = "pricing",
            rating = 2,
            order_id = 30,
        )

    assert result.sentiment == "disliked"
    assert result.topic == "pricing"
    assert result.comment == "Combo price felt high"
    db_session.add.assert_called_once_with(created_record)
    db_session.commit.assert_called_once()

def test_list_store_feedback_summarizes_likes_dislikes_and_filters(db_session):
    first_item = SimpleNamespace(
        id = 1,
        order_id = 10,
        customer_id = None,
        sentiment = "liked",
        topic = "food_quality",
        rating = 5,
        comment = "Great burger seasoning",
        created_at = datetime(2026, 12, 5, 20, 0, 0),
    )
    second_item = SimpleNamespace(
        id = 2,
        order_id = 11,
        customer_id = None,
        sentiment = "disliked",
        topic = "speed",
        rating = 2,
        comment = "Waited too long during rush",
        created_at = datetime(2026, 12, 5, 21, 0, 0),
    )

    order_by_mock = db_session.query.return_value.order_by.return_value
    order_by_mock.all.return_value = [second_item, first_item]

    summary = list_store_feedback(
        db_session = db_session,
        sentiment = "disliked",
        topic = "speed",
    )

    assert summary["total_count"] == 2
    assert summary["liked_count"] == 1
    assert summary["disliked_count"] == 1
    assert summary["neutral_count"] == 0
    assert summary["average_rating"] == 3.5
    assert summary["topic_breakdown"] == {"food_quality": 1, "speed": 1}
    assert len(summary["feedback_items"]) == 1
    assert summary["feedback_items"][0].comment == "Waited too long during rush"

def test_create_customer_feedback_invalid_sentiment_raises_error(db_session):
    with pytest.raises(CustomerFeedbackValidationError):
        create_customer_feedback(
            db_session = db_session,
            comment = "Good food",
            sentiment = "super_awesome",
        )