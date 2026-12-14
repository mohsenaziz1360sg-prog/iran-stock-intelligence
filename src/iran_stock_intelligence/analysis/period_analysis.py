"""Period-aware fundamental calculations without mixing fiscal periods."""
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from typing import Optional

from iran_stock_intelligence.analysis.fundamentals import (
    FundamentalSnapshot,
    calculate_growth,
    calculate_fundamental_metrics,
)


@dataclass(frozen=True)
class DatedFundamental:
    """A snapshot tied to the period end and public availability date."""

    period_end: date
    published_at: date
    period_months: int
    snapshot: FundamentalSnapshot

    def __post_init__(self) -> None:
        if self.period_months not in (3, 6, 9, 12):
            raise ValueError("period_months must be 3, 6, 9, or 12")
        if self.published_at < self.period_end:
            raise ValueError("published_at cannot precede period_end")


def _annualize(value: Optional[float], months: int) -> Optional[float]:
    if value is None:
        return None
    return value * 12 / months


def trailing_twelve_months(
    periods: list[DatedFundamental],
) -> dict[str, Optional[float]]:
    """Build TTM flow metrics from four consecutive, non-overlapping quarters.

    Only 3-month observations are accepted. Stock/balance-sheet metrics are not
    summed; the latest quarter-end balance-sheet values are carried separately.
    """
    ordered = sorted(periods, key=lambda item: item.period_end)
    if len(ordered) != 4 or any(item.period_months != 3 for item in ordered):
        raise ValueError("TTM requires exactly four quarterly snapshots")
    for left, right in zip(ordered, ordered[1:]):
        if (right.period_end - left.period_end).days not in range(70, 111):
            raise ValueError("quarterly periods are not consecutive")
    flow_fields = ("revenue", "gross_profit", "operating_profit", "net_income")
    result: dict[str, Optional[float]] = {}
    for field in flow_fields:
        values = [getattr(item.snapshot, field) for item in ordered]
        result[field] = None if any(value is None for value in values) else sum(values)  # type: ignore[arg-type]
    latest = ordered[-1].snapshot
    for field in ("total_assets", "equity", "total_liabilities", "current_assets", "current_liabilities"):
        result[field] = getattr(latest, field)
    result["eps"] = (
        safe_eps_sum([item.snapshot.eps for item in ordered])
    )
    return result


def safe_eps_sum(values: list[Optional[float]]) -> Optional[float]:
    """Sum quarterly EPS only when all four values are explicitly present."""
    return None if any(value is None for value in values) else sum(values)  # type: ignore[arg-type]


def year_over_year_growth(
    current: DatedFundamental,
    prior: DatedFundamental,
) -> dict[str, Optional[float]]:
    """Compare same-length fiscal periods separated by approximately one year."""
    if current.period_months != prior.period_months:
        raise ValueError("period lengths must match for YoY comparison")
    day_gap = (current.period_end - prior.period_end).days
    if day_gap not in range(350, 381):
        raise ValueError("period ends must be approximately one year apart")
    fields = ("revenue", "gross_profit", "operating_profit", "net_income")
    return {
        f"{field}_yoy": calculate_growth(
            getattr(current.snapshot, field), getattr(prior.snapshot, field)
        )
        for field in fields
    }


def snapshot_metrics(snapshot: FundamentalSnapshot) -> Mapping[str, Optional[float]]:
    """Expose the existing ratio engine for a period snapshot."""
    return calculate_fundamental_metrics(snapshot)
