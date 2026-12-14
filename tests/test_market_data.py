from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from iran_stock_intelligence.data.models import (
    DataProvenance,
    DailyPrice,
    MarketDataBatch,
    MarketInstrument,
)
from iran_stock_intelligence.data.normalization import parse_decimal, parse_integer
from iran_stock_intelligence.data.quality import validate_price_history


def make_price(day: int = 1, symbol: str = "فولاد") -> DailyPrice:
    return DailyPrice(
        symbol=symbol,
        session_date=date(2026, 12, day),
        open=Decimal("100"),
        high=Decimal("110"),
        low=Decimal("90"),
        close=Decimal("105"),
        volume=1000,
        price_unit="IRT",
    )


def test_parse_persian_and_arabic_digits() -> None:
    assert parse_decimal("۱۲۳٬۴۵۶٫۷") == Decimal("123456.7")
    assert parse_decimal("١٢٣٤") == Decimal("1234")
    assert parse_integer("۱٬۲۳۴") == 1234


def test_parse_integer_rejects_fraction() -> None:
    with pytest.raises(ValueError):
        parse_integer("۱۲٫۵")


def test_daily_price_rejects_invalid_ohlc() -> None:
    with pytest.raises(ValidationError):
        DailyPrice(
            symbol="TEST",
            session_date=date(2026, 12, 1),
            open=100,
            high=90,
            low=80,
            close=85,
            volume=10,
        )


def test_provenance_requires_timezone() -> None:
    with pytest.raises(ValidationError):
        DataProvenance(
            source_name="test",
            retrieved_at=datetime(2026, 12, 1),
        )


def test_batch_rejects_mixed_currency_units() -> None:
    instrument = MarketInstrument(symbol="فولاد", name="فولاد مبارکه", currency="IRT")
    with pytest.raises(ValidationError):
        MarketDataBatch(
            instrument=instrument,
            prices=(make_price(),),
            provenance=DataProvenance(
                source_name="fixture",
                retrieved_at=datetime.now(timezone.utc),
            ),
            price_unit="IRR",
        )


def test_quality_check_detects_unsorted_history() -> None:
    assert "history is not sorted by session_date" in validate_price_history(
        [make_price(2), make_price(1)]
    )
