"""Persistence for versioned Codal disclosures and normalized statement rows."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from iran_stock_intelligence.data.database import (
    CodalFilingRecord,
    FinancialStatementLineRecord,
)
from iran_stock_intelligence.data.codal_models import CodalStatementBatch


def save_codal_statement_batch(session: Session, batch: CodalStatementBatch) -> int:
    """Insert or refresh one source filing while preserving distinct corrections.

    The source_reference must be the stable Codal filing identifier, not a title
    or date. The caller owns commit and rollback.
    """
    filing_data = batch.filing
    filing = session.scalar(
        select(CodalFilingRecord).where(
            CodalFilingRecord.source_reference == filing_data.source_reference
        )
    )
    values = {
        "symbol": filing_data.symbol,
        "title": filing_data.title,
        "period_months": filing_data.period_months,
        "period_end": filing_data.period_end,
        "published_at": filing_data.published_at,
        "is_audited": filing_data.is_audited,
        "is_consolidated": filing_data.is_consolidated,
        "is_correction": filing_data.is_correction,
        "source_url": filing_data.source_url,
        "retrieved_at": batch.retrieved_at,
    }
    if filing is None:
        filing = CodalFilingRecord(source_reference=filing_data.source_reference, **values)
        session.add(filing)
        session.flush()
    else:
        for field, value in values.items():
            setattr(filing, field, value)
        session.flush()

    existing = {
        (row.statement_type, row.line_key): row
        for row in session.scalars(
            select(FinancialStatementLineRecord).where(
                FinancialStatementLineRecord.filing_id == filing.id
            )
        )
    }
    incoming_keys: set[tuple[str, str]] = set()
    for item in batch.lines:
        key = (item.statement_type, item.line_key)
        incoming_keys.add(key)
        line_values = {
            "line_code": item.line_code,
            "line_name": item.line_name,
            "value": item.value,
            "unit": item.unit,
            "period_label": item.period_label,
        }
        record = existing.get(key)
        if record is None:
            session.add(
                FinancialStatementLineRecord(
                    filing_id=filing.id,
                    statement_type=item.statement_type,
                    line_key=item.line_key,
                    **line_values,
                )
            )
        else:
            for field, value in line_values.items():
                setattr(record, field, value)

    for key, record in existing.items():
        if key not in incoming_keys:
            session.delete(record)

    return filing.id
