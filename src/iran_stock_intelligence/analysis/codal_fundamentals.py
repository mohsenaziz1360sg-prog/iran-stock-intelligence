"""Explicit adapter from normalized Codal statement rows to fundamental metrics inputs.

No account names are guessed from Persian labels. Callers may provide a line-key
mapping for their extraction schema. Monetary values remain in the batch's
declared source unit; shares_outstanding must use a compatible share scale.
"""
from collections.abc import Mapping
from decimal import Decimal

from iran_stock_intelligence.analysis.fundamentals import FundamentalSnapshot
from iran_stock_intelligence.data.codal_models import CodalStatementBatch

_DEFAULT_LINE_KEYS = {
    "revenue": "revenue",
    "gross_profit": "gross_profit",
    "operating_profit": "operating_profit",
    "net_income": "net_income",
    "total_assets": "total_assets",
    "equity": "equity",
    "total_liabilities": "total_liabilities",
    "current_assets": "current_assets",
    "current_liabilities": "current_liabilities",
}


def codal_batch_to_fundamental_snapshot(
    batch: CodalStatementBatch,
    *,
    shares_outstanding: float | None = None,
    market_price: float | None = None,
    dividend_per_share: float | None = None,
    line_keys: Mapping[str, str] | None = None,
) -> FundamentalSnapshot:
    """Map canonical Codal line keys into a snapshot for ratio calculations.

    The default keys are deliberately exact and configurable. Missing rows stay
    None; the adapter never substitutes zero or infers share count, EPS, or price.
    Values are converted from Decimal to float only at the existing analytics
    boundary, whose public contract currently uses float.
    """
    keys = dict(_DEFAULT_LINE_KEYS)
    if line_keys is not None:
        unknown = set(line_keys) - set(keys)
        if unknown:
            raise ValueError(f"unsupported fundamental fields: {sorted(unknown)}")
        keys.update(line_keys)

    values: dict[str, float | None] = {field: None for field in keys}
    for line in batch.lines:
        for field, expected_key in keys.items():
            if line.line_key == expected_key and line.value is not None:
                values[field] = float(line.value)
                break

    return FundamentalSnapshot(
        **values,
        shares_outstanding=shares_outstanding,
        market_price=market_price,
        dividend_per_share=dividend_per_share,
    )
