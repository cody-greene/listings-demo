import json
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from app.db import Base, make_session
from app.deps import get_db
from app.main import app
from scripts.seed_db import DEFAULT_SEED_FILE, seed


@pytest.fixture()
def client() -> Generator[TestClient]:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with make_session(engine) as session:
        seed(session, DEFAULT_SEED_FILE)

    def override_get_db():
        session = make_session(engine)
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


SEEDED: list[dict] = json.loads(DEFAULT_SEED_FILE.read_text(encoding="utf-8"))


def test_list_all_listings(client):
    res = client.get("/listings")
    assert res.status_code == 200
    body = res.json()
    assert len(body) == len(SEEDED)
    assert {row["id"] for row in body} == {r["id"] for r in SEEDED}
    first = body[0]
    assert set(first) == set(SEEDED[0])
    assert isinstance(first["listedDate"], str)


def test_filter_by_min_price(client):
    res = client.get("/listings", params={"minPrice": 500000})
    assert res.status_code == 200
    for row in res.json():
        assert row["price"] >= 500000
    assert len(res.json()) == sum(1 for r in SEEDED if r["price"] >= 500000)


def test_filter_by_max_price(client):
    res = client.get("/listings", params={"maxPrice": 450000})
    assert res.status_code == 200
    assert len(res.json()) == sum(1 for r in SEEDED if r["price"] <= 450000)


def test_filter_by_price_range(client):
    res = client.get("/listings", params={"minPrice": 400000, "maxPrice": 530000})
    assert res.status_code == 200
    assert all(400000 <= row["price"] <= 530000 for row in res.json())


def test_filter_by_min_bedrooms(client):
    res = client.get("/listings", params={"minBedrooms": 3})
    assert res.status_code == 200
    assert all(row["bedrooms"] >= 3 for row in res.json())


def test_filter_by_city(client):
    res = client.get("/listings", params={"city": "Springfield"})
    assert res.status_code == 200
    body = res.json()
    assert body and all(row["city"] == "Springfield" for row in body)


def test_filter_by_keyword_matches_description(client):
    res = client.get("/listings", params={"q": "fenced"})
    assert res.status_code == 200
    body = res.json()
    assert body
    assert all("fenced" in row["description"].lower() for row in body)


def test_keyword_filter_is_case_insensitive(client):
    res = client.get("/listings", params={"q": "FENCED"})
    assert res.status_code == 200
    assert res.json() == client.get("/listings", params={"q": "fenced"}).json()


def test_combined_filters(client):
    expected = [
        r
        for r in SEEDED
        if r["city"] == "Springfield" and r["price"] >= 450000 and r["bedrooms"] >= 2
    ]
    res = client.get(
        "/listings",
        params={"city": "Springfield", "minPrice": 450000, "minBedrooms": 2},
    )
    assert res.status_code == 200
    assert {(row["id"], row["source"]) for row in res.json()} == {
        (r["id"], r["source"]) for r in expected
    }


def test_filters_can_combine_to_empty_result(client):
    res = client.get("/listings", params={"maxPrice": 1})
    assert res.status_code == 200
    assert res.json() == []
