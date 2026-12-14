from datetime import date, datetime, timezone
from io import BytesIO

import httpx
from openpyxl import Workbook

from iran_stock_intelligence.data.codal_models import CodalFiling
from iran_stock_intelligence.data.codal_ingestion import ingest_codal_workbook
from iran_stock_intelligence.data.database import (
    CodalFilingRecord,
    FinancialStatementLineRecord,
    create_database_engine,
    create_session_factory,
    initialize_database,
)
from iran_stock_intelligence.providers.codal import CodalProvider


def _xlsx() -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["شرح", "سال جاری"])
    sheet.append(["سود خالص", 125000])
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


async def test_ingest_codal_workbook_downloads_maps_and_persists() -> None:
    client = httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, content=_xlsx())
        )
    )
    provider = CodalProvider(client, min_interval_seconds=0)
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    initialize_database(engine)
    sessions = create_session_factory(engine)
    filing = CodalFiling(
        source_reference="serial-ingest-1",
        symbol="فولاد",
        title="صورت مالی",
        period_months=12,
        period_end=date(2026, 3, 20),
        published_at=datetime(2026, 4, 10, tzinfo=timezone.utc),
    )
    mapping = {
        "سود خالص": {
            "statement_type": "income_statement",
            "line_key": "net_income",
            "value_column": 2,
            "unit": "million_rial",
            "period_label": "سال جاری",
        }
    }
    with sessions.begin() as session:
        result = await ingest_codal_workbook(
            session, provider, filing, "/Reports/test.xlsx", mapping
        )
        assert result.line_count == 1
        assert result.source_reference == "serial-ingest-1"
    with sessions() as session:
        assert session.query(CodalFilingRecord).count() == 1
        line = session.query(FinancialStatementLineRecord).one()
        assert line.value == 125000
        assert line.unit == "million_rial"
    await client.aclose()
    engine.dispose()
