"""TSETMC public JSON adapter.

The upstream API is undocumented and can change. Keep response handling isolated
here and validate observations before they enter the canonical data model.
"""

import asyncio
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from urllib.parse import quote

import httpx

from iran_stock_intelligence.data.models import DailyPrice
from iran_stock_intelligence.providers.base import MarketDataProvider, ProviderError


class TsetmcProvider(MarketDataProvider):
    """Read instrument search and daily price history from TSETMC's CDN API."""

    name = "tsetmc"
    DEFAULT_BASE_URL = "https://cdn.tsetmc.com/api"

    def __init__(
        self,
        client: httpx.AsyncClient | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 20.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._client = client or httpx.AsyncClient(
            timeout=timeout,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 Chrome/130.0 Safari/537.36"
                ),
                "Accept": "application/json, text/plain, */*",
                "Accept-Language": "fa-IR,fa;q=0.9,en-US;q=0.8,en;q=0.7",
                "Origin": "https://www.tsetmc.com",
                "Referer": "https://www.tsetmc.com/",
            },
        )
        self._owns_client = client is None

    async def aclose(self) -> None:
        """Close the internally managed HTTP client."""
        if self._owns_client:
            await self._client.aclose()

    async def _get_json(self, path: str) -> dict[str, Any]:
        url = f"{self._base_url}/{path.lstrip('/')}"
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                response = await self._client.get(url)
                response.raise_for_status()
                try:
                    payload = response.json()
                except ValueError as exc:
                    raise ProviderError(
                        "TSETMC returned non-JSON content; access may be blocked"
                    ) from exc
                if not isinstance(payload, dict):
                    raise ProviderError("TSETMC returned an unexpected JSON shape")
                return payload
            except (httpx.TimeoutException, httpx.NetworkError, httpx.HTTPStatusError) as exc:
                last_error = exc
                status = (
                    exc.response.status_code
                    if isinstance(exc, httpx.HTTPStatusError)
                    else None
                )
                if status is not None and status < 500 and status != 429:
                    break
                if attempt < 2:
                    await asyncio.sleep(0.5 * (2**attempt))
        raise ProviderError(f"TSETMC request failed for {path}: {last_error}") from last_error

    @staticmethod
    def _unwrap_list(payload: dict[str, Any], key: str) -> list[dict[str, Any]]:
        value = payload.get(key, [])
        if isinstance(value, dict):
            value = value.get(key, [])
        if not isinstance(value, list):
            raise ProviderError(f"Unexpected TSETMC response: '{key}' is not a list")
        return [row for row in value if isinstance(row, dict)]

    @staticmethod
    def _first_present(row: dict[str, Any], *keys: str) -> Any:
        for key in keys:
            if row.get(key) is not None:
                return row[key]
        raise ValueError(f"none of the expected fields are present: {', '.join(keys)}")

    async def search_instrument(self, symbol: str) -> dict[str, Any]:
        """Resolve a ticker to its TSETMC instrument code."""
        if not symbol.strip():
            raise ValueError("symbol must not be empty")
        query = quote(symbol.strip(), safe="")
        payload = await self._get_json(f"Instrument/GetInstrumentSearch/{query}")
        rows = self._unwrap_list(payload, "instrumentSearch")
        exact = [
            row for row in rows
            if str(row.get("lVal18AFC", "")).strip() == symbol.strip()
        ]
        candidates = exact or rows
        if not candidates:
            raise ProviderError(f"No TSETMC instrument found for symbol {symbol!r}")
        if len(candidates) > 1:
            raise ProviderError(
                f"Multiple TSETMC instruments matched {symbol!r}; "
                "resolve the instrument code explicitly"
            )
        return candidates[0]

    async def fetch_daily_prices(
        self,
        symbol: str,
        start_date: date,
        end_date: date,
    ) -> list[DailyPrice]:
        """Fetch daily OHLCV history. Values are denominated in rial (IRR)."""
        if start_date > end_date:
            raise ValueError("start_date must be on or before end_date")

        instrument = await self.search_instrument(symbol)
        instrument_code = instrument.get("insCode")
        if instrument_code is None:
            raise ProviderError("TSETMC instrument search result has no insCode")

        payload = await self._get_json(
            f"ClosingPrice/GetClosingPriceDailyList/{instrument_code}/0"
        )
        rows = self._unwrap_list(payload, "closingPriceDaily")
        observations: list[DailyPrice] = []
        for row in rows:
            try:
                raw_day = self._first_present(row, "dEven", "date")
                session_date = datetime.strptime(str(raw_day), "%Y%m%d").date()
                if not start_date <= session_date <= end_date:
                    continue

                # These are the canonical TSETMC CDN field names. Keep legacy
                # aliases last: some third-party wrappers use different labels.
                observations.append(
                    DailyPrice(
                        symbol=symbol,
                        session_date=session_date,
                        open=Decimal(str(self._first_present(
                            row, "priceFirst", "pFirst", "pf"
                        ))),
                        high=Decimal(str(self._first_present(
                            row, "priceMax", "pMax"
                        ))),
                        low=Decimal(str(self._first_present(
                            row, "priceMin", "pMin"
                        ))),
                        close=Decimal(str(self._first_present(
                            row, "pClosing", "pc"
                        ))),
                        volume=int(self._first_present(row, "qTotTran5J", "tvol")),
                        value=(
                            Decimal(str(row["qTotCap"]))
                            if row.get("qTotCap") is not None
                            else None
                        ),
                        price_unit="IRR",
                    )
                )
            except (TypeError, ValueError, ArithmeticError) as exc:
                raise ProviderError(
                    f"Invalid daily price row for {symbol!r} "
                    f"on {row.get('dEven', 'unknown date')}: {exc}; row={row!r}"
                ) from exc

        return sorted(observations, key=lambda item: item.session_date)
