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

`seed/sample_listings.json` holds the MLS feed samples and `scripts/seed_db.py` loads them into the database. Rows are matched on `(source, id)`: existing records are updated in place, the rest are inserted. Records that share the same `(latitude, longitude)` are treated as duplicates of one property, and only the lowest-priced one is seeded.

```bash
uv run python -m scripts.seed_db
```

## API (mounted under `/api`)

```bash
uv run uvicorn app.main:app --reload
```

- `GET /api/listings` — fetch listings with optional filters:
  - `minPrice`, `maxPrice` (USD), `minBedrooms`, `city` (exact match), `q` (free-text keyword matched against `description`, case-insensitive).
  - Pagination: `count` (default 5, ≥ 1) and `page` (zero-based, default 0); results are ordered by most recent `listedDate` first (ties broken by insertion) for stable pages.
  - `targetBudget` (USD, > 0) — a soft ranking signal, not a filter: no results are excluded, but rows are reordered by relevance, scoring budget fit (80%) — closeness of `price` to `targetBudget` — plus recency (20%) — how recent `listedDate` is relative to the newest and oldest listings. Ordered most recent first again when `targetBudget` is omitted.
  - `state` (exact match) and `zip` (exact match).
  - With `targetBudget`, each item also carries a `relevance` score in `[0, 1]` — the same signal used for ranking, rendered as "N% match" in the frontend. Absent from the response otherwise.
  - Response is a page envelope: `{"items": [...], "total": N, "page": P}` where `total` is the number of listings matching the filters (independent of pagination) and `page` echoes the requested page index.

Example: `GET /api/listings?city=Springfield&minPrice=450000&minBedrooms=2&q=fenced&page=1`

## Frontend

`frontend/` is a minimal [React](https://react.dev/) + [react-redux](https://react-redux.js.org/) app built with [Vite](https://vite.dev/): Target Budget, min/max price, and City/State/ZIP filters, plus a paginated results list. Results are kept in a redux store and fetched with `createAsyncThunk` against `/api/listings` (the Vite dev server proxies `/api` to the API). Nothing renders in the results section until the first search.

```bash
cd frontend
npm install
npm run dev      # http://localhost:5173, requires the API running on :8000
npm run build    # outputs frontend/dist
```

`frontend/dist` is build output and gitignored. After `npm run build`, the API serves the built app at `/` — `app/main.py` mounts `frontend/dist` as static files when it exists, so one `uv run uvicorn app.main:app` serves both the app and the API.

## About the targetBudget filter
See `relevance_expr() ` in app/routes/listings.py; This sort of search tool should, in my opinion, display results on a best effort basis. So targetBudget is used to rank/sort listings, rather than provide a hard cutoff like min/max price. I also want to combine this with the default ordering (descending listed_date) so I went with a 80-20 rather arbitrarily. If recency has too much weight then your target budget starts to look like a pointless filter.
