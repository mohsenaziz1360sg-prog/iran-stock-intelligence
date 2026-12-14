"""Human-readable Persian fundamental research reports."""
from collections.abc import Mapping
from datetime import date
from math import isfinite


_LABELS = {
    "eps": "سود هر سهم",
    "pe": "نسبت قیمت به سود",
    "pb": "نسبت قیمت به ارزش دفتری",
    "gross_margin": "حاشیه سود ناخالص",
    "operating_margin": "حاشیه سود عملیاتی",
    "net_margin": "حاشیه سود خالص",
    "roe": "بازده حقوق صاحبان سهام",
    "roa": "بازده دارایی‌ها",
    "debt_to_equity": "بدهی به حقوق صاحبان سهام",
    "current_ratio": "نسبت جاری",
    "market_cap": "ارزش بازار",
    "dividend_yield": "بازده سود نقدی",
    "book_value_per_share": "ارزش دفتری هر سهم",
}


def _format_value(value: float | None, key: str) -> str:
    if value is None:
        return "ناموجود"
    if not isfinite(value):
        return "نامعتبر"
    if key in {
        "gross_margin", "operating_margin", "net_margin", "roe", "roa", "dividend_yield"
    }:
        return f"{value * 100:,.2f}%"
    return f"{value:,.2f}"


def build_fundamental_report(
    symbol: str,
    period_label: str,
    metrics: Mapping[str, float | None],
    *,
    report_date: date,
    currency_unit: str,
    warnings: tuple[str, ...] = (),
) -> str:
    """Render a compact Persian Markdown report from already validated metrics."""
    if not symbol.strip() or not period_label.strip() or not currency_unit.strip():
        raise ValueError("symbol, period_label, and currency_unit are required")
    lines = [
        f"# گزارش بنیادی {symbol.strip()}",
        "",
        f"- دوره گزارش: {period_label.strip()}",
        f"- تاریخ تهیه: {report_date.isoformat()}",
        f"- واحد پولی مقادیر: {currency_unit.strip()}",
        "",
        "## شاخص‌های مالی",
        "",
        "| شاخص | مقدار |",
        "|---|---:|",
    ]
    for key, label in _LABELS.items():
        if key in metrics:
            lines.append(f"| {label} | {_format_value(metrics[key], key)} |")
    unknown = sorted(set(metrics) - set(_LABELS))
    for key in unknown:
        lines.append(f"| {key} | {_format_value(metrics[key], key)} |")
    if warnings:
        lines.extend(["", "## ملاحظات و محدودیت‌ها", ""])
        lines.extend(f"- {warning}" for warning in warnings)
    lines.extend([
        "",
        "---",
        "این گزارش خروجی محاسبات نرم‌افزاری است؛ کیفیت نتیجه به صحت داده‌های منبع، "
        "واحدها، تاریخ انتشار و مفروضات وابسته است.",
    ])
    return "\n".join(lines)
