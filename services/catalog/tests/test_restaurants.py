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
