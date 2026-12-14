"""Orchestrate provider retrieval, validation, and database persistence."""

from dataclasses import dataclass
from datetime import date, datetime, timezone

from sqlalchemy.orm import Session

from iran_stock_intelligence.data.models import DataProvenance, MarketDataBatch, MarketInstrument
from iran_stock_intelligence.data.quality import validate_price_history
from iran_stock_intelligence.data.repository import save_market_data_batch
from iran_stock_intelligence.providers.tsetmc import TsetmcProvider


@dataclass(frozen=True)
class IngestionResult:
    """Summary of a completed market-data ingestion operation."""

    symbol: str
    source: str
    record_count: int
    ingestion_run_id: int
    first_session: date | None
    last_session: date | None


async def ingest_tsetmc_symbol(
    session: Session,
    provider: TsetmcProvider,
    symbol: str,
    start_date: date,
    end_date: date,
) -> IngestionResult:
    """Fetch a ticker history and persist it in the caller-owned transaction."""
    if start_date > end_date:
        raise ValueError("start_date must be on or before end_date")

    instrument_data = await provider.search_instrument(symbol)
    prices = await provider.fetch_daily_prices(symbol, start_date, end_date)
    issues = validate_price_history(prices)
    if issues:
        raise ValueError("market data quality checks failed: " + "; ".join(issues))

    resolved_symbol = str(instrument_data.get("lVal18AFC") or symbol).strip()
    instrument_name = str(
        instrument_data.get("lVal30") or instrument_data.get("lVal18AFC") or symbol
    ).strip()
    isin = instrument_data.get("cIsin") or instrument_data.get("isin")
    batch = MarketDataBatch(
        instrument=MarketInstrument(
            symbol=resolved_symbol,
            name=instrument_name,
            isin=str(isin).strip() if isin else None,
            currency="IRR",
        ),
        prices=tuple(prices),
        provenance=DataProvenance(
            source_name=provider.name,
            source_reference=str(instrument_data.get("insCode"))
            if instrument_data.get("insCode") is not None
            else None,
            retrieved_at=datetime.now(timezone.utc),
        ),
        price_unit="IRR",
    )
    run_id = save_market_data_batch(session, batch)
    return IngestionResult(
        symbol=resolved_symbol,
        source=provider.name,
        record_count=len(prices),
        ingestion_run_id=run_id,
        first_session=prices[0].session_date if prices else None,
        last_session=prices[-1].session_date if prices else None,
    )
