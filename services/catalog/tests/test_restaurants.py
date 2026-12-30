import pytest
from sqlalchemy import select

from app.db import SessionLocal
from app.models import MenuItem, Restaurant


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


def test_rename_restaurant(client):
    restaurant = create(client, "Chez Amina")

    response = client.patch(f"/restaurants/{restaurant['id']}", json={"name": "Chez Salma"})

    assert response.status_code == 200
    assert response.json() == {"id": restaurant["id"], "name": "Chez Salma"}
    assert client.get(f"/restaurants/{restaurant['id']}").json()["name"] == "Chez Salma"


@pytest.mark.parametrize("payload", [{}, {"name": ""}, {"name": None}])
def test_rename_with_invalid_name(client, payload):
    restaurant = create(client, "Chez Amina")
    response = client.patch(f"/restaurants/{restaurant['id']}", json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_delete_restaurant_removes_its_menu_items(client):
    doomed = create(client, "Chez Amina")
    kept = create(client, "Snack Atlas")
    for restaurant in (doomed, kept):
        client.post(
            f"/restaurants/{restaurant['id']}/menu",
            json={"name": "Tajine", "price_centimes": 3500},
        )

    response = client.delete(f"/restaurants/{doomed['id']}")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/restaurants/{doomed['id']}").status_code == 404
    with SessionLocal() as db:
        assert db.scalars(select(MenuItem.restaurant_id)).all() == [kept["id"]]


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_change_unknown_restaurant(client, method):
    response = client.request(method, "/restaurants/999", json={"name": "Chez Salma"})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESTAURANT_NOT_FOUND"


@pytest.mark.parametrize("method", ["patch", "delete"])
def test_change_endpoints_are_documented(client, method):
    paths = client.get("/openapi.json").json()["paths"]
    assert paths["/restaurants/{restaurant_id}"][method]["description"]
