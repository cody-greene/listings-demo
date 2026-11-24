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
