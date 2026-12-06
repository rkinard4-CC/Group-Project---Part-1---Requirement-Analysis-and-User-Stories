def test_filter_by_category():
    response = client.get("/menu?category=Desserts")

    assert response.status_code == 200

    items = response.json()

    assert len(items) > 0

    for item in items:
        assert item["category"] == "Desserts"