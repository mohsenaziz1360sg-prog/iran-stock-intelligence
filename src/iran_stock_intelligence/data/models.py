"""Canonical, source-aware market data contracts.

Dates are stored as Gregorian dates. Monetary values are Decimal and always carry
an explicit unit so rial and toman values cannot be silently mixed.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


PriceUnit = Literal["IRR", "IRT"]


class MarketInstrument(BaseModel):
    """Identity and trading metadata for a listed instrument."""

    model_config = ConfigDict(str_strip_whitespace=True, frozen=True)

    symbol: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=256)
    market: str | None = None
    industry: str | None = None
    isin: str | None = None
    currency: PriceUnit = "IRR"


class DailyPrice(BaseModel):
    """One instrument's OHLCV observation for a single trading session."""

    model_config = ConfigDict(frozen=True)

    symbol: str = Field(min_length=1, max_length=32)
    session_date: date
    open: Decimal = Field(gt=0)
    high: Decimal = Field(gt=0)
    low: Decimal = Field(gt=0)
    close: Decimal = Field(gt=0)
    volume: int = Field(ge=0)
    value: Decimal | None = Field(default=None, ge=0)
    adjusted_close: Decimal | None = Field(default=None, gt=0)
    price_unit: PriceUnit = "IRR"

    @model_validator(mode="after")
    def validate_ohlc(self) -> "DailyPrice":
        if self.high < max(self.open, self.close, self.low):
            raise ValueError("high must be greater than or equal to open, close, and low")
        if self.low > min(self.open, self.close, self.high):
            raise ValueError("low must be less than or equal to open, close, and high")
        return self


class DataProvenance(BaseModel):
    """Lineage metadata describing where and when a dataset was obtained."""

    model_config = ConfigDict(frozen=True)

    source_name: str = Field(min_length=1)
    source_reference: str | None = None
    retrieved_at: datetime
    provider_version: str | None = None

    @field_validator("retrieved_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("retrieved_at must be timezone-aware")
        return value


class MarketDataBatch(BaseModel):
    """A batch of observations tied to one instrument, unit, and source."""

    model_config = ConfigDict(frozen=True)

    instrument: MarketInstrument
    prices: tuple[DailyPrice, ...]
    provenance: DataProvenance
    price_unit: PriceUnit

    @model_validator(mode="after")
    def validate_batch(self) -> "MarketDataBatch":
        seen: set[date] = set()
        for price in self.prices:
            if price.symbol != self.instrument.symbol:
                raise ValueError("all prices must belong to the batch instrument")
            if price.price_unit != self.price_unit:
                raise ValueError("all prices must use the batch price_unit")
            if price.session_date in seen:
                raise ValueError(f"duplicate session date: {price.session_date}")
            seen.add(price.session_date)
        return self
