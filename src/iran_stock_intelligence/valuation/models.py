"""Transparent valuation building blocks; outputs use the input currency/share units."""
from dataclasses import dataclass
from math import isfinite
from typing import Optional


def _positive(name: str, value: float) -> None:
    if not isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and positive")


def value_by_pe(eps: float, target_pe: float) -> float:
    """Value per share from normalized forward EPS and a justified target P/E."""
    if not isfinite(eps):
        raise ValueError("eps must be finite")
    _positive("target_pe", target_pe)
    return eps * target_pe


def value_by_pb(book_value_per_share: float, target_pb: float) -> float:
    if not isfinite(book_value_per_share) or book_value_per_share < 0:
        raise ValueError("book_value_per_share must be finite and non-negative")
    _positive("target_pb", target_pb)
    return book_value_per_share * target_pb


def gordon_growth_value(next_dividend: float, cost_of_equity: float, perpetual_growth: float) -> float:
    """Gordon DDM: D1 / (Ke - g); requires Ke > g."""
    if not isfinite(next_dividend) or next_dividend < 0:
        raise ValueError("next_dividend must be finite and non-negative")
    if not isfinite(cost_of_equity) or not isfinite(perpetual_growth):
        raise ValueError("rates must be finite")
    if cost_of_equity <= perpetual_growth:
        raise ValueError("cost_of_equity must exceed perpetual_growth")
    return next_dividend / (cost_of_equity - perpetual_growth)


def discounted_cash_flow_value(
    cash_flows: list[float],
    discount_rate: float,
    terminal_growth: float = 0.0,
    terminal_cash_flow: Optional[float] = None,
) -> float:
    """Present value of annual cash flows plus Gordon terminal value.

    cash_flows are end-of-year flows. terminal_cash_flow defaults to the last
    explicit cash flow grown by terminal_growth. This is an enterprise/equity
    value only when the supplied cash-flow definition matches that claim.
    """
    if not cash_flows:
        raise ValueError("cash_flows cannot be empty")
    if not isfinite(discount_rate) or not isfinite(terminal_growth):
        raise ValueError("rates must be finite")
    if discount_rate <= terminal_growth or discount_rate <= -1:
        raise ValueError("discount_rate must exceed terminal_growth and -100%")
    if any(not isfinite(cf) for cf in cash_flows):
        raise ValueError("cash flows must be finite")
    terminal_base = cash_flows[-1] if terminal_cash_flow is None else terminal_cash_flow
    if not isfinite(terminal_base):
        raise ValueError("terminal_cash_flow must be finite")
    terminal_value = terminal_base * (1 + terminal_growth) / (discount_rate - terminal_growth)
    periods = len(cash_flows)
    pv_explicit = sum(cf / (1 + discount_rate) ** year for year, cf in enumerate(cash_flows, 1))
    pv_terminal = terminal_value / (1 + discount_rate) ** periods
    return pv_explicit + pv_terminal


@dataclass(frozen=True)
class ValuationScenario:
    name: str
    eps: float
    target_pe: float
    discount_rate: float
    terminal_growth: float

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("scenario name cannot be empty")
        if not isfinite(self.eps):
            raise ValueError("eps must be finite")
        _positive("target_pe", self.target_pe)
        if not isfinite(self.discount_rate) or not isfinite(self.terminal_growth):
            raise ValueError("rates must be finite")
        if self.discount_rate <= self.terminal_growth:
            raise ValueError("discount_rate must exceed terminal_growth")

    @property
    def target_price(self) -> float:
        return value_by_pe(self.eps, self.target_pe)


def margin_of_safety(fair_value: float, market_price: float) -> Optional[float]:
    """Return (fair value / market price) - 1; None when market price is zero."""
    if not isfinite(fair_value) or not isfinite(market_price) or market_price < 0:
        raise ValueError("prices must be finite and market_price non-negative")
    if market_price == 0:
        return None
    return fair_value / market_price - 1


def enterprise_to_equity_value(
    enterprise_value: float,
    total_debt: float,
    cash_and_equivalents: float,
) -> float:
    """Bridge enterprise value to equity value: EV - debt + cash.

    All inputs must share one currency unit and refer to the same valuation date.
    """
    values = (enterprise_value, total_debt, cash_and_equivalents)
    if any(not isfinite(value) for value in values):
        raise ValueError("enterprise value, debt, and cash must be finite")
    if total_debt < 0 or cash_and_equivalents < 0:
        raise ValueError("debt and cash cannot be negative")
    return enterprise_value - total_debt + cash_and_equivalents


def equity_value_per_share(
    equity_value: float,
    shares_outstanding: float,
) -> float:
    """Convert equity value into per-share value using matching share units."""
    if not isfinite(equity_value):
        raise ValueError("equity_value must be finite")
    _positive("shares_outstanding", shares_outstanding)
    return equity_value / shares_outstanding


def pe_sensitivity(
    eps_scenarios: dict[str, float],
    target_multiples: list[float],
) -> dict[str, dict[float, float]]:
    """Create an EPS x P/E target-price matrix without hiding assumptions."""
    if not eps_scenarios:
        raise ValueError("eps_scenarios cannot be empty")
    if not target_multiples:
        raise ValueError("target_multiples cannot be empty")
    if any(not name.strip() for name in eps_scenarios):
        raise ValueError("scenario names cannot be empty")
    return {
        name: {multiple: value_by_pe(eps, multiple) for multiple in target_multiples}
        for name, eps in eps_scenarios.items()
    }
