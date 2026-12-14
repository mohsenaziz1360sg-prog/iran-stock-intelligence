# Iran Stock Intelligence

A research-oriented platform for Iranian capital-market data, analysis, valuation, and portfolio research.

## Current implementation

- Validated market-data contracts, normalization, quality checks, and SQLAlchemy persistence.
- TSETMC instrument search and daily OHLCV provider with response validation.
- Codal filing search provider with throttling, retries, JSON/XML parsing, and preserved source fields.
- Versioned Codal filing and financial-statement data contracts and persistence.
- Fundamental ratios, explicit Codal line-key mapping, quarterly TTM aggregation, and year-over-year comparisons.
- Scenario-based valuation, EV-to-equity bridge, and P/E sensitivity matrix.
- Portfolio return, annualized volatility, Sharpe ratio, cumulative return, and maximum drawdown calculations.
- Persian fundamental report renderer.

Codal XLSX files can now be downloaded from approved Codal hosts, parsed through an explicit row/column mapping, and persisted through an end-to-end ingestion service. A complete issuer-wide account taxonomy, automatic period-column detection, production validation against live filings, dashboard, portfolio optimization, and scheduled ingestion remain in progress. Search results are not financial-statement facts; the application must not invent missing values or infer monetary units.

## Architecture

The Python package lives under `src/iran_stock_intelligence`:

- `data`: canonical data contracts, normalization, and persistence.
- `providers`: TSETMC and Codal source adapters.
- `analysis`: fundamental ratios, Codal mapping, and period comparisons.
- `valuation`: valuation models and scenario analysis.
- `portfolio`: portfolio and risk analytics.
- `reporting`: research outputs.

## Development setup

Python 3.11 or newer is supported. A stable Python release with compatible binary wheels is recommended.

```powershell
py -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
pytest
```

## Data principles

- Store canonical dates as Gregorian ISO dates; retain original source date strings when needed.
- Never mix IRR (rial) and IRT (toman) values without explicit conversion.
- Keep source name, retrieval timestamp, and source reference with imported data.
- Keep raw source payloads separate from normalized datasets.
- Validate duplicate sessions, OHLC consistency, units, and non-negative volume.
- Backtests must avoid look-ahead bias and use only information publicly available at each historical point.

## Disclaimer

This project is a research and software tool, not an investment recommendation. Market data may be delayed, incomplete, or revised by its source.
