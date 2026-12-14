import pytest

from iran_stock_intelligence.valuation import (
    ValuationScenario, discounted_cash_flow_value, gordon_growth_value,
    margin_of_safety, value_by_pb, value_by_pe,
    enterprise_to_equity_value, equity_value_per_share, pe_sensitivity,
)


def test_relative_valuation():
    assert value_by_pe(12, 8) == 96
    assert value_by_pb(50, 1.5) == 75
    assert value_by_pe(-2, 8) == -16


def test_gordon_growth():
    assert gordon_growth_value(10, 0.20, 0.10) == pytest.approx(100)


def test_dcf_explicit_cash_flows_and_terminal_value():
    result = discounted_cash_flow_value([10, 12], 0.10, 0.02)
    expected = 10 / 1.1 + 12 / 1.1**2 + (12 * 1.02 / 0.08) / 1.1**2
    assert result == pytest.approx(expected)


def test_margin_of_safety():
    assert margin_of_safety(120, 100) == pytest.approx(0.2)
    assert margin_of_safety(120, 0) is None


def test_scenario_target_price():
    scenario = ValuationScenario("base", eps=15, target_pe=7,
                                 discount_rate=0.30, terminal_growth=0.20)
    assert scenario.target_price == 105


def test_invalid_valuation_assumptions():
    with pytest.raises(ValueError):
        gordon_growth_value(10, 0.08, 0.08)
    with pytest.raises(ValueError):
        discounted_cash_flow_value([], 0.2)
    with pytest.raises(ValueError):
        ValuationScenario("bad", 10, 5, 0.1, 0.1)


def test_enterprise_to_equity_bridge_and_per_share_value():
    equity = enterprise_to_equity_value(1_000, 250, 100)
    assert equity == 850
    assert equity_value_per_share(equity, 100) == 8.5


def test_pe_sensitivity_matrix_keeps_scenario_assumptions_visible():
    matrix = pe_sensitivity({"bear": 10, "base": 15, "bull": 20}, [5, 6, 7])
    assert matrix["bear"][5] == 50
    assert matrix["base"][6] == 90
    assert matrix["bull"][7] == 140


def test_equity_value_bridge_rejects_negative_cash():
    with pytest.raises(ValueError, match="cannot be negative"):
        enterprise_to_equity_value(100, 10, -1)
