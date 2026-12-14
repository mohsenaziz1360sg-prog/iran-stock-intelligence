"""Transactional persistence operations for canonical market-data batches."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from iran_stock_intelligence.data.database import (
    DailyPriceRecord,
    IngestionRunRecord,
    InstrumentRecord,
)
from iran_stock_intelligence.data.models import MarketDataBatch


def save_market_data_batch(session: Session, batch: MarketDataBatch) -> int:
    """Persist a validated batch atomically and return the ingestion-run ID.

    Existing daily rows are updated by their natural primary key. The caller owns
    the transaction boundary and should commit or roll back the session.
    """
    instrument = session.scalar(
        select(InstrumentRecord).where(
            InstrumentRecord.symbol == batch.instrument.symbol,
            InstrumentRecord.market == batch.instrument.market,
        )
    )
    if instrument is None:
        instrument = InstrumentRecord(
            symbol=batch.instrument.symbol,
            name=batch.instrument.name,
            market=batch.instrument.market,
            industry=batch.instrument.industry,
            isin=batch.instrument.isin,
            currency=batch.instrument.currency,
        )
        session.add(instrument)
        session.flush()
    else:
        instrument.name = batch.instrument.name
        instrument.industry = batch.instrument.industry
        instrument.isin = batch.instrument.isin
        instrument.currency = batch.instrument.currency

    run = IngestionRunRecord(
        source_name=batch.provenance.source_name,
        source_reference=batch.provenance.source_reference,
        provider_version=batch.provenance.provider_version,
        retrieved_at=batch.provenance.retrieved_at,
        record_count=len(batch.prices),
    )
    session.add(run)
    session.flush()

    for item in batch.prices:
        record = session.get(
            DailyPriceRecord,
            (instrument.id, item.session_date, item.price_unit),
        )
        values = {
            "open": item.open,
            "high": item.high,
            "low": item.low,
            "close": item.close,
            "volume": item.volume,
            "value": item.value,
            "adjusted_close": item.adjusted_close,
            "ingestion_run_id": run.id,
        }
        if record is None:
            session.add(
                DailyPriceRecord(
                    instrument_id=instrument.id,
                    session_date=item.session_date,
                    price_unit=item.price_unit,
                    **values,
                )
            )
        else:
            for field, value in values.items():
                setattr(record, field, value)

    return run.id
