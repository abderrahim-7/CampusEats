import pytest
from conftest import make_token


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_gateway_health(client):
    assert client.get("/health").json() == {"status": "ok", "service": "gateway"}


def test_service_health_is_public_and_maps_to_health(client, calls):
    response = client.get("/api/users/health")
    assert response.status_code == 200
    assert str(calls[0].url) == "http://user:8001/health"


def test_signup_and_login_are_public(client, calls):
    assert client.post("/api/users/signup", json={}).status_code == 200
    assert client.post("/api/users/login", json={}).status_code == 200
    assert [c.url.path for c in calls] == ["/users/signup", "/users/login"]


def test_browsing_restaurants_is_public(client, calls):
    response = client.get("/api/restaurants/3/menu?lang=en")
    assert response.status_code == 200
    assert str(calls[0].url) == "http://catalog:8002/restaurants/3/menu?lang=en"


def test_orders_need_a_token(client, calls):
    response = client.get("/api/orders/")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
    assert calls == []


def test_invalid_or_expired_tokens_are_rejected(client):
    bad = make_token(secret="another-secret-that-is-32-bytes-long!!")
    assert client.get("/api/orders/", headers=auth(bad)).status_code == 401
    assert client.get("/api/orders/", headers=auth(make_token(expired=True))).status_code == 401


def test_valid_token_forwards_user_id(client, calls):
    response = client.post("/api/orders/", json={"items": []}, headers=auth(make_token(42)))
    assert response.status_code == 200
    assert calls[0].url.path == "/orders"
    assert calls[0].headers["x-user-id"] == "42"


def test_client_cannot_spoof_user_id(client, calls):
    headers = {**auth(make_token(42)), "X-User-Id": "1"}
    client.get("/api/orders/mine", headers=headers)
    assert calls[0].headers["x-user-id"] == "42"


def test_spoofed_user_id_is_removed_on_public_routes(client, calls):
    client.get("/api/restaurants/", headers={"X-User-Id": "1"})
    assert "x-user-id" not in calls[0].headers


def test_unknown_noun_is_404(client):
    response = client.get("/api/payments/1")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_unreachable_service_is_503(client):
    response = client.get("/api/orders/down", headers=auth(make_token()))
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


def test_creating_a_restaurant_needs_a_valid_token(client, calls):
    bad = make_token(secret="another-secret-that-is-32-bytes-long!!")
    for headers in ({}, auth(bad)):
        response = client.post("/api/restaurants/", json={"name": "Chez Amina"}, headers=headers)
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "UNAUTHORIZED"
    assert calls == []


def test_create_restaurant_is_forwarded_to_catalog(client, calls):
    client.post("/api/restaurants/", json={"name": "Chez Amina"}, headers=auth(make_token()))
    assert str(calls[0].url) == "http://catalog:8002/restaurants"


def assert_needs_token(client, calls, method: str, path: str):
    response = client.request(method, path, json={})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
    assert calls == []


def test_adding_a_menu_item_needs_a_token(client, calls):
    assert_needs_token(client, calls, "POST", "/api/restaurants/3/menu")


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_changing_a_restaurant_needs_a_token(client, calls, method):
    assert_needs_token(client, calls, method, "/api/restaurants/3")


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_changing_a_menu_item_needs_a_token(client, calls, method):
    assert_needs_token(client, calls, method, "/api/restaurants/3/menu/5")
