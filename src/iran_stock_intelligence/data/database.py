"""SQLAlchemy persistence models for instruments and market observations."""

from datetime import datetime, timezone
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
    session_date: Mapped[datetime.date] = mapped_column(Date, primary_key=True)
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
