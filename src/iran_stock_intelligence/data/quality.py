"""Reusable data-quality checks for market observations."""

from collections import Counter
from datetime import date
from typing import Iterable

from .models import DailyPrice


def find_duplicate_sessions(prices: Iterable[DailyPrice]) -> list[date]:
    """Return duplicated trading dates in encounter order."""
    dates = [item.session_date for item in prices]
    counts = Counter(dates)
    return [day for day in dict.fromkeys(dates) if counts[day] > 1]


def validate_price_history(prices: Iterable[DailyPrice]) -> list[str]:
    """Return human-readable quality issues without silently changing input data."""
    items = list(prices)
    issues: list[str] = []
    duplicates = find_duplicate_sessions(items)
    if duplicates:
        issues.append("duplicate session dates: " + ", ".join(day.isoformat() for day in duplicates))
    if items:
        symbols = {item.symbol for item in items}
        units = {item.price_unit for item in items}
        if len(symbols) > 1:
            issues.append("history contains more than one symbol")
        if len(units) > 1:
            issues.append("history mixes price units")
        dates = [item.session_date for item in items]
        if dates != sorted(dates):
            issues.append("history is not sorted by session_date")
    return issues
