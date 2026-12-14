from datetime import date

from iran_stock_intelligence.reporting.fundamentals import build_fundamental_report


def test_persian_fundamental_report_formats_metrics_and_warnings() -> None:
    report = build_fundamental_report(
        "فولاد",
        "TTM منتهی به ۱۴۰۵/۰۹/۳۰",
        {"eps": 1250, "pe": 6.5, "roe": 0.18, "net_margin": None},
        report_date=date(2026, 12, 14),
        currency_unit="ریال",
        warnings=("گزارش حسابرسی‌نشده است",),
    )
    assert "# گزارش بنیادی فولاد" in report
    assert "6.50" in report
    assert "18.00%" in report
    assert "ناموجود" in report
    assert "گزارش حسابرسی‌نشده است" in report


def test_report_requires_identity_fields() -> None:
    try:
        build_fundamental_report(
            "", "TTM", {}, report_date=date(2026, 1, 1), currency_unit="ریال"
        )
    except ValueError as exc:
        assert "required" in str(exc)
    else:
        raise AssertionError("expected missing symbol validation")
