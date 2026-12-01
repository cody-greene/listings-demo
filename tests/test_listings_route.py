import json
from collections.abc import Generator
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from app.db import Base, make_session
from app.deps import get_db
from app.main import app
from scripts.seed_db import DEFAULT_SEED_FILE, dedupe_records, seed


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


SEEDED: list[dict] = dedupe_records(
    json.loads(DEFAULT_SEED_FILE.read_text(encoding="utf-8"))
)

ALL = {"count": len(SEEDED) + 10}


def test_list_all_listings(client):
    res = client.get("/api/listings", params=ALL)
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == len(SEEDED)
    assert len(body["items"]) == len(SEEDED)
    assert {row["id"] for row in body["items"]} == {r["id"] for r in SEEDED}
    first = body["items"][0]
    assert set(first) == set(SEEDED[0])
    assert isinstance(first["listedDate"], str)


def test_filter_by_min_price(client):
    res = client.get("/api/listings", params={"minPrice": 500000, **ALL})
    assert res.status_code == 200
    body = res.json()
    for row in body["items"]:
        assert row["price"] >= 500000
    assert len(body["items"]) == sum(1 for r in SEEDED if r["price"] >= 500000)


def test_filter_by_max_price(client):
    res = client.get("/api/listings", params={"maxPrice": 450000, **ALL})
    assert res.status_code == 200
    body = res.json()
    assert len(body["items"]) == sum(1 for r in SEEDED if r["price"] <= 450000)


def test_filter_by_price_range(client):
    res = client.get("/api/listings", params={"minPrice": 400000, "maxPrice": 530000, **ALL})
    assert res.status_code == 200
    assert all(400000 <= row["price"] <= 530000 for row in res.json()["items"])

def test_filter_by_price_range_invalid(client):
    res = client.get("/api/listings", params={"minPrice": 60, "maxPrice": 50, **ALL})
    assert res.status_code == 422


def test_filter_by_min_bedrooms(client):
    res = client.get("/api/listings", params={"minBedrooms": 3, **ALL})
    assert res.status_code == 200
    assert all(row["bedrooms"] >= 3 for row in res.json()["items"])


def test_filter_by_min_bathrooms(client):
    res = client.get("/api/listings", params={"minBathrooms": 2.5, **ALL})
    assert res.status_code == 200
    body = res.json()
    for row in body["items"]:
        assert row["bathrooms"] >= 2.5
    assert len(body["items"]) == sum(1 for r in SEEDED if r["bathrooms"] >= 2.5)


def test_filter_by_city(client):
    res = client.get("/api/listings", params={"city": "Springfield", **ALL})
    assert res.status_code == 200
    body = res.json()
    assert body["items"] and all(row["city"] == "Springfield" for row in body["items"])


def test_filter_by_state(client):
    res = client.get("/api/listings", params={"state": "VA", **ALL})
    assert res.status_code == 200
    body = res.json()
    assert body["items"] and all(row["state"] == "VA" for row in body["items"])


def test_filter_by_zip(client):
    res = client.get("/api/listings", params={"zip": "22150", **ALL})
    assert res.status_code == 200
    body = res.json()
    assert body["items"] and all(row["zip"] == "22150" for row in body["items"])


def test_filter_by_keyword_matches_description(client):
    res = client.get("/api/listings", params={"q": "fenced", **ALL})
    assert res.status_code == 200
    body = res.json()
    assert body["items"]
    assert all("fenced" in row["description"].lower() for row in body["items"])


def test_keyword_filter_is_case_insensitive(client):
    upper = client.get("/api/listings", params={"q": "FENCED", **ALL}).json()
    lower = client.get("/api/listings", params={"q": "fenced", **ALL}).json()
    assert upper == lower


def test_combined_filters(client):
    expected = [
        r
        for r in SEEDED
        if r["city"] == "Springfield" and r["price"] >= 450000 and r["bedrooms"] >= 2
    ]
    res = client.get(
        "/api/listings",
        params={"city": "Springfield", "minPrice": 450000, "minBedrooms": 2, **ALL},
    )
    assert res.status_code == 200
    assert {(row["id"], row["source"]) for row in res.json()["items"]} == {
        (r["id"], r["source"]) for r in expected
    }


def test_filters_can_combine_to_empty_result(client):
    res = client.get("/api/listings", params={"maxPrice": 1})
    assert res.status_code == 200
    body = res.json()
    assert body["items"] == []
    assert body["total"] == 0


def test_pagination_default_count_is_five(client):
    res = client.get("/api/listings")
    assert res.status_code == 200
    body = res.json()
    assert len(body["items"]) == 5
    assert body["total"] == len(SEEDED)
    assert body["page"] == 0


def test_pagination_pages_disjoint_and_cover_all(client):
    pages = [
        client.get("/api/listings", params={"page": num}).json()
        for num in (0, 1, 2, 3)
    ]
    assert [page["page"] for page in pages] == [0, 1, 2, 3]
    assert [len(page["items"]) for page in pages] == [5, 3, 0, 0]
    ids = {row["source"] + row["id"] for page in pages for row in page["items"]}
    assert ids == {r["source"] + r["id"] for r in SEEDED}


def test_pagination_page_selects_page_count_items(client):
    res = client.get("/api/listings", params={"count": 3, "page": 1})
    assert res.status_code == 200
    body = res.json()
    assert body["page"] == 1
    assert len(body["items"]) == 3


def test_total_is_independent_of_pagination(client):
    resp_by_1 = client.get("/api/listings", params={"count": 1}).json()
    resp_all = client.get("/api/listings", params=ALL).json()
    assert resp_by_1["total"] == resp_all["total"] == len(SEEDED)


def test_pagination_page_beyond_total_returns_empty(client):
    res = client.get("/api/listings", params={"page": 10})
    assert res.status_code == 200
    body = res.json()
    assert body["items"] == []
    assert body["total"] == len(SEEDED)
    assert body["page"] == 10


def test_pagination_pages_are_stable(client):
    page1 = client.get("/api/listings").json()
    again = client.get("/api/listings").json()
    assert page1 == again


def test_pagination_combines_with_filters(client):
    expected_count = sum(1 for r in SEEDED if r["city"] == "Springfield")
    res = client.get("/api/listings", params={"city": "Springfield", "count": 1, "page": 1})
    assert res.status_code == 200
    body = res.json()
    assert len(body["items"]) == min(1, expected_count - 1)
    assert body["total"] == expected_count
    assert body["page"] == 1


def test_pagination_count_and_page_validation(client):
    assert client.get("/api/listings", params={"count": 0}).status_code == 422
    assert client.get("/api/listings", params={"count": -1}).status_code == 422
    assert client.get("/api/listings", params={"page": -1}).status_code == 422


BUDGET_WEIGHT = 0.8
RECENCY_WEIGHT = 0.2


def expected_relevance_order(budget: int) -> list[dict]:
    julians = [
        (date.fromisoformat(r["listedDate"]) - date(1858, 11, 17)).days + 0.5
        for r in SEEDED
    ]
    newest = max(julians)
    oldest = min(julians)
    span = newest - oldest

    def score(row, julian):
        budget_fit = max(0.0, 1.0 - abs(row["price"] - budget) / budget)
        recency = 1.0 if span == 0 else (julian - oldest) / span
        return BUDGET_WEIGHT * budget_fit + RECENCY_WEIGHT * recency

    return [
        row
        for row, _ in sorted(
            zip(SEEDED, julians, strict=True),
            key=lambda pair: (-score(*pair), SEEDED.index(pair[0])),
        )
    ]


def test_target_budget_ranks_by_relevance(client):
    res = client.get("/api/listings", params={"targetBudget": 450000, **ALL})
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == len(SEEDED)
    expected = [(row["source"], row["id"]) for row in expected_relevance_order(450000)]
    assert [(row["source"], row["id"]) for row in body["items"]] == expected


def test_target_budget_is_a_soft_signal_not_a_filter(client):
    res = client.get("/api/listings", params={"targetBudget": 100000, **ALL})
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == len(SEEDED)
    assert len(body["items"]) == len(SEEDED)


def test_budget_fit_dominates_recency_at_80_20(client):
    budget = 450000
    at_budget = min(SEEDED, key=lambda r: (abs(r["price"] - budget), SEEDED.index(r)))
    cheapest = min(SEEDED, key=lambda r: (r["price"], SEEDED.index(r)))
    res = client.get("/api/listings", params={"targetBudget": budget, **ALL})
    ranked = res.json()["items"]

    def rank(row: dict) -> int:
        return next(i for i, item in enumerate(ranked) if item["id"] == row["id"])

    assert rank(at_budget) < rank(cheapest)


def test_target_budget_pagination_pages_are_stable(client):
    pages = [
        client.get(
            "/api/listings", params={"targetBudget": 500000, "count": 4, "page": num}
        ).json()
        for num in (0, 1, 2)
    ]
    assert [len(page["items"]) for page in pages] == [4, 4, 0]
    ids = [row["source"] + row["id"] for page in pages for row in page["items"]]
    assert len(ids) == len(set(ids)) == len(SEEDED)
    expected = [r["source"] + r["id"] for r in expected_relevance_order(500000)]
    assert ids == expected


def test_target_budget_combines_with_other_filters(client):
    springfield = [r for r in SEEDED if r["city"] == "Springfield"]
    res = client.get(
        "/api/listings", params={"targetBudget": 500000, "city": "Springfield", **ALL}
    )
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == len(springfield)
    assert all(row["city"] == "Springfield" for row in body["items"])


def test_default_order_is_most_recent_first(client):
    res = client.get("/api/listings", params=ALL)
    body = res.json()
    assert [row["listedDate"] for row in body["items"]] == sorted(
        (r["listedDate"] for r in SEEDED), reverse=True
    )


def test_target_budget_validation(client):
    assert client.get("/api/listings", params={"targetBudget": 0}).status_code == 422
    assert client.get("/api/listings", params={"targetBudget": -1}).status_code == 422


def test_target_budget_includes_relevance_score(client):
    res = client.get("/api/listings", params={"targetBudget": 450000, **ALL})
    assert res.status_code == 200
    items = res.json()["items"]
    scores = [row["relevance"] for row in items]
    assert all(score is not None for score in scores)
    assert all(0.0 <= score <= 1.0 for score in scores)
    assert scores == sorted(scores, reverse=True)


def test_relevance_score_matches_expected_formula(client):
    budget = 450000
    julians = [
        (date.fromisoformat(r["listedDate"]) - date(1858, 11, 17)).days + 0.5
        for r in SEEDED
    ]
    newest, oldest = max(julians), min(julians)
    span = newest - oldest
    res = client.get("/api/listings", params={"targetBudget": budget, **ALL}).json()
    for row in res["items"]:
        source = next(r for r in SEEDED if (r["source"], r["id"]) == (row["source"], row["id"]))
        julian = (date.fromisoformat(source["listedDate"]) - date(1858, 11, 17)).days + 0.5
        budget_fit = max(0.0, 1.0 - abs(source["price"] - budget) / budget)
        recency = 1.0 if span == 0 else (julian - oldest) / span
        assert row["relevance"] == pytest.approx(
            BUDGET_WEIGHT * budget_fit + RECENCY_WEIGHT * recency
        )


def test_no_relevance_score_without_target_budget(client):
    res = client.get("/api/listings", params=ALL)
    assert res.status_code == 200
    assert all("relevance" not in row for row in res.json()["items"])
