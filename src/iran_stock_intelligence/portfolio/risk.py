"""Transparent portfolio return and risk calculations.

Inputs are aligned simple returns (not prices) for the same observation dates.
Weights are portfolio weights and must sum to one. No missing observations are
silently filled.
"""
from math import isfinite, sqrt
from typing import Optional


def _validate_returns(returns: list[float], name: str) -> None:
    if len(returns) < 2:
        raise ValueError(f"{name} requires at least two observations")
    if any(not isfinite(value) or value < -1 for value in returns):
        raise ValueError(f"{name} contains invalid simple returns")


def portfolio_returns(
    asset_returns: dict[str, list[float]],
    weights: dict[str, float],
) -> list[float]:
    """Calculate aligned portfolio simple returns for a constant-weight portfolio."""
    if not asset_returns or set(asset_returns) != set(weights):
        raise ValueError("asset return and weight symbols must match and be non-empty")
    if any(not isfinite(weight) for weight in weights.values()):
        raise ValueError("weights must be finite")
    if abs(sum(weights.values()) - 1.0) > 1e-8:
        raise ValueError("portfolio weights must sum to one")
    lengths = {len(values) for values in asset_returns.values()}
    if len(lengths) != 1:
        raise ValueError("asset return series must be aligned and have equal lengths")
    for symbol, values in asset_returns.items():
        _validate_returns(values, symbol)
    count = next(iter(lengths))
    return [
        sum(weights[symbol] * asset_returns[symbol][index] for symbol in asset_returns)
        for index in range(count)
    ]


def annualized_volatility(
    returns: list[float],
    *,
    periods_per_year: int = 252,
) -> float:
    """Annualize sample standard deviation of periodic simple returns."""
    _validate_returns(returns, "returns")
    if periods_per_year <= 0:
        raise ValueError("periods_per_year must be positive")
    mean = sum(returns) / len(returns)
    variance = sum((value - mean) ** 2 for value in returns) / (len(returns) - 1)
    return sqrt(variance) * sqrt(periods_per_year)


def sharpe_ratio(
    returns: list[float],
    *,
    risk_free_rate_per_period: float = 0.0,
    periods_per_year: int = 252,
) -> Optional[float]:
    """Annualized Sharpe ratio using a per-period risk-free rate."""
    _validate_returns(returns, "returns")
    if not isfinite(risk_free_rate_per_period):
        raise ValueError("risk_free_rate_per_period must be finite")
    if periods_per_year <= 0:
        raise ValueError("periods_per_year must be positive")
    excess = [value - risk_free_rate_per_period for value in returns]
    mean = sum(excess) / len(excess)
    variance = sum((value - mean) ** 2 for value in excess) / (len(excess) - 1)
    volatility = sqrt(variance)
    if volatility == 0:
        return None
    return mean / volatility * sqrt(periods_per_year)


def maximum_drawdown(returns: list[float]) -> float:
    """Return the largest peak-to-trough loss as a positive fraction."""
    if not returns:
        raise ValueError("returns cannot be empty")
    if any(not isfinite(value) or value < -1 for value in returns):
        raise ValueError("returns contain invalid simple returns")
    wealth = peak = 1.0
    worst = 0.0
    for value in returns:
        wealth *= 1 + value
        peak = max(peak, wealth)
        if peak > 0:
            worst = max(worst, 1 - wealth / peak)
    return worst


def cumulative_return(returns: list[float]) -> float:
    """Compound periodic simple returns."""
    if not returns:
        raise ValueError("returns cannot be empty")
    if any(not isfinite(value) or value < -1 for value in returns):
        raise ValueError("returns contain invalid simple returns")
    wealth = 1.0
    for value in returns:
        wealth *= 1 + value
    return wealth - 1
