import json

from app.db import Base, make_engine, make_session
from app.models import Listing
from scripts.seed_db import DEFAULT_SEED_FILE, seed

SEEDED: list[dict] = json.loads(DEFAULT_SEED_FILE.read_text(encoding="utf-8"))


def test_seed_inserts_all_sample_listings():
    engine = make_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with make_session(engine) as session:
        count = seed(session, DEFAULT_SEED_FILE)
        assert count == len(SEEDED)
        rows = session.query(Listing).all()
        assert len(rows) == count
        assert rows[0].price == 450000
        assert rows[0].status.value == "active"


def test_seed_is_idempotent():
    engine = make_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with make_session(engine) as session:
        seed(session, DEFAULT_SEED_FILE)
        seed(session, DEFAULT_SEED_FILE)
        assert session.query(Listing).count() == len(SEEDED)
        ids = {(row.source, row.id) for row in session.query(Listing).all()}
        assert len(ids) == session.query(Listing).count()
