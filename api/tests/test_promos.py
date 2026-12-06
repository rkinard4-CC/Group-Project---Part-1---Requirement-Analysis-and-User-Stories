from decimal import Decimal
from api.controllers.promotions import calculate_discount

def test_calc_discount():
    discount = calculate_discount(100,20)

    assert discount == decimal("20.00")

def test_rounding():
    discount = calculate_discount(19.99, 15)

    assert discount == Decimal("3.00")