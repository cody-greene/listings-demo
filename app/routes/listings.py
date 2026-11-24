from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import Select, case, func, select
from sqlalchemy.orm import Session

from app.deps import get_db
from app.models import Listing
from app.schemas import ListingOut, ListingPage

router = APIRouter(tags=["listings"])

BUDGET_WEIGHT = 0.80
RECENCY_WEIGHT = 0.20


def relevance_expr(target_budget: float):
    budget_fit = func.max(
        0.0, 1.0 - func.abs(Listing.price - target_budget) / target_budget
    )
    newest = select(func.max(func.julianday(Listing.listed_date))).scalar_subquery()
    oldest = select(func.min(func.julianday(Listing.listed_date))).scalar_subquery()
    span = newest - oldest
    recency = case(
        (span == 0, 1.0),
        else_=(func.julianday(Listing.listed_date) - oldest) / span,
    )
    return BUDGET_WEIGHT * budget_fit + RECENCY_WEIGHT * recency


@router.get("/listings", response_model=ListingPage, response_model_exclude_none=True)
def list_listings(
    min_price: float | None = Query(default=None, alias="minPrice", ge=0),
    max_price: float | None = Query(default=None, alias="maxPrice", ge=0),
    min_bedrooms: int | None = Query(default=None, alias="minBedrooms", ge=0),
    min_bathrooms: float | None = Query(default=None, alias="minBathrooms", ge=0),
    city: str | None = Query(default=None),
    state: str | None = Query(default=None),
    zip_code: str | None = Query(default=None, alias="zip"),
    keyword: str | None = Query(default=None, alias="q", min_length=1),
    target_budget: float | None = Query(default=None, alias="targetBudget", gt=0),
    count: int = Query(default=5, ge=1),
    page: int = Query(default=0, ge=0),
    session: Session = Depends(get_db),
):
    if min_price is not None and max_price is not None and max_price < min_price:
      raise HTTPException(status_code=422, detail="minPrice must be <= maxPrice")
    if target_budget:
        score = relevance_expr(target_budget)
        stmt: Select = select(Listing, score.label("relevance")).order_by(
            score.desc(), Listing.pk
        )
    else:
        stmt = select(Listing).order_by(Listing.listed_date.desc(), Listing.pk)
    if min_price is not None:
        stmt = stmt.where(Listing.price >= min_price)
    if max_price is not None:
        stmt = stmt.where(Listing.price <= max_price)
    if min_bedrooms is not None:
        stmt = stmt.where(Listing.bedrooms >= min_bedrooms)
    if min_bathrooms is not None:
        stmt = stmt.where(Listing.bathrooms >= min_bathrooms)
    if city is not None:
        stmt = stmt.where(Listing.city == city)
    if state is not None:
        stmt = stmt.where(Listing.state == state)
    if zip_code is not None:
        stmt = stmt.where(Listing.zip == zip_code)
    if keyword is not None:
        stmt = stmt.where(Listing.description.ilike(f"%{keyword}%"))

    total = session.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    rows = session.execute(stmt.limit(count).offset(page * count)).all()
    items = []
    for row in rows:
        out = ListingOut.model_validate(row[0])
        if len(row) > 1:
            out.relevance = row[1]
        items.append(out)
    return ListingPage(items=items, total=total, page=page)
