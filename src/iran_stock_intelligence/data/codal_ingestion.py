"""Codal workbook ingestion orchestration."""
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from iran_stock_intelligence.data.codal_excel import WorkbookLineMapping, parse_codal_workbook
from iran_stock_intelligence.data.codal_models import CodalFiling
from iran_stock_intelligence.data.codal_repository import save_codal_statement_batch
from iran_stock_intelligence.providers.codal import CodalProvider


@dataclass(frozen=True)
class CodalIngestionResult:
    """Audit-friendly summary of one downloaded and persisted filing."""

    filing_id: int
    source_reference: str
    symbol: str
    line_count: int
    retrieved_at: datetime


async def ingest_codal_workbook(
    session: Session,
    provider: CodalProvider,
    filing: CodalFiling,
    excel_url: str,
    line_mapping: dict[str, WorkbookLineMapping],
) -> CodalIngestionResult:
    """Download, explicitly map, validate, and persist one Codal XLSX filing.

    The caller owns the SQLAlchemy transaction and must commit or roll back.
    No report values, units, or period columns are inferred.
    """
    retrieved_at = datetime.now(timezone.utc)
    content = await provider.download_excel(excel_url)
    batch = parse_codal_workbook(
        content,
        filing,
        line_mapping,
        retrieved_at=retrieved_at,
    )
    filing_id = save_codal_statement_batch(session, batch)
    return CodalIngestionResult(
        filing_id=filing_id,
        source_reference=filing.source_reference,
        symbol=filing.symbol,
        line_count=len(batch.lines),
        retrieved_at=retrieved_at,
    )
