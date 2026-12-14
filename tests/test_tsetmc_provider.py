from datetime import date
from decimal import Decimal
from urllib.parse import unquote

import httpx
import pytest

from iran_stock_intelligence.providers.base import ProviderError
from iran_stock_intelligence.providers.tsetmc import TsetmcProvider


@pytest.mark.asyncio
async def test_fetch_daily_prices_resolves_symbol_and_normalizes_rows() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        path = unquote(request.url.path)
        if path.endswith("/Instrument/GetInstrumentSearch/فولاد"):
            return httpx.Response(
                200,
                json={
                    "instrumentSearch": [
                        {"insCode": "123456789", "lVal18AFC": "فولاد", "lVal30": "فولاد مبارکه"}
                    ]
                },
            )
        if path.endswith("/ClosingPrice/GetClosingPriceDailyList/123456789/0"):
            return httpx.Response(
                200,
                json={
                    "closingPriceDaily": [
                        {
                            "dEven": 20261201,
                            "priceFirst": 1000,
                            "priceMax": 1100,
                            "priceMin": 950,
                            "pClosing": 1050,
                            "qTotTran5J": 25000,
                            "qTotCap": 26000000,
                        }
                    ]
                },
            )
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        provider = TsetmcProvider(client=client)
        prices = await provider.fetch_daily_prices(
            "فولاد", date(2026, 12, 1), date(2026, 12, 2)
        )

    assert len(prices) == 1
    assert prices[0].open == Decimal("1000")
    assert prices[0].high == Decimal("1100")
    assert prices[0].low == Decimal("950")
    assert prices[0].close == Decimal("1050")
    assert prices[0].volume == 25000
    assert prices[0].price_unit == "IRR"


@pytest.mark.asyncio
async def test_canonical_tsetmc_fields_take_precedence_over_legacy_aliases() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        path = unquote(request.url.path)
        if path.endswith("/Instrument/GetInstrumentSearch/فولاد"):
            return httpx.Response(
                200,
                json={"instrumentSearch": [{"insCode": "123", "lVal18AFC": "فولاد"}]},
            )
        if path.endswith("/ClosingPrice/GetClosingPriceDailyList/123/0"):
            return httpx.Response(
                200,
                json={
                    "closingPriceDaily": [
                        {
                            "dEven": 20261201,
                            "priceFirst": 1000,
                            "priceMax": 1100,
                            "priceMin": 950,
                            "pClosing": 1050,
                            "pFirst": 1,
                            "pMax": 2,
                            "pMin": 9999,
                            "qTotTran5J": 25000,
                        }
                    ]
                },
            )
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        provider = TsetmcProvider(client=client)
        prices = await provider.fetch_daily_prices(
            "فولاد", date(2026, 12, 1), date(2026, 12, 1)
        )

    assert prices[0].open == Decimal("1000")
    assert prices[0].high == Decimal("1100")
    assert prices[0].low == Decimal("950")


@pytest.mark.asyncio
async def test_search_rejects_ambiguous_symbol() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "instrumentSearch": [
                    {"insCode": "1", "lVal18AFC": "نماد"},
                    {"insCode": "2", "lVal18AFC": "نماد"},
                ]
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        provider = TsetmcProvider(client=client)
        with pytest.raises(ProviderError, match="Multiple TSETMC instruments"):
            await provider.search_instrument("نماد")
