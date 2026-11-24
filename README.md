# listings-demo

Python project managed with [uv](https://docs.astral.sh/uv/): FastAPI + SQLAlchemy on SQLite, tested with pytest.

## Setup

```bash
uv sync
```

## Run tests

```bash
uv run pytest
```

## Data model

`app/models/listing.py` defines `Listing`, modeled after the MLS sample feeds:

- Surrogate primary key `pk` (sequential integer) with a unique constraint on `(source, id)` — `id` is only unique within a source feed.
- `listed_date` is stored as a `DATE` (JSON samples use ISO `YYYY-MM-DD` strings).
- `status` is an enum: `active` | `pending` | `sold`.
- `price` uses `NUMERIC(12, 2)` (USD list price).

## Migrations

Migrations are managed with [Alembic](https://alembic.sqlalchemy.org/), generated from the SQLAlchemy model metadata. `migrations/versions/0001_create_listings.py` creates the `listings` table. `DATABASE_URL` overrides the connection URL from `alembic.ini`.

```bash
uv run alembic upgrade head
```

## Seed data

`seed/sample_listings.json` holds the MLS feed samples and `scripts/seed_db.py` loads them into the database. Rows are matched on `(source, id)`: existing records are updated in place, the rest are inserted.

```bash
uv run python -m scripts.seed_db
```

## API

```bash
uv run uvicorn app.main:app --reload
```

- `GET /listings` — fetch listings with optional filters:
  - `minPrice`, `maxPrice` (USD), `minBedrooms`, `city` (exact match), `q` (free-text keyword matched against `description`, case-insensitive).
  - Pagination: `count` (default 5, ≥ 1) and `page` (zero-based, default 0); results are ordered by most recent `listedDate` first (ties broken by insertion) for stable pages.
  - `targetBudget` (USD, > 0) — a soft ranking signal, not a filter: no results are excluded, but rows are reordered by relevance, scoring budget fit (80%) — closeness of `price` to `targetBudget` — plus recency (20%) — how recent `listedDate` is relative to the newest and oldest listings. Ordered most recent first again when `targetBudget` is omitted.
  - Response is a page envelope: `{"items": [...], "total": N, "page": P}` where `total` is the number of listings matching the filters (independent of pagination) and `page` echoes the requested page index.

Example: `GET /listings?city=Springfield&minPrice=450000&minBedrooms=2&q=fenced&page=1`
