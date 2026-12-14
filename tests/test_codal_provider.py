import httpx
import pytest

from iran_stock_intelligence.providers.codal import CodalProvider
from iran_stock_intelligence.providers.base import ProviderError


@pytest.mark.asyncio
async def test_codal_search_parses_json_response() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["Symbol"] == "فولاد"
        assert request.url.params["PageNumber"] == "1"
        return httpx.Response(
            200,
            json={
                "Page": 2,
                "Letters": [{
                    "Symbol": "فولاد",
                    "Title": "صورت‌های مالی میان‌دوره‌ای",
                    "TracingNo": 12345,
                    "LetterSerial": "opaque-serial",
                    "PublishDateTime": "2026/07/01",
                    "Period": 6,
                }],
            },
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = CodalProvider(client, min_interval_seconds=0)
    result = await provider.search_filings(" فولاد ")
    assert len(result) == 1
    assert result[0].tracing_no == "12345"
    assert result[0].letter_serial == "opaque-serial"
    await client.aclose()


@pytest.mark.asyncio
async def test_codal_search_parses_xml_response() -> None:
    xml = """<?xml version="1.0" encoding="utf-8"?>
    <ArrayOfCodalLetterHeaderDto>
      <CodalLetterHeaderDto>
        <Symbol>فولاد</Symbol>
        <Title>گزارش فعالیت</Title>
        <TracingNo>987</TracingNo>
        <LetterSerial>serial-2</LetterSerial>
        <Url>/Reports/Decision.aspx?LetterSerial=serial-2</Url>
      </CodalLetterHeaderDto>
    </ArrayOfCodalLetterHeaderDto>"""

    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=xml, headers={"content-type": "application/xml"})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = CodalProvider(client, min_interval_seconds=0)
    result = await provider.search_filings("فولاد")
    assert result[0].title == "گزارش فعالیت"
    assert result[0].url and "LetterSerial" in result[0].url
    await client.aclose()


@pytest.mark.asyncio
async def test_codal_search_rejects_empty_symbol_and_bad_title() -> None:
    client = httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json={"Letters": [{}]}))
    )
    provider = CodalProvider(client, min_interval_seconds=0)
    with pytest.raises(ValueError, match="symbol"):
        await provider.search_filings(" ")
    with pytest.raises(ProviderError, match="title"):
        await provider.search_filings("فولاد")
    await client.aclose()


@pytest.mark.asyncio
async def test_codal_search_rejects_negative_page_size() -> None:
    client = httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json={"Letters": []}))
    )
    provider = CodalProvider(client, min_interval_seconds=0)
    with pytest.raises(ValueError, match="page_size"):
        await provider.search_filings("فولاد", page_size=-1)
    await client.aclose()


@pytest.mark.asyncio
async def test_codal_excel_download_accepts_relative_codal_url() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "www.codal.ir"
        assert request.url.path == "/Reports/sample.xlsx"
        return httpx.Response(200, content=b"PK\\x03\\x04sample")

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = CodalProvider(client, min_interval_seconds=0)
    payload = await provider.download_excel("/Reports/sample.xlsx")
    assert payload.startswith(b"PK")
    await client.aclose()


@pytest.mark.asyncio
async def test_codal_excel_download_rejects_untrusted_host() -> None:
    client = httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, content=b"PKdata"))
    )
    provider = CodalProvider(client, min_interval_seconds=0)
    with pytest.raises(ValueError, match="approved Codal host"):
        await provider.download_excel("https://example.com/report.xlsx")
    await client.aclose()
