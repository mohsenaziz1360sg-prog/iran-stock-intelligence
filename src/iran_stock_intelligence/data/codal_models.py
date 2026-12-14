"""Canonical models for Codal filings and financial-statement facts."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


StatementType = Literal[
    "income_statement",
    "balance_sheet",
    "cash_flow",
    "equity_changes",
    "other",
]


class CodalFiling(BaseModel):
    """Metadata for one published disclosure; each correction remains a new filing."""

    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)

    source_reference: str = Field(min_length=1, max_length=256)
    symbol: str = Field(min_length=1, max_length=32)
    title: str = Field(min_length=1, max_length=1024)
    period_months: int | None = Field(default=None, ge=1, le=12)
    period_end: date | None = None
    published_at: datetime
    is_audited: bool | None = None
    is_consolidated: bool | None = None
    is_correction: bool = False
    source_url: str | None = None

    @field_validator("published_at")
    @classmethod
    def require_aware_published_at(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("published_at must be timezone-aware")
        return value


class FinancialStatementLine(BaseModel):
    """One normalized financial statement row."""

    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)

    statement_type: StatementType
    line_key: str = Field(min_length=1, max_length=128)
    line_code: str | None = None
    line_name: str = Field(min_length=1, max_length=512)
    value: Decimal | None = None
    unit: str | None = None
    period_label: str | None = None


class CodalStatementBatch(BaseModel):
    """A filing and its extracted statement rows."""

    model_config = ConfigDict(frozen=True)

    filing: CodalFiling
    lines: tuple[FinancialStatementLine, ...]
    retrieved_at: datetime

    @field_validator("retrieved_at")
    @classmethod
    def require_aware_retrieved_at(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("retrieved_at must be timezone-aware")
        return value

    @model_validator(mode="after")
    def unique_statement_lines(self) -> "CodalStatementBatch":
        keys = [(line.statement_type, line.line_key) for line in self.lines]
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate line_key within a statement type")
        return self
