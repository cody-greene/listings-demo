import json

from app.db import Base, make_engine, make_session
from app.models import Listing
from scripts.seed_db import DEFAULT_SEED_FILE, seed

SEEDED: list[dict] = json.loads(DEFAULT_SEED_FILE.read_text(encoding="utf-8"))

UNIQUE_COORDS: set[tuple[float, float]] = {
    (record["latitude"], record["longitude"]) for record in SEEDED
}


def test_seed_inserts_all_sample_listings():
    engine = make_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with make_session(engine) as session:
        count = seed(session, DEFAULT_SEED_FILE)
        assert count == len(UNIQUE_COORDS)
        rows = session.query(Listing).all()
        assert len(rows) == count
        assert rows[0].status.value == "active"


def test_seed_is_idempotent():
    engine = make_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with make_session(engine) as session:
        seed(session, DEFAULT_SEED_FILE)
        seed(session, DEFAULT_SEED_FILE)
        assert session.query(Listing).count() == len(UNIQUE_COORDS)
        ids = {(row.source, row.id) for row in session.query(Listing).all()}
        assert len(ids) == session.query(Listing).count()


def test_seed_dedupes_by_coordinates_keeping_lowest_price():
    engine = make_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with make_session(engine) as session:
        seed(session, DEFAULT_SEED_FILE)
        rows = session.query(Listing).all()
        coords = [(row.latitude, row.longitude) for row in rows]
        assert len(coords) == len(set(coords))
        cheapest = {}
        for record in SEEDED:
            key = (record["latitude"], record["longitude"])
            if key not in cheapest or record["price"] < cheapest[key]["price"]:
                cheapest[key] = record
        assert {(row.source, row.id) for row in rows} == {
            (record["source"], record["id"]) for record in cheapest.values()
        }
        for row in rows:
            record = cheapest[(row.latitude, row.longitude)]
            assert row.price == record["price"]
