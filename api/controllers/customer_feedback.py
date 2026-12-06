from datetime import datetime
from typing import List, Optional
from sqlalchemy.orm import Session
from ..models.customer_feedback import CustomerFeedback

VALID_SENTIMENTS = {
    "liked": "liked",
    "like": "liked",
    "positive": "liked",
    "disliked": "disliked",
    "dislike": "disliked",
    "negative": "disliked",
    "neutral": "neutral",
}

VALID_TOPICS = {
    "food_quality",
    "pricing",
    "speed",
    "service",
    "menu_variety",
    "ordering_experience",
    "general",
}

class CustomerFeedbackValidationError(Exception):
    pass

def normalize_sentiment(raw_sentiment: str) -> str:
    sentiment_value = raw_sentiment.strip().lower().replace(" ", "_")
    if sentiment_value in VALID_SENTIMENTS:
        return VALID_SENTIMENTS[sentiment_value]
    else:
        valid_options = "liked, disliked, neutral"
        raise CustomerFeedbackValidationError(
            f"Invalid sentiment '{raw_sentiment}'. Allowed values: {valid_options}"
        )

def normalize_topic(raw_topic: str) -> str:
    topic_value = raw_topic.strip().lower().replace(" ", "_")
    if topic_value in VALID_TOPICS:
        return topic_value
    else:
        valid_topics = ", ".join(sorted(VALID_TOPICS))
        raise CustomerFeedbackValidationError(
            f"Invalid topic '{raw_topic}'. Allowed topics: {valid_topics}"
        )

def create_customer_feedback(
    db_session: Session,
    comment: str,
    sentiment: str = "neutral",
    topic: str = "general",
    rating: Optional[int] = None,
    order_id: Optional[int] = None,
    customer_id: Optional[int] = None,
) -> CustomerFeedback:
    desc = comment.strip()
    if desc == "":
        raise CustomerFeedbackValidationError("Feedback comment cannot be empty")
    else:
        pass

    normalized_sentiment = normalize_sentiment(sentiment)
    normalized_topic = normalize_topic(topic)
    now_time = datetime.now()

    feedback_record = CustomerFeedback(
        order_id = order_id,
        customer_id = customer_id,
        sentiment = normalized_sentiment,
        topic = normalized_topic,
        rating = rating,
        comment = desc,
        created_at = now_time,
    )
    db_session.add(feedback_record)
    db_session.commit()
    db_session.refresh(feedback_record)
    return feedback_record

def list_store_feedback(
    db_session: Session,
    sentiment: Optional[str] = None,
    topic: Optional[str] = None,
) -> dict:
    filter_sentiment: Optional[str] = None
    if sentiment is not None and sentiment.strip() != "":
        filter_sentiment = normalize_sentiment(sentiment)
    else:
        filter_sentiment = None

    filter_topic: Optional[str] = None
    if topic is not None and topic.strip() != "":
        filter_topic = normalize_topic(topic)
    else:
        filter_topic = None

    all_records: List[CustomerFeedback] = (
        db_session.query(CustomerFeedback)
        .order_by(CustomerFeedback.created_at.desc())
        .all()
    )

    liked_count = 0
    disliked_count = 0
    neutral_count = 0
    rating_values: List[int] = []
    topic_counts: dict = {}
    filtered_items: List[CustomerFeedback] = []

    for record in all_records:
        record_sentiment = str(record.sentiment)
        record_topic = str(record.topic)

        if record_sentiment == "liked":
            liked_count = liked_count + 1
        elif record_sentiment == "disliked":
            disliked_count = disliked_count + 1
        else:
            neutral_count = neutral_count + 1

        if record.rating is not None:
            rating_values.append(int(record.rating))
        else:
            pass

        if record_topic in topic_counts:
            topic_counts[record_topic] = topic_counts[record_topic] + 1
        else:
            topic_counts[record_topic] = 1

        matches_sentiment = True
        if filter_sentiment is not None:
            if record_sentiment != filter_sentiment:
                matches_sentiment = False
            else:
                matches_sentiment = True
        else:
            matches_sentiment = True

        matches_topic = True
        if filter_topic is not None:
            if record_topic != filter_topic:
                matches_topic = False
            else:
                matches_topic = True
        else:
            matches_topic = True

        if matches_sentiment and matches_topic:
            filtered_items.append(record)
        else:
            pass

    average_rating: Optional[float] = None
    if len(rating_values) > 0:
        rating_total = sum(rating_values)
        average_rating = round(rating_total / len(rating_values), 2)
    else:
        average_rating = None

    return {
        "total_count": len(all_records),
        "liked_count": liked_count,
        "disliked_count": disliked_count,
        "neutral_count": neutral_count,
        "average_rating": average_rating,
        "topic_breakdown": topic_counts,
        "feedback_items": filtered_items,
    }