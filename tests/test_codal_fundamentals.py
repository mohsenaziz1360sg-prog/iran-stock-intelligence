from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from iran_stock_intelligence.analysis.codal_fundamentals import (
    codal_batch_to_fundamental_snapshot,
)
from iran_stock_intelligence.analysis.fundamentals import calculate_fundamental_metrics
from iran_stock_intelligence.data.codal_models import (
    CodalFiling,
    CodalStatementBatch,
    FinancialStatementLine,
)


def make_batch() -> CodalStatementBatch:
    return CodalStatementBatch(
        filing=CodalFiling(
            source_reference="codal-123",
            symbol="فولاد",
            title="صورت سود و زیان",
            period_months=6,
            period_end=date(2026, 6, 21),
            published_at=datetime(2026, 7, 1, tzinfo=timezone.utc),
        ),
        lines=(
            FinancialStatementLine(
                statement_type="income_statement", line_key="sales-total",
                line_name="درآمد عملیاتی", value=Decimal("1000"), unit="million_IRR",
            ),
            FinancialStatementLine(
                statement_type="income_statement", line_key="profit-gross",
                line_name="سود ناخالص", value=Decimal("300"), unit="million_IRR",
            ),
            FinancialStatementLine(
                statement_type="income_statement", line_key="profit-net",
                line_name="سود خالص", value=Decimal("120"), unit="million_IRR",
            ),
            FinancialStatementLine(
                statement_type="balance_sheet", line_key="assets-total",
                line_name="جمع دارایی", value=Decimal("2000"), unit="million_IRR",
            ),
        ),
        retrieved_at=datetime(2026, 7, 2, tzinfo=timezone.utc),
    )


def test_codal_adapter_uses_explicit_line_key_mapping() -> None:
    snapshot = codal_batch_to_fundamental_snapshot(
        make_batch(),
        shares_outstanding=100,
        market_price=240,
        line_keys={
            "revenue": "sales-total",
            "gross_profit": "profit-gross",
            "net_income": "profit-net",
            "total_assets": "assets-total",
        },
    )
    metrics = calculate_fundamental_metrics(snapshot)
    assert metrics["gross_margin"] == pytest.approx(0.3)
    assert metrics["net_margin"] == pytest.approx(0.12)
    assert metrics["eps"] == pytest.approx(1.2)
    assert metrics["pe"] == pytest.approx(200)
    assert metrics["roa"] == pytest.approx(0.06)


def test_codal_adapter_does_not_invent_missing_values() -> None:
    snapshot = codal_batch_to_fundamental_snapshot(make_batch())
    assert snapshot.revenue is None
    assert snapshot.net_income is None
    assert snapshot.shares_outstanding is None
    assert snapshot.market_price is None


def test_codal_adapter_rejects_unknown_mapping_fields() -> None:
    with pytest.raises(ValueError, match="unsupported fundamental fields"):
        codal_batch_to_fundamental_snapshot(make_batch(), line_keys={"ebitda": "x"})
