import pytest

from iran_stock_intelligence.portfolio.risk import (
    annualized_volatility,
    cumulative_return,
    maximum_drawdown,
    portfolio_returns,
    sharpe_ratio,
)


def test_portfolio_returns_respect_weights() -> None:
    result = portfolio_returns(
        {"A": [0.10, -0.10], "B": [0.0, 0.05]},
        {"A": 0.5, "B": 0.5},
    )
    assert result == pytest.approx([0.05, -0.025])


def test_portfolio_rejects_misaligned_data_and_bad_weights() -> None:
    with pytest.raises(ValueError, match="aligned"):
        portfolio_returns({"A": [0.1, 0.2], "B": [0.1]}, {"A": 0.5, "B": 0.5})
    with pytest.raises(ValueError, match="sum to one"):
        portfolio_returns({"A": [0.1, 0.2]}, {"A": 0.8})


def test_annualized_volatility_and_sharpe_are_finite() -> None:
    returns = [0.01, -0.005, 0.02, 0.0]
    assert annualized_volatility(returns) > 0
    assert sharpe_ratio(returns, periods_per_year=4) is not None


def test_sharpe_is_none_for_zero_volatility() -> None:
    assert sharpe_ratio([0.01, 0.01, 0.01]) is None


def test_drawdown_and_compounding() -> None:
    returns = [0.10, -0.20, 0.05]
    assert maximum_drawdown(returns) == pytest.approx(0.20)
    assert cumulative_return(returns) == pytest.approx(1.1 * 0.8 * 1.05 - 1)


def test_risk_functions_reject_invalid_returns() -> None:
    with pytest.raises(ValueError, match="invalid"):
        annualized_volatility([0.1, -1.1])
