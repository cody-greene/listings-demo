import datetime

import pytest
from sqlalchemy.exc import IntegrityError

from app.db import make_engine, make_session
from app.models import Listing, ListingStatus

SAMPLE = {
    "id": "A1",
    "source": "MLS_A",
    "address": "123 Main St, Apt 4B",
    "city": "Springfield",
    "state": "VA",
    "zip": "22150",
    "price": 450000,
    "bedrooms": 2,
    "bathrooms": 1.5,
    "sqft": 980,
    "latitude": 38.7893,
    "longitude": -77.1873,
    "listedDate": "2026-08-29",
    "status": "active",
    "description": "Bright top-floor condo near shops and transit. Pet friendly.",
}


def test_listing_roundtrip_with_sample_record():
    engine = make_engine("sqlite:///:memory:")
    Listing.__table__.create(engine)
    with make_session(engine) as session:
        session.add(
            Listing(
                id=SAMPLE["id"],
                source=SAMPLE["source"],
                address=SAMPLE["address"],
                city=SAMPLE["city"],
                state=SAMPLE["state"],
                zip=SAMPLE["zip"],
                price=SAMPLE["price"],
                bedrooms=SAMPLE["bedrooms"],
                bathrooms=SAMPLE["bathrooms"],
                sqft=SAMPLE["sqft"],
                latitude=SAMPLE["latitude"],
                longitude=SAMPLE["longitude"],
                listed_date=datetime.date.fromisoformat(SAMPLE["listedDate"]),
                status=ListingStatus(SAMPLE["status"]),
                description=SAMPLE["description"],
            )
        )
        session.commit()

        row = session.query(Listing).filter_by(id="A1", source="MLS_A").one()
        assert row.pk == 1
        assert row.city == "Springfield"
        assert row.price == 450000
        assert row.bathrooms == 1.5
        assert row.listed_date == datetime.date(2026, 8, 29)
        assert row.status is ListingStatus.ACTIVE


def test_unique_constraint_allows_same_id_from_different_sources():
    engine = make_engine("sqlite:///:memory:")
    Listing.__table__.create(engine)
    with make_session(engine) as session:
        session.add(Listing(**{**_as_kwargs(SAMPLE), "source": "MLS_A"}))
        session.add(Listing(**{**_as_kwargs(SAMPLE), "source": "MLS_B"}))
        session.commit()
        rows = session.query(Listing).order_by(Listing.pk).all()
        assert [row.pk for row in rows] == [1, 2]
        assert [(row.source, row.id) for row in rows] == [
            ("MLS_A", "A1"),
            ("MLS_B", "A1"),
        ]


def test_unique_constraint_rejects_duplicate_source_and_id():
    engine = make_engine("sqlite:///:memory:")
    Listing.__table__.create(engine)
    with make_session(engine) as session:
        session.add(Listing(**_as_kwargs(SAMPLE)))
        session.add(Listing(**_as_kwargs(SAMPLE)))
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
        else:
            pytest.fail("duplicate (source, id) should violate the unique constraint")


def _as_kwargs(record: dict) -> dict:
    return {
        "id": record["id"],
        "source": record["source"],
        "address": record["address"],
        "city": record["city"],
        "state": record["state"],
        "zip": record["zip"],
        "price": record["price"],
        "bedrooms": record["bedrooms"],
        "bathrooms": record["bathrooms"],
        "sqft": record["sqft"],
        "latitude": record["latitude"],
        "longitude": record["longitude"],
        "listed_date": datetime.date.fromisoformat(record["listedDate"]),
        "status": ListingStatus(record["status"]),
        "description": record["description"],
    }
