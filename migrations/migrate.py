"""Create the listings schema.

Run with: uv run python -m migrations.migrate [--database URL]

Idempotent: existing tables are left untouched.
"""

import argparse

from app.db import Base, make_engine

from app.models import Listing


def migrate(url: str = "sqlite:///./listings.db") -> None:
    engine = make_engine(url)
    try:
        Base.metadata.create_all(engine)
    finally:
        engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database",
        default="sqlite:///./listings.db",
        help="SQLAlchemy database URL (default: sqlite:///./listings.db)",
    )
    args = parser.parse_args()
    migrate(args.database)


if __name__ == "__main__":
    main()
