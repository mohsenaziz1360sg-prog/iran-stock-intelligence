from datetime import date, datetime, timezone
from decimal import Decimal

from iran_stock_intelligence.data.database import (
    DailyPriceRecord,
    create_database_engine,
    create_session_factory,
    initialize_database,
)
from iran_stock_intelligence.data.models import (
    DataProvenance,
    DailyPrice,
    MarketDataBatch,
    MarketInstrument,
)
from iran_stock_intelligence.data.repository import save_market_data_batch


def make_batch(close: str = "1050") -> MarketDataBatch:
    return MarketDataBatch(
        instrument=MarketInstrument(
            symbol="فولاد",
            name="فولاد مبارکه",
            market="بورس",
            currency="IRR",
        ),
        prices=(
            DailyPrice(
                symbol="فولاد",
                session_date=date(2026, 12, 1),
                open=Decimal("1000"),
                high=Decimal("1100"),
                low=Decimal("950"),
                close=Decimal(close),
                volume=10000,
                price_unit="IRR",
            ),
        ),
        provenance=DataProvenance(
            source_name="test-provider",
            source_reference="fixture://daily",
            retrieved_at=datetime(2026, 12, 2, tzinfo=timezone.utc),
        ),
        price_unit="IRR",
    )


def test_save_batch_and_update_existing_daily_row() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    initialize_database(engine)
    sessions = create_session_factory(engine)

    with sessions.begin() as session:
        first_run = save_market_data_batch(session, make_batch())

    with sessions.begin() as session:
        second_run = save_market_data_batch(session, make_batch("1075"))

    with sessions() as session:
        rows = session.query(DailyPriceRecord).all()
        assert len(rows) == 1
        assert rows[0].close == Decimal("1075.0000")
        assert rows[0].ingestion_run_id == second_run
        assert second_run > first_run

    engine.dispose()
