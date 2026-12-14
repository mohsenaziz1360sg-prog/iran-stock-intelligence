import pytest

from iran_stock_intelligence.analysis.fundamentals import (
    FundamentalSnapshot, calculate_fundamental_metrics, calculate_growth, compare_periods,
)


def test_eps_and_margins():
    data = FundamentalSnapshot(revenue=1000, gross_profit=400, operating_profit=200,
                               net_income=100, shares_outstanding=20)
    result = calculate_fundamental_metrics(data)
    assert result["eps"] == 5
    assert result["gross_margin"] == 0.4
    assert result["operating_margin"] == 0.2
    assert result["net_margin"] == 0.1


def test_returns_leverage_liquidity_and_valuation():
    data = FundamentalSnapshot(net_income=200, equity=1000, total_assets=2000,
                               total_liabilities=600, current_assets=300,
                               current_liabilities=150, market_price=100,
                               shares_outstanding=100, dividend_per_share=5)
    result = calculate_fundamental_metrics(data)
    assert result["roe"] == 0.2
    assert result["roa"] == 0.1
    assert result["debt_to_equity"] == 0.6
    assert result["current_ratio"] == 2
    assert result["pe"] == 50
    assert result["pb"] == 10
    assert result["dividend_yield"] == 0.05
    assert result["market_cap"] == 10000


def test_zero_denominators_return_none():
    result = calculate_fundamental_metrics(FundamentalSnapshot(
        revenue=0, net_income=100, equity=0, total_assets=0, current_liabilities=0
    ))
    assert result["net_margin"] is None
    assert result["roe"] is None
    assert result["roa"] is None
    assert result["current_ratio"] is None


def test_negative_eps_has_no_pe():
    assert calculate_fundamental_metrics(FundamentalSnapshot(
        market_price=100, eps=-5
    ))["pe"] is None


def test_growth_and_period_comparison():
    assert calculate_growth(120, 100) == pytest.approx(0.2)
    assert calculate_growth(80, 100) == pytest.approx(-0.2)
    assert calculate_growth(100, 0) is None
    current = FundamentalSnapshot(revenue=1200, net_income=240, shares_outstanding=100)
    previous = FundamentalSnapshot(revenue=1000, net_income=200, shares_outstanding=100)
    result = compare_periods(current, previous)
    assert result["revenue_growth"] == pytest.approx(0.2)
    assert result["net_income_growth"] == pytest.approx(0.2)
    assert result["eps_growth"] == pytest.approx(0.2)


@pytest.mark.parametrize("kwargs", [
    {"shares_outstanding": 0}, {"market_price": -1}, {"revenue": float("nan")}
])
def test_invalid_snapshot_rejected(kwargs):
    with pytest.raises(ValueError):
        FundamentalSnapshot(**kwargs)
