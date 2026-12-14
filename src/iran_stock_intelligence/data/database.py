"""SQLAlchemy persistence models for instruments and market observations."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker


class Base(DeclarativeBase):
    """Declarative base for project database tables."""


class InstrumentRecord(Base):
    """Canonical listed instrument identity."""

    __tablename__ = "instruments"
    __table_args__ = (UniqueConstraint("symbol", "market", name="uq_instrument_symbol_market"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    market: Mapped[str | None] = mapped_column(String(128))
    industry: Mapped[str | None] = mapped_column(String(256))
    isin: Mapped[str | None] = mapped_column(String(32), index=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="IRR")

    prices: Mapped[list["DailyPriceRecord"]] = relationship(back_populates="instrument")


class IngestionRunRecord(Base):
    """Audit record for one provider import operation."""

    __tablename__ = "ingestion_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    source_reference: Mapped[str | None] = mapped_column(String(1024))
    provider_version: Mapped[str | None] = mapped_column(String(128))
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    record_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class DailyPriceRecord(Base):
    """Daily OHLCV record, keyed by instrument, date, and currency unit."""

    __tablename__ = "daily_prices"

    instrument_id: Mapped[int] = mapped_column(
        ForeignKey("instruments.id", ondelete="CASCADE"), primary_key=True
    )
    session_date: Mapped[date] = mapped_column(Date, primary_key=True)
    price_unit: Mapped[str] = mapped_column(String(3), primary_key=True)
    open: Mapped[Decimal] = mapped_column(Numeric(24, 4), nullable=False)
    high: Mapped[Decimal] = mapped_column(Numeric(24, 4), nullable=False)
    low: Mapped[Decimal] = mapped_column(Numeric(24, 4), nullable=False)
    close: Mapped[Decimal] = mapped_column(Numeric(24, 4), nullable=False)
    volume: Mapped[int] = mapped_column(Integer, nullable=False)
    value: Mapped[Decimal | None] = mapped_column(Numeric(30, 4))
    adjusted_close: Mapped[Decimal | None] = mapped_column(Numeric(24, 4))
    ingestion_run_id: Mapped[int] = mapped_column(
        ForeignKey("ingestion_runs.id"), nullable=False, index=True
    )

    instrument: Mapped[InstrumentRecord] = relationship(back_populates="prices")


def create_database_engine(database_url: str, *, echo: bool = False) -> Engine:
    """Create an engine; SQLite connections support cross-thread test usage."""
    kwargs: dict[str, object] = {"echo": echo, "pool_pre_ping": True}
    if database_url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    return create_engine(database_url, **kwargs)


def initialize_database(engine: Engine) -> None:
    """Create tables that do not yet exist."""
    Base.metadata.create_all(engine)


def create_session_factory(engine: Engine) -> sessionmaker:
    """Return a session factory bound to the supplied engine."""
    return sessionmaker(bind=engine, expire_on_commit=False)


class CodalFilingRecord(Base):
    """One immutable Codal disclosure; corrections are separate filings."""

    __tablename__ = "codal_filings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_reference: Mapped[str] = mapped_column(String(256), nullable=False, unique=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(1024), nullable=False)
    period_months: Mapped[int | None] = mapped_column(Integer)
    period_end: Mapped[date | None] = mapped_column(Date)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_audited: Mapped[bool | None] = mapped_column()
    is_consolidated: Mapped[bool | None] = mapped_column()
    is_correction: Mapped[bool] = mapped_column(nullable=False, default=False)
    source_url: Mapped[str | None] = mapped_column(String(2048))
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    lines: Mapped[list["FinancialStatementLineRecord"]] = relationship(
        back_populates="filing", cascade="all, delete-orphan"
    )


class FinancialStatementLineRecord(Base):
    """A normalized row from a Codal financial statement sheet."""

    __tablename__ = "financial_statement_lines"
    __table_args__ = (
        UniqueConstraint(
            "filing_id", "statement_type", "line_key",
            name="uq_statement_filing_type_line",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    filing_id: Mapped[int] = mapped_column(
        ForeignKey("codal_filings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    statement_type: Mapped[str] = mapped_column(String(64), nullable=False)
    line_key: Mapped[str] = mapped_column(String(128), nullable=False)
    line_code: Mapped[str | None] = mapped_column(String(128))
    line_name: Mapped[str] = mapped_column(String(512), nullable=False)
    value: Mapped[Decimal | None] = mapped_column(Numeric(30, 4))
    unit: Mapped[str | None] = mapped_column(String(64))
    period_label: Mapped[str | None] = mapped_column(String(128))

    filing: Mapped[CodalFilingRecord] = relationship(back_populates="lines")
