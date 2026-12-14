# Database design

The first persistence layer uses SQLAlchemy 2.x and supports SQLite for local development. A production deployment can use PostgreSQL by changing the database URL; migrations should be introduced before evolving production schemas.

## Tables

- `instruments`: canonical instrument identity and listing metadata.
- `daily_prices`: OHLCV observations, keyed by instrument, trading date, and explicit currency unit.
- `ingestion_runs`: source, retrieval timestamp, provider reference, provider version, and imported row count.

## Write semantics

A validated `MarketDataBatch` is persisted in the caller's transaction. Re-importing the same instrument/date/unit updates the current canonical observation while retaining a separate ingestion audit record. This provides basic lineage but is not a full immutable raw-data archive; raw provider payload retention remains a separate ingestion feature.

## Local database

The default SQLite URL is `sqlite:///data/database/iran_stock_intelligence.db`. Ensure the parent directory exists before first connection. Do not commit the generated database file or raw market data to Git.
