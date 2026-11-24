from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.deps import get_db
from app.models import Listing
from app.schemas import ListingOut

router = APIRouter(prefix="/listings", tags=["listings"])


@router.get("", response_model=list[ListingOut])
def list_listings(
    min_price: float | None = Query(default=None, alias="minPrice", ge=0),
    max_price: float | None = Query(default=None, alias="maxPrice", ge=0),
    min_bedrooms: int | None = Query(default=None, alias="minBedrooms", ge=0),
    city: str | None = Query(default=None),
    keyword: str | None = Query(default=None, alias="q", min_length=1),
    session: Session = Depends(get_db),
):
    stmt = select(Listing)
    if min_price is not None:
        stmt = stmt.where(Listing.price >= min_price)
    if max_price is not None:
        stmt = stmt.where(Listing.price <= max_price)
    if min_bedrooms is not None:
        stmt = stmt.where(Listing.bedrooms >= min_bedrooms)
    if city is not None:
        stmt = stmt.where(Listing.city == city)
    if keyword is not None:
        stmt = stmt.where(Listing.description.ilike(f"%{keyword}%"))
    return session.execute(stmt).scalars().all()
