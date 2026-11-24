from collections.abc import Generator

from sqlalchemy.orm import Session

from app.db import make_engine, make_session

DEFAULT_DATABASE_URL = "sqlite:///./listings.db"


def get_db() -> Generator[Session]:
    engine = make_engine(DEFAULT_DATABASE_URL)
    session = make_session(engine)
    try:
        yield session
    finally:
        session.close()
        engine.dispose()
