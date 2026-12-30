"""HTTP routes for this service, all under /restaurants."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, StringConstraints
from sqlalchemy.orm import Session

from app.db import get_db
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
