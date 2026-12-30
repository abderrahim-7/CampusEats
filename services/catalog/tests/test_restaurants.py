import pytest

from app.models import Restaurant


def test_create_restaurant(client):
    response = client.post("/restaurants", json={"name": "Chez Amina"})
    assert response.status_code == 201
    body = response.json()
    assert isinstance(body["id"], int)
    assert body == {"id": body["id"], "name": "Chez Amina"}


@pytest.mark.parametrize("payload", [{}, {"name": ""}, {"name": "   "}, {"name": "a" * 101}])
def test_invalid_name_is_rejected(client, payload):
    response = client.post("/restaurants", json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_create_restaurant_is_documented(client):
    operation = client.get("/openapi.json").json()["paths"]["/restaurants"]["post"]
    assert operation["description"]


def test_restaurant_table_and_columns():
    assert Restaurant.__tablename__ == "restaurants"
    assert set(Restaurant.__table__.columns.keys()) == {"id", "name"}


def create(client, name: str) -> dict:
    return client.post("/restaurants", json={"name": name}).json()


def test_list_restaurants_when_empty(client):
    response = client.get("/restaurants")
    assert response.status_code == 200
    assert response.json() == []


def test_list_restaurants(client):
    first = create(client, "Chez Amina")
    second = create(client, "Snack Atlas")

    response = client.get("/restaurants")

    assert response.status_code == 200
    assert response.json() == [first, second]


def test_view_restaurant(client):
    restaurant = create(client, "Chez Amina")

    response = client.get(f"/restaurants/{restaurant['id']}")

    assert response.status_code == 200
    assert response.json() == {"id": restaurant["id"], "name": "Chez Amina"}


def test_view_unknown_restaurant(client):
    response = client.get("/restaurants/999")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESTAURANT_NOT_FOUND"


@pytest.mark.parametrize("path", ["/restaurants", "/restaurants/{restaurant_id}"])
def test_read_endpoints_are_documented(client, path):
    operation = client.get("/openapi.json").json()["paths"][path]["get"]
    assert operation["description"]
