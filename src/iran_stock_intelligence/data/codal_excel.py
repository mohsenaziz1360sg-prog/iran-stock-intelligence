"""Explicit, auditable extraction of mapped rows from Codal XLSX workbooks.

The workbook parser deliberately does not guess account meanings, period columns,
or monetary units. The caller supplies an exact row-label mapping and 1-based
value-column index for each account.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from io import BytesIO
from typing import TypedDict

from openpyxl import load_workbook

from iran_stock_intelligence.data.codal_models import (
    CodalFiling,
    CodalStatementBatch,
    FinancialStatementLine,
    StatementType,
)


class WorkbookLineMapping(TypedDict):
    statement_type: StatementType
    line_key: str
    value_column: int
    unit: str
    period_label: str


def normalize_persian_label(value: object) -> str:
    """Normalize common Persian/Arabic character and whitespace variants."""
    text = str(value or "").strip()
    return (
        text.replace("ي", "ی")
        .replace("ك", "ک")
        .replace("\u200c", " ")
        .replace("\u200f", "")
        .replace("\u200e", "")
        .replace("\u0640", "")
        .replace("\u066c", "")
        .replace("\u066b", ".")
    )


def parse_codal_workbook(
    content: bytes,
    filing: CodalFiling,
    line_mapping: dict[str, WorkbookLineMapping],
    *,
    retrieved_at: datetime | None = None,
) -> CodalStatementBatch:
    """Parse only explicitly mapped rows and columns into a validated batch.

    value_column is a 1-based Excel column number. unit and period_label are
    mandatory mapping fields; this function never infers either from magnitude.
    """
    if not content.startswith(b"PK"):
        raise ValueError("content does not appear to be an XLSX workbook")
    if not line_mapping:
        raise ValueError("line_mapping cannot be empty")
    normalized_mapping: dict[str, WorkbookLineMapping] = {}
    for label, config in line_mapping.items():
        key = normalize_persian_label(label)
        if not key:
            raise ValueError("mapping labels cannot be empty")
        if config["value_column"] < 2:
            raise ValueError("value_column must point to a data column after the label")
        if not config["unit"].strip() or not config["period_label"].strip():
            raise ValueError("each mapping requires an explicit unit and period_label")
        normalized_mapping[key] = config

    workbook = load_workbook(BytesIO(content), read_only=True, data_only=True)
    found: dict[tuple[str, str], FinancialStatementLine] = {}
    try:
        for sheet in workbook.worksheets:
            for row in sheet.iter_rows(values_only=True):
                if not row:
                    continue
                label = normalize_persian_label(row[0])
                config = normalized_mapping.get(label)
                if config is None:
                    continue
                if len(row) < config["value_column"]:
                    raise ValueError(
                        f"workbook row '{label}' does not contain configured column "
                        f"{config['value_column']}"
                    )
                raw_value = row[config["value_column"] - 1]
                if raw_value is None or str(raw_value).strip() == "":
                    value = None
                else:
                    try:
                        value = Decimal(str(raw_value).replace(",", "").strip())
                    except (InvalidOperation, ValueError) as exc:
                        raise ValueError(f"non-numeric value for workbook row '{label}'") from exc
                found[(config["statement_type"], config["line_key"])] = FinancialStatementLine(
                    statement_type=config["statement_type"],
                    line_key=config["line_key"],
                    line_name=label,
                    value=value,
                    unit=config["unit"],
                    period_label=config["period_label"],
                )
    finally:
        workbook.close()

    lines = tuple(found.values())
    if not lines:
        raise ValueError("none of the configured financial statement rows were found")
    timestamp = retrieved_at or datetime.now(timezone.utc)
    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise ValueError("retrieved_at must be timezone-aware")
    return CodalStatementBatch(
        filing=filing,
        lines=lines,
        retrieved_at=timestamp,
    )
