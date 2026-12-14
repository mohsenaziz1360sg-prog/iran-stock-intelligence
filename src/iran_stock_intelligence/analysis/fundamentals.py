"""Core accounting ratios and period-over-period fundamental analysis.

All monetary inputs must use one consistent unit (for example IRR or million IRR).
Growth and margin outputs are fractions: 0.15 means 15%.
"""
from dataclasses import dataclass, fields
from math import isfinite
from typing import Optional


@dataclass(frozen=True)
class FundamentalSnapshot:
    revenue: Optional[float] = None
    gross_profit: Optional[float] = None
    operating_profit: Optional[float] = None
    net_income: Optional[float] = None
    total_assets: Optional[float] = None
    equity: Optional[float] = None
    total_liabilities: Optional[float] = None
    current_assets: Optional[float] = None
    current_liabilities: Optional[float] = None
    shares_outstanding: Optional[float] = None
    market_price: Optional[float] = None
    eps: Optional[float] = None
    dividend_per_share: Optional[float] = None

    def __post_init__(self) -> None:
        for item in fields(self):
            value = getattr(self, item.name)
            if value is not None and (not isinstance(value, (int, float)) or not isfinite(value)):
                raise ValueError(f"{item.name} must be a finite number")
        if self.shares_outstanding is not None and self.shares_outstanding <= 0:
            raise ValueError("shares_outstanding must be positive")
        if self.market_price is not None and self.market_price < 0:
            raise ValueError("market_price cannot be negative")


def safe_ratio(numerator: Optional[float], denominator: Optional[float]) -> Optional[float]:
    if numerator is None or denominator is None or denominator == 0:
        return None
    return numerator / denominator


def calculate_growth(current: Optional[float], previous: Optional[float]) -> Optional[float]:
    """Return fractional growth; negative prior values are intentionally unsupported."""
    if current is None or previous is None or previous <= 0:
        return None
    return current / previous - 1


def calculate_fundamental_metrics(data: FundamentalSnapshot) -> dict[str, Optional[float]]:
    eps = data.eps
    if eps is None:
        eps = safe_ratio(data.net_income, data.shares_outstanding)
    bvps = safe_ratio(data.equity, data.shares_outstanding)
    market_cap = (
        data.market_price * data.shares_outstanding
        if data.market_price is not None and data.shares_outstanding is not None
        else None
    )
    return {
        "eps": eps,
        "gross_margin": safe_ratio(data.gross_profit, data.revenue),
        "operating_margin": safe_ratio(data.operating_profit, data.revenue),
        "net_margin": safe_ratio(data.net_income, data.revenue),
        "roe": safe_ratio(data.net_income, data.equity),
        "roa": safe_ratio(data.net_income, data.total_assets),
        "debt_to_equity": safe_ratio(data.total_liabilities, data.equity),
        "current_ratio": safe_ratio(data.current_assets, data.current_liabilities),
        "book_value_per_share": bvps,
        "market_cap": market_cap,
        "pe": safe_ratio(data.market_price, eps) if eps is not None and eps > 0 else None,
        "pb": safe_ratio(data.market_price, bvps) if bvps is not None and bvps > 0 else None,
        "dividend_yield": safe_ratio(data.dividend_per_share, data.market_price),
    }


def compare_periods(current: FundamentalSnapshot, previous: FundamentalSnapshot) -> dict[str, Optional[float]]:
    current_metrics = calculate_fundamental_metrics(current)
    previous_metrics = calculate_fundamental_metrics(previous)
    return {
        "revenue_growth": calculate_growth(current.revenue, previous.revenue),
        "net_income_growth": calculate_growth(current.net_income, previous.net_income),
        "eps_growth": calculate_growth(current_metrics["eps"], previous_metrics["eps"]),
    }
