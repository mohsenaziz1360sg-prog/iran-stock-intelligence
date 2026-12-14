from datetime import date, datetime, timezone
from io import BytesIO

import pytest
from openpyxl import Workbook

from iran_stock_intelligence.data.codal_models import CodalFiling
from iran_stock_intelligence.data.codal_excel import parse_codal_workbook


def workbook_bytes() -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["شرح", "سال جاری", "سال قبل"])
    sheet.append(["درآمدهای عملیاتی", 1250000, 900000])
    sheet.append(["سود خالص", 230000, 180000])
    output = BytesIO()
    workbook.save(output)
    workbook.close()
    return output.getvalue()


def filing() -> CodalFiling:
    return CodalFiling(
        source_reference="serial-123",
        symbol="فولاد",
        title="صورت مالی آزمایشی",
        period_months=12,
        period_end=date(2026, 3, 20),
        published_at=datetime(2026, 4, 10, tzinfo=timezone.utc),
        source_url="https://www.codal.ir/Reports/Decision.aspx?LetterSerial=serial-123",
    )


def mapping() -> dict:
    return {
        "درآمدهای عملیاتی": {
            "statement_type": "income_statement",
            "line_key": "revenue",
            "value_column": 2,
            "unit": "million_rial",
            "period_label": "سال جاری",
        },
        "سود خالص": {
            "statement_type": "income_statement",
            "line_key": "net_income",
            "value_column": 2,
            "unit": "million_rial",
            "period_label": "سال جاری",
        },
    }


def test_parse_codal_workbook_uses_explicit_column_and_unit() -> None:
    batch = parse_codal_workbook(workbook_bytes(), filing(), mapping())
    values = {line.line_key: line.value for line in batch.lines}
    assert values["revenue"] == 1250000
    assert values["net_income"] == 230000
    assert {line.unit for line in batch.lines} == {"million_rial"}
    assert {line.period_label for line in batch.lines} == {"سال جاری"}


def test_parser_normalizes_arabic_persian_label_variants() -> None:
    config = mapping()
    config["درآمدهای عملیاتی"] = config.pop("درآمدهاي عملیاتی")
    batch = parse_codal_workbook(workbook_bytes(), filing(), config)
    assert any(line.line_key == "revenue" for line in batch.lines)


def test_parser_rejects_missing_unit_or_period() -> None:
    config = mapping()
    config["سود خالص"]["unit"] = ""
    with pytest.raises(ValueError, match="explicit unit"):
        parse_codal_workbook(workbook_bytes(), filing(), config)


def test_parser_rejects_empty_or_unmatched_mapping() -> None:
    with pytest.raises(ValueError, match="cannot be empty"):
        parse_codal_workbook(workbook_bytes(), filing(), {})
    with pytest.raises(ValueError, match="none of the configured"):
        parse_codal_workbook(workbook_bytes(), filing(), {
            "عنوان ناشناخته": {
                "statement_type": "income_statement",
                "line_key": "unknown",
                "value_column": 2,
                "unit": "rial",
                "period_label": "FY",
            }
        })
