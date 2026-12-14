# Iran Stock Intelligence

A research-oriented platform for Iranian capital-market data, analysis, valuation, and portfolio research.

## Project goals

- Collect market and company data with traceable sources.
- Normalize Iranian and Latin digits and make rial/toman units explicit.
- Preserve raw inputs separately from normalized datasets.
- Analyze fundamentals, technical indicators, valuation scenarios, and portfolio risk.
- Produce reproducible research outputs with data-quality checks.

## Architecture

The Python package lives under `src/iran_stock_intelligence`:

- `data`: canonical data contracts, normalization, and quality checks.
- `providers`: interfaces for market-data sources.
- `analysis`: fundamental and technical analysis.
- `valuation`: valuation models and scenario analysis.
- `portfolio`: portfolio and risk analytics.
- `reporting`: research outputs.

## Development setup

Python 3.11 or newer is supported. A stable Python release with compatible binary wheels is recommended.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
pytest
```

## Data principles

- Store canonical dates as Gregorian ISO dates; retain the original source date separately when needed.
- Never mix IRR (rial) and IRT (toman) values without an explicit conversion.
- Keep source name, retrieval timestamp, and source reference with imported data.
- Do not overwrite raw source data with normalized values.
- Validate duplicate sessions, OHLC consistency, and non-negative volume.
- Backtests must avoid look-ahead bias and use only information available at each historical point.

## Current status

Core package scaffolding and the first market-data contracts are in place. Live provider integrations, persistence, analytics, and dashboard features are planned next.

## Disclaimer

This project is a research and software tool, not an investment recommendation. Market data may be delayed, incomplete, or revised by its source.
