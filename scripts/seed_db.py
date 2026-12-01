"""Seed the database from seed/sample_listings.json.

Run with: uv run python -m scripts.seed_db [--database URL] [--file PATH]

Existing records are matched on (source, id): rows already present are
updated in place, the rest are inserted.

Records sharing the same (latitude, longitude) are treated as duplicates
of one property; only the lowest-priced record for each coordinate is
seeded.
"""

import argparse
import datetime
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import make_engine, make_session
from app.models import Listing, ListingStatus

DEFAULT_SEED_FILE = Path(__file__).resolve().parents[1] / "seed" / "sample_listings.json"


def _to_kwargs(record: dict) -> dict:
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


def dedupe_records(records: list[dict]) -> list[dict]:
    """Keep one record per (latitude, longitude): the lowest-priced one."""
    keep: dict[tuple[float, float], dict] = {}
    for record in records:
        key = (record["latitude"], record["longitude"])
        current = keep.get(key)
        if current is None or record["price"] < current["price"]:
            keep[key] = record
    return list(keep.values())


def seed(session: Session, path: Path = DEFAULT_SEED_FILE) -> int:
    records = dedupe_records(json.loads(Path(path).read_text(encoding="utf-8")))
    for record in records:
        kwargs = _to_kwargs(record)
        existing = session.execute(
            select(Listing).where(
                Listing.source == kwargs["source"], Listing.id == kwargs["id"]
            )
        ).scalar_one_or_none()
        if existing is None:
            session.add(Listing(**kwargs))
        else:
            for key, value in kwargs.items():
                setattr(existing, key, value)
    session.commit()
    return len(records)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database",
        default="sqlite:///./listings.db",
        help="SQLAlchemy database URL (default: sqlite:///./listings.db)",
    )
    parser.add_argument(
        "--file",
        type=Path,
        default=DEFAULT_SEED_FILE,
        help=f"Seed JSON file (default: {DEFAULT_SEED_FILE})",
    )
    args = parser.parse_args()
    engine = make_engine(args.database)
    try:
        with make_session(engine) as session:
            count = seed(session, args.file)
        print(f"Seeded {count} listings into {args.database}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
