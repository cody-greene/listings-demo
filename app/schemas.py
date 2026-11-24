import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import ListingStatus


class ListingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    source: str
    address: str
    city: str
    state: str
    zip: str
    price: float
    bedrooms: int
    bathrooms: float
    sqft: int
    latitude: float
    longitude: float
    listed_date: datetime.date = Field(serialization_alias="listedDate")
    status: ListingStatus
    description: str
    relevance: float | None = None


class ListingPage(BaseModel):
    items: list[ListingOut]
    total: int
    page: int
