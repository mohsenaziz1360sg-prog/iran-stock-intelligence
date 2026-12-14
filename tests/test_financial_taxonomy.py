import pytest

from iran_stock_intelligence.analysis.financial_taxonomy import (
    financial_concepts,
    normalize_financial_label,
    resolve_financial_line,
)


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        ("درآمدهاي عملياتي", "revenue"),
        ("درآمدهای عملیاتی", "revenue"),
        ("سود (زیان) خالص", "net_income"),
        ("حقوق صاحبان سهام", "equity"),
        ("جریان نقد سرمایه‌گذاری", "investing_cash_flow"),
        ("EPS", "eps"),
    ],
)
def test_curated_aliases_resolve_exactly(label: str, expected: str) -> None:
    result = resolve_financial_line(label)
    assert result.status == "matched"
    assert result.concept is not None
    assert result.concept.key == expected
    assert result.confidence == 1.0


def test_normalization_handles_arabic_glyphs_and_spacing() -> None:
    assert normalize_financial_label("هزینه‌های مالی") == normalize_financial_label(
        "هزینه های مالی"
    )
    assert normalize_financial_label("كالا ي") == normalize_financial_label("کالا ی")


def test_unknown_or_partial_label_is_not_guessed() -> None:
    assert resolve_financial_line("سایر درآمدهای متفرقه").status == "unmatched"
    assert resolve_financial_line("درآمد").status == "unmatched"


def test_catalogue_covers_three_statement_families() -> None:
    assert {item.statement_type for item in financial_concepts()} == {
        "income_statement", "balance_sheet", "cash_flow"
    }
    assert len({item.key for item in financial_concepts()}) == len(financial_concepts())
