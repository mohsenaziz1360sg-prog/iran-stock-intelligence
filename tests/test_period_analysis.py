from datetime import date

import pytest

from iran_stock_intelligence.analysis.fundamentals import FundamentalSnapshot
from iran_stock_intelligence.analysis.period_analysis import (
    DatedFundamental,
    trailing_twelve_months,
    year_over_year_growth,
)


def dated(month: int, revenue: float, *, year: int = 2026) -> DatedFundamental:
    end_days = {3: 31, 6: 30, 9: 30, 12: 31}
    end_month = month
    end = date(year, end_month, end_days[month])
    published = date(year, end_month + 1, 15) if month < 12 else date(year + 1, 1, 15)
    return DatedFundamental(
        period_end=end,
        published_at=published,
        period_months=3,
        snapshot=FundamentalSnapshot(
            revenue=revenue,
            gross_profit=revenue * 0.3,
            operating_profit=revenue * 0.2,
            net_income=revenue * 0.1,
            total_assets=1000 + revenue,
            equity=500,
            eps=revenue / 100,
        ),
    )


def test_ttm_sums_flows_and_uses_latest_balance_sheet() -> None:
    result = trailing_twelve_months([
        dated(3, 100), dated(6, 120), dated(9, 130), dated(12, 150)
    ])
    assert result["revenue"] == 500
    assert result["net_income"] == 50
    assert result["total_assets"] == 1150
    assert result["eps"] == 5


def test_ttm_does_not_fill_missing_quarter() -> None:
    quarters = [dated(3, 100), dated(6, 120), dated(9, 130), dated(12, 150)]
    last = quarters[-1]
    quarters[-1] = DatedFundamental(
        period_end=last.period_end,
        published_at=last.published_at,
        period_months=3,
        snapshot=FundamentalSnapshot(revenue=150, net_income=None),
    )
    result = trailing_twelve_months(quarters)
    assert result["net_income"] is None


def test_ttm_rejects_non_quarterly_periods() -> None:
    item = dated(3, 100)
    with pytest.raises(ValueError, match="four quarterly"):
        trailing_twelve_months([item])


def test_yoy_requires_same_period_length_and_one_year_gap() -> None:
    prior = DatedFundamental(
        period_end=date(2025, 3, 31),
        published_at=date(2025, 4, 15),
        period_months=3,
        snapshot=FundamentalSnapshot(revenue=80),
    )
    current = dated(3, 100)
    assert year_over_year_growth(current, prior)["revenue_yoy"] == pytest.approx(0.25)


def test_ttm_converts_cumulative_ytd_statement_values() -> None:
    from datetime import date

    from iran_stock_intelligence.analysis.fundamentals import FundamentalSnapshot
    from iran_stock_intelligence.analysis.period_analysis import DatedFundamental

    dates = [date(2026, 3, 31), date(2026, 6, 30), date(2026, 9, 30), date(2026, 12, 31)]
    published = [date(2026, 4, 15), date(2026, 7, 15), date(2026, 10, 15), date(2027, 1, 15)]
    cumulative = [100, 230, 390, 600]
    periods = [
        DatedFundamental(
            period_end=end,
            published_at=pub,
            period_months=(dates.index(end) + 1) * 3,
            flow_basis="cumulative_ytd",
            snapshot=FundamentalSnapshot(revenue=value, net_income=value / 10, eps=value / 100),
        )
        for end, pub, value in zip(dates, published, cumulative)
    ]
    result = trailing_twelve_months(periods)
    assert result["revenue"] == 600
    assert result["net_income"] == 60
    assert result["eps"] == 6


def test_ttm_rejects_mixed_flow_bases() -> None:
    periods = [dated(3, 100), dated(6, 120), dated(9, 130), dated(12, 150)]
    last = periods[-1]
    periods[-1] = DatedFundamental(
        period_end=last.period_end,
        published_at=last.published_at,
        period_months=3,
        flow_basis="cumulative_ytd",
        snapshot=last.snapshot,
    )
    with pytest.raises(ValueError, match="cannot be mixed"):
        trailing_twelve_months(periods)
