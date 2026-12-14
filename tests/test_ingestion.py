from datetime import date
from decimal import Decimal

import httpx
import pytest
from urllib.parse import unquote

from iran_stock_intelligence.data.database import (
    DailyPriceRecord,
    create_database_engine,
    create_session_factory,
    initialize_database,
)
from iran_stock_intelligence.data.ingestion import ingest_tsetmc_symbol
from iran_stock_intelligence.providers.tsetmc import TsetmcProvider


@pytest.mark.asyncio
async def test_ingestion_fetches_validates_and_persists_batch() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        path = unquote(request.url.path)
        if path.endswith("/Instrument/GetInstrumentSearch/فولاد"):
            return httpx.Response(200, json={"instrumentSearch": [{
                "insCode": "987654", "lVal18AFC": "فولاد",
                "lVal30": "فولاد مبارکه اصفهان", "cIsin": "IRO1FOLD0001"
            }]})
        if path.endswith("/ClosingPrice/GetClosingPriceDailyList/987654/0"):
            return httpx.Response(200, json={"closingPriceDaily": [
                {"dEven": 20261201, "pFirst": 1000, "pMax": 1100, "pMin": 950,
                 "pClosing": 1050, "qTotTran5J": 25000, "qTotCap": 26000000},
                {"dEven": 20261202, "pFirst": 1050, "pMax": 1120, "pMin": 1030,
                 "pClosing": 1100, "qTotTran5J": 30000, "qTotCap": 33000000}
            ]})
        return httpx.Response(404)

    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    initialize_database(engine)
    sessions = create_session_factory(engine)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        provider = TsetmcProvider(client=client)
        with sessions.begin() as session:
            result = await ingest_tsetmc_symbol(
                session, provider, "فولاد", date(2026, 12, 1), date(2026, 12, 2)
            )
    with sessions() as session:
        rows = session.query(DailyPriceRecord).order_by(DailyPriceRecord.session_date).all()
        assert len(rows) == 2
        assert rows[0].close == Decimal("1050.0000")
        assert rows[1].close == Decimal("1100.0000")
        assert rows[0].ingestion_run_id == result.ingestion_run_id
    assert result.symbol == "فولاد"
    assert result.record_count == 2
    assert result.first_session == date(2026, 12, 1)
    assert result.last_session == date(2026, 12, 2)
    engine.dispose()


@pytest.mark.asyncio
async def test_ingestion_rejects_invalid_date_range_before_network_call() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    initialize_database(engine)
    sessions = create_session_factory(engine)
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda _: httpx.Response(500))) as client:
        provider = TsetmcProvider(client=client)
        with sessions.begin() as session:
            with pytest.raises(ValueError, match="start_date"):
                await ingest_tsetmc_symbol(
                    session, provider, "فولاد", date(2026, 12, 2), date(2026, 12, 1)
                )
    engine.dispose()
