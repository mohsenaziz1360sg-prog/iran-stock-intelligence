"""Period-aware fundamental calculations without mixing fiscal periods."""
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from typing import Literal, Optional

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
    flow_basis: Literal["quarterly", "cumulative_ytd"] = "quarterly"

    def __post_init__(self) -> None:
        if self.period_months not in (3, 6, 9, 12):
            raise ValueError("period_months must be 3, 6, 9, or 12")
        if self.published_at < self.period_end:
            raise ValueError("published_at cannot precede period_end")


def trailing_twelve_months(
    periods: list[DatedFundamental],
) -> dict[str, Optional[float]]:
    """Build TTM flows from four quarters; support discrete or cumulative YTD input.

    Balance-sheet values are point-in-time stocks and are taken from the latest
    quarter. Flow values from cumulative YTD statements are differenced before
    summation. The four input periods must be consecutive and use one flow basis.
    """
    ordered = sorted(periods, key=lambda item: item.period_end)
    if len(ordered) != 4:
        raise ValueError("TTM requires exactly four quarterly snapshots")
    flow_bases = {item.flow_basis for item in ordered}
    if len(flow_bases) != 1:
        raise ValueError("quarterly and cumulative_ytd flow bases cannot be mixed")
    basis = ordered[0].flow_basis
    month_lengths = [item.period_months for item in ordered]
    if basis == "quarterly" and month_lengths != [3, 3, 3, 3]:
        raise ValueError("discrete quarterly inputs must each cover three months")
    if basis == "cumulative_ytd" and month_lengths != [3, 6, 9, 12]:
        raise ValueError("cumulative_ytd inputs must cover 3, 6, 9, and 12 months")
    for left, right in zip(ordered, ordered[1:]):
        if (right.period_end - left.period_end).days not in range(70, 111):
            raise ValueError("quarterly periods are not consecutive")
    flow_fields = ("revenue", "gross_profit", "operating_profit", "net_income")
    result: dict[str, Optional[float]] = {}
    for field in flow_fields:
        values = [getattr(item.snapshot, field) for item in ordered]
        if any(value is None for value in values):
            result[field] = None
        elif ordered[0].flow_basis == "cumulative_ytd":
            # Q1, Q2 YTD, Q3 YTD, Q4 YTD -> four discrete quarters.
            discrete = [values[0]] + [
                values[index] - values[index - 1]  # type: ignore[operator]
                for index in range(1, 4)
            ]
            result[field] = sum(discrete)  # type: ignore[arg-type]
        else:
            result[field] = sum(values)  # type: ignore[arg-type]

    latest = ordered[-1].snapshot
    for field in ("total_assets", "equity", "total_liabilities", "current_assets", "current_liabilities"):
        result[field] = getattr(latest, field)

    eps_values = [item.snapshot.eps for item in ordered]
    if any(value is None for value in eps_values):
        result["eps"] = None
    elif ordered[0].flow_basis == "cumulative_ytd":
        result["eps"] = eps_values[-1]
    else:
        result["eps"] = safe_eps_sum(eps_values)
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
    if current.flow_basis != prior.flow_basis:
        raise ValueError("flow bases must match for YoY comparison")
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
