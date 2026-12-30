import pytest

from app.models import MenuItem


@pytest.fixture()
def restaurant_id(client) -> int:
    return client.post("/restaurants", json={"name": "Chez Amina"}).json()["id"]


def add_item(client, restaurant_id: int, **fields):
    payload = {"name": "Tajine", "price_centimes": 3500, **fields}
    return client.post(f"/restaurants/{restaurant_id}/menu", json=payload)


def operation(client, path: str, method: str) -> dict:
    return client.get("/openapi.json").json()["paths"][path][method]


def test_add_menu_item(client, restaurant_id):
    response = add_item(client, restaurant_id)
    assert response.status_code == 201
    body = response.json()
    assert body == {"id": body["id"], "name": "Tajine", "price_centimes": 3500, "available": True}


def test_add_menu_item_to_unknown_restaurant(client):
    response = add_item(client, 999)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESTAURANT_NOT_FOUND"


@pytest.mark.parametrize("price", [-1, 12.5, 12.0, "1200", True, None, 3_000_000_000])
def test_invalid_price_is_rejected(client, restaurant_id, price):
    response = add_item(client, restaurant_id, price_centimes=price)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize("payload", [{"price_centimes": 100}, {"name": "  ", "price_centimes": 1}])
def test_invalid_item_name_is_rejected(client, restaurant_id, payload):
    response = client.post(f"/restaurants/{restaurant_id}/menu", json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_price_zero_is_allowed(client, restaurant_id):
    assert add_item(client, restaurant_id, price_centimes=0).status_code == 201


def test_add_menu_item_is_documented(client):
    assert operation(client, "/restaurants/{restaurant_id}/menu", "post")["description"]


def test_menu_item_table_and_columns():
    assert MenuItem.__tablename__ == "menu_items"
    assert set(MenuItem.__table__.columns.keys()) == {
        "id",
        "restaurant_id",
        "name",
        "price_centimes",
        "available",
    }


def test_view_menu_includes_unavailable_items(client, restaurant_id):
    first = add_item(client, restaurant_id).json()
    second = add_item(client, restaurant_id, name="Harira", available=False).json()

    response = client.get(f"/restaurants/{restaurant_id}/menu")

    assert response.status_code == 200
    assert response.json() == [first, second]
    assert response.json()[1]["available"] is False


def test_view_menu_only_shows_this_restaurant(client, restaurant_id):
    other = client.post("/restaurants", json={"name": "Snack Atlas"}).json()["id"]
    add_item(client, other)
    assert client.get(f"/restaurants/{restaurant_id}/menu").json() == []


def test_view_menu_of_unknown_restaurant(client):
    response = client.get("/restaurants/999/menu")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESTAURANT_NOT_FOUND"


def test_view_menu_is_documented(client):
    assert operation(client, "/restaurants/{restaurant_id}/menu", "get")["description"]


ITEM_PATH = "/restaurants/{restaurant_id}/menu/{item_id}"


def test_view_menu_item(client, restaurant_id):
    item = add_item(client, restaurant_id).json()
    response = client.get(f"/restaurants/{restaurant_id}/menu/{item['id']}")
    assert response.status_code == 200
    assert response.json() == item


def test_view_unknown_menu_item(client, restaurant_id):
    response = client.get(f"/restaurants/{restaurant_id}/menu/999")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "MENU_ITEM_NOT_FOUND"


def test_view_item_of_another_restaurant(client, restaurant_id):
    other = client.post("/restaurants", json={"name": "Snack Atlas"}).json()["id"]
    item = add_item(client, other).json()
    response = client.get(f"/restaurants/{restaurant_id}/menu/{item['id']}")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "MENU_ITEM_NOT_FOUND"


def test_view_item_of_unknown_restaurant(client):
    response = client.get("/restaurants/999/menu/1")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESTAURANT_NOT_FOUND"


def test_view_menu_item_is_documented(client):
    assert operation(client, ITEM_PATH, "get")["description"]


def test_update_menu_item(client, restaurant_id):
    item = add_item(client, restaurant_id).json()
    url = f"/restaurants/{restaurant_id}/menu/{item['id']}"

    response = client.patch(url, json={"price_centimes": 4000, "available": False})

    assert response.status_code == 200
    assert response.json() == {**item, "price_centimes": 4000, "available": False}
    assert client.get(url).json() == response.json()


@pytest.mark.parametrize(
    "payload",
    [
        {"price_centimes": -1},
        {"price_centimes": 12.5},
        {"price_centimes": None},
        {"name": ""},
        {"name": None},
        {"available": None},
    ],
)
def test_invalid_update_is_rejected(client, restaurant_id, payload):
    item = add_item(client, restaurant_id).json()
    response = client.patch(f"/restaurants/{restaurant_id}/menu/{item['id']}", json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_delete_menu_item(client, restaurant_id):
    item = add_item(client, restaurant_id).json()
    url = f"/restaurants/{restaurant_id}/menu/{item['id']}"

    response = client.delete(url)

    assert response.status_code == 204
    assert response.content == b""
    assert client.get(url).status_code == 404


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_change_unknown_menu_item(client, restaurant_id, method):
    response = client.request(method, f"/restaurants/{restaurant_id}/menu/999", json={})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "MENU_ITEM_NOT_FOUND"


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_change_item_of_unknown_restaurant(client, method):
    response = client.request(method, "/restaurants/999/menu/1", json={})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESTAURANT_NOT_FOUND"


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_change_item_of_another_restaurant(client, restaurant_id, method):
    other = client.post("/restaurants", json={"name": "Snack Atlas"}).json()["id"]
    item = add_item(client, other).json()
    url = f"/restaurants/{restaurant_id}/menu/{item['id']}"
    response = client.request(method, url, json={})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "MENU_ITEM_NOT_FOUND"


@pytest.mark.parametrize("method", ["patch", "delete"])
def test_change_item_endpoints_are_documented(client, method):
    assert operation(client, ITEM_PATH, method)["description"]
