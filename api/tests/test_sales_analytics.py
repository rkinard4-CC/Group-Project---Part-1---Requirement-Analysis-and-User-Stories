from datetime import datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock

from api.controllers.sales_analytics import get_sales_analytics


def test_sales_analytics_totals_and_groups_payments_by_day():
    payments = [
        SimpleNamespace(
            transaction_status="completed",
            amount=Decimal("10.00"),
            payment_type="card",
            payment_date=datetime(2026, 12, 1, 12, 0),
        ),
        SimpleNamespace(
            transaction_status="completed",
            amount=Decimal("4.25"),
            payment_type="card",
            payment_date=datetime(2026, 12, 1, 15, 0),
        ),
        SimpleNamespace(
            transaction_status="completed",
            amount=Decimal("5.75"),
            payment_type="cash",
            payment_date=datetime(2026, 12, 2, 10, 0),
        ),
    ]

    db_session = MagicMock()
    query = MagicMock()
    db_session.query.return_value = query
    query.filter.return_value = query
    query.order_by.return_value = query
    query.all.return_value = payments

    result = get_sales_analytics(db_session)

    assert result["total_revenue"] == Decimal("20.00")
    assert result["completed_payment_count"] == 3
    assert result["revenue_by_payment_type"] == {
        "card": Decimal("14.25"),
        "cash": Decimal("5.75"),
    }
    assert len(result["daily_sales"]) == 2
    assert result["daily_sales"][0]["revenue"] == Decimal("14.25")
    assert result["daily_sales"][0]["completed_payment_count"] == 2