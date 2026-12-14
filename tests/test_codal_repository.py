from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from iran_stock_intelligence.data.codal_models import (
    CodalFiling,
    CodalStatementBatch,
    FinancialStatementLine,
)
from iran_stock_intelligence.data.codal_repository import save_codal_statement_batch
from iran_stock_intelligence.data.database import (
    CodalFilingRecord,
    FinancialStatementLineRecord,
    create_database_engine,
    create_session_factory,
    initialize_database,
)


def make_batch(net_income: str) -> CodalStatementBatch:
    return CodalStatementBatch(
        filing=CodalFiling(
            source_reference="letter-serial-001",
            symbol="فولاد",
            title="صورت‌های مالی میان‌دوره‌ای",
            period_months=6,
            period_end=date(2026, 9, 22),
            published_at=datetime(2026, 10, 22, 14, 37, tzinfo=timezone.utc),
            is_audited=False,
            is_consolidated=False,
        ),
        lines=(
            FinancialStatementLine(
                statement_type="income_statement",
                line_key="net-income",
                line_code="profit",
                line_name="سود خالص",
                value=Decimal(net_income),
                unit="million_IRR",
                period_label="six_months",
            ),
            FinancialStatementLine(
                statement_type="balance_sheet",
                line_key="total-assets",
                line_name="جمع دارایی‌ها",
                value=Decimal("900000"),
                unit="million_IRR",
                period_label="as_of_period_end",
            ),
        ),
        retrieved_at=datetime(2026, 10, 23, tzinfo=timezone.utc),
    )


def test_save_codal_filing_and_refresh_statement_rows() -> None:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    initialize_database(engine)
    sessions = create_session_factory(engine)

    with sessions.begin() as session:
        filing_id = save_codal_statement_batch(session, make_batch("125000"))

    with sessions.begin() as session:
        same_filing_id = save_codal_statement_batch(session, make_batch("130000"))

    with sessions() as session:
        filings = session.query(CodalFilingRecord).all()
        lines = session.query(FinancialStatementLineRecord).all()
        assert len(filings) == 1
        assert len(lines) == 2
        assert filings[0].id == filing_id == same_filing_id
        income = next(row for row in lines if row.line_key == "net-income")
        assert income.value == Decimal("130000.0000")

    engine.dispose()


def test_codal_batch_requires_unique_line_keys_and_aware_dates() -> None:
    batch = make_batch("125000")
    with pytest.raises(ValueError, match="duplicate line_key"):
        CodalStatementBatch(
            filing=batch.filing,
            lines=(batch.lines[0], batch.lines[0]),
            retrieved_at=batch.retrieved_at,
        )
    with pytest.raises(ValueError, match="timezone-aware"):
        CodalFiling(
            source_reference="x",
            symbol="نماد",
            title="گزارش",
            published_at=datetime(2026, 1, 1),
        )
