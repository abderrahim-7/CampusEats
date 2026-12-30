"""HTTP routes for this service, all under /restaurants."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, StringConstraints
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import ApiError
from app.models import Restaurant

router = APIRouter(prefix="/restaurants", tags=["restaurants"])


class RestaurantIn(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class RestaurantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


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
    restaurant = db.get(Restaurant, restaurant_id)
    if restaurant is None:
        raise ApiError(404, "RESTAURANT_NOT_FOUND", f"Restaurant {restaurant_id} does not exist.")
    return restaurant
