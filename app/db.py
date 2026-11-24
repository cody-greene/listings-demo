from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


def make_engine(url: str = "sqlite:///./listings.db"):
    return create_engine(url)


def make_session(engine) -> Session:
    return sessionmaker(bind=engine)()
