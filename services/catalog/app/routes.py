"""HTTP routes for this service, all under /restaurants."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StringConstraints
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import ApiError
from app.models import MenuItem, Restaurant

router = APIRouter(prefix="/restaurants", tags=["restaurants"])


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
# Strict: rejects 12.5, 12.0 and "12". The upper bound is the largest Postgres INTEGER.
PriceCentimes = Annotated[int, Field(strict=True, ge=0, le=2_147_483_647)]


class RestaurantIn(BaseModel):
    name: Name


class RestaurantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class MenuItemIn(BaseModel):
    name: Name
    price_centimes: PriceCentimes
    available: StrictBool = True


class MenuItemPatch(BaseModel):
    """Omitted fields stay unchanged. An explicit null is rejected."""

    name: Name = None
    price_centimes: PriceCentimes = None
    available: StrictBool = None


class MenuItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price_centimes: int
    available: bool


def find_restaurant(db: Session, restaurant_id: int) -> Restaurant:
    restaurant = db.get(Restaurant, restaurant_id)
    if restaurant is None:
        raise ApiError(404, "RESTAURANT_NOT_FOUND", f"Restaurant {restaurant_id} does not exist.")
    return restaurant


def find_menu_item(db: Session, restaurant_id: int, item_id: int) -> MenuItem:
    find_restaurant(db, restaurant_id)
    item = db.get(MenuItem, item_id)
    if item is None or item.restaurant_id != restaurant_id:
        raise ApiError(404, "MENU_ITEM_NOT_FOUND", f"Menu item {item_id} does not exist.")
    return item


# The path is "" and not "/": the gateway strips the trailing slash before forwarding.
@router.post(
    "",
    status_code=201,
    response_model=RestaurantOut,
    summary="Create a restaurant",
    description=(
        "Creates a restaurant. Returns 422 VALIDATION_ERROR if the name is missing, "
        "blank or longer than 100 characters. The gateway requires a valid token."
    ),
)
def create_restaurant(body: RestaurantIn, db: Session = Depends(get_db)) -> Restaurant:
    restaurant = Restaurant(name=body.name)
    db.add(restaurant)
    db.commit()
    return restaurant


@router.get(
    "",
    response_model=list[RestaurantOut],
    summary="List restaurants",
    description="Returns every restaurant, ordered by id. No token is needed.",
)
def list_restaurants(db: Session = Depends(get_db)):
    return db.scalars(select(Restaurant).order_by(Restaurant.id)).all()


@router.get(
    "/{restaurant_id}",
    response_model=RestaurantOut,
    summary="View a restaurant",
    description=(
        "Returns one restaurant. Returns 404 RESTAURANT_NOT_FOUND if the id is unknown. "
        "No token is needed."
    ),
)
def get_restaurant(restaurant_id: int, db: Session = Depends(get_db)) -> Restaurant:
    return find_restaurant(db, restaurant_id)


@router.post(
    "/{restaurant_id}/menu",
    status_code=201,
    response_model=MenuItemOut,
    summary="Add a menu item",
    description=(
        "Adds an item to a restaurant's menu. Returns 404 RESTAURANT_NOT_FOUND or "
        "422 VALIDATION_ERROR. The gateway requires a valid token."
    ),
)
def create_menu_item(
    restaurant_id: int, body: MenuItemIn, db: Session = Depends(get_db)
) -> MenuItem:
    find_restaurant(db, restaurant_id)
    item = MenuItem(restaurant_id=restaurant_id, **body.model_dump())
    db.add(item)
    db.commit()
    return item


@router.patch(
    "/{restaurant_id}",
    response_model=RestaurantOut,
    summary="Rename a restaurant",
    description=(
        "Changes the name. Returns 404 RESTAURANT_NOT_FOUND or 422 VALIDATION_ERROR. "
        "The gateway requires a valid token."
    ),
)
def update_restaurant(
    restaurant_id: int, body: RestaurantIn, db: Session = Depends(get_db)
) -> Restaurant:
    restaurant = find_restaurant(db, restaurant_id)
    restaurant.name = body.name
    db.commit()
    return restaurant


@router.delete(
    "/{restaurant_id}",
    status_code=204,
    summary="Delete a restaurant",
    description=(
        "Deletes a restaurant and its menu items. Returns 404 RESTAURANT_NOT_FOUND. "
        "The gateway requires a valid token."
    ),
)
def delete_restaurant(restaurant_id: int, db: Session = Depends(get_db)) -> None:
    restaurant = find_restaurant(db, restaurant_id)
    db.execute(delete(MenuItem).where(MenuItem.restaurant_id == restaurant_id))
    db.delete(restaurant)
    db.commit()


@router.get(
    "/{restaurant_id}/menu",
    response_model=list[MenuItemOut],
    summary="View a menu",
    description=(
        "Returns every item, including unavailable ones, ordered by id. "
        "Returns 404 RESTAURANT_NOT_FOUND. No token is needed."
    ),
)
def get_menu(restaurant_id: int, db: Session = Depends(get_db)):
    find_restaurant(db, restaurant_id)
    query = select(MenuItem).where(MenuItem.restaurant_id == restaurant_id).order_by(MenuItem.id)
    return db.scalars(query).all()


@router.get(
    "/{restaurant_id}/menu/{item_id}",
    response_model=MenuItemOut,
    summary="View a menu item",
    description=(
        "Returns one item. Returns 404 RESTAURANT_NOT_FOUND, or MENU_ITEM_NOT_FOUND if the "
        "item is unknown or belongs to another restaurant. No token is needed."
    ),
)
def get_menu_item(restaurant_id: int, item_id: int, db: Session = Depends(get_db)) -> MenuItem:
    return find_menu_item(db, restaurant_id, item_id)


@router.patch(
    "/{restaurant_id}/menu/{item_id}",
    response_model=MenuItemOut,
    summary="Update a menu item",
    description=(
        "Changes only the fields sent. Returns 404 RESTAURANT_NOT_FOUND or MENU_ITEM_NOT_FOUND, "
        "or 422 VALIDATION_ERROR. The gateway requires a valid token."
    ),
)
def update_menu_item(
    restaurant_id: int, item_id: int, body: MenuItemPatch, db: Session = Depends(get_db)
) -> MenuItem:
    item = find_menu_item(db, restaurant_id, item_id)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    db.commit()
    return item


@router.delete(
    "/{restaurant_id}/menu/{item_id}",
    status_code=204,
    summary="Delete a menu item",
    description=(
        "Deletes an item. Returns 404 RESTAURANT_NOT_FOUND or MENU_ITEM_NOT_FOUND. "
        "The gateway requires a valid token."
    ),
)
def delete_menu_item(restaurant_id: int, item_id: int, db: Session = Depends(get_db)) -> None:
    db.delete(find_menu_item(db, restaurant_id, item_id))
    db.commit()
