"""Codal filing search client.

Codal's search service is undocumented and has returned both JSON and XML
representations in observed integrations. This client accepts both, preserves
the source fields, and does not claim that a search result contains parsed
financial-statement values.
"""
import asyncio
import json
from dataclasses import dataclass
from typing import Any

import httpx

from iran_stock_intelligence.providers.base import ProviderError


@dataclass(frozen=True)
class CodalSearchResult:
    """A filing search hit; raw_fields preserves provider-specific metadata."""

    symbol: str | None
    title: str
    tracing_no: str | None
    letter_serial: str | None
    publish_date_time: str | None
    period_end_to_date: str | None
    period: str | None
    url: str | None
    excel_url: str | None
    raw_fields: dict[str, Any]


class CodalProvider:
    """Search public issuer disclosures on Codal."""

    name = "codal"
    DEFAULT_BASE_URL = "https://search.codal.ir/api/search"

    def __init__(
        self,
        client: httpx.AsyncClient | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 25.0,
        min_interval_seconds: float = 2.2,
    ) -> None:
        if min_interval_seconds < 0:
            raise ValueError("min_interval_seconds cannot be negative")
        self._base_url = base_url.rstrip("/")
        self._min_interval = min_interval_seconds
        self._last_request = 0.0
        self._lock = asyncio.Lock()
        self._client = client or httpx.AsyncClient(
            timeout=timeout,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 Chrome/130.0 Safari/537.36"
                ),
                "Accept": "application/json, application/xml, text/xml, */*",
                "Accept-Language": "fa-IR,fa;q=0.9,en-US;q=0.8,en;q=0.7",
                "Referer": "https://www.codal.ir/",
            },
        )
        self._owns_client = client is None

    async def aclose(self) -> None:
        """Close the internally managed HTTP client."""
        if self._owns_client:
            await self._client.aclose()

    async def _request(self, params: dict[str, str]) -> httpx.Response:
        url = f"{self._base_url}/v2/q"
        async with self._lock:
            loop = asyncio.get_running_loop()
            delay = self._min_interval - (loop.time() - self._last_request)
            if delay > 0:
                await asyncio.sleep(delay)
            self._last_request = loop.time()
            last_error: Exception | None = None
            for attempt in range(3):
                try:
                    response = await self._client.get(url, params=params)
                    if response.status_code == 429 or response.status_code >= 500:
                        if attempt < 2:
                            retry_after = response.headers.get("Retry-After")
                            wait = min(float(retry_after), 60.0) if retry_after and retry_after.isdigit() else 2 ** (attempt + 1)
                            await asyncio.sleep(wait)
                            continue
                    response.raise_for_status()
                    return response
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
                        await asyncio.sleep(2 ** (attempt + 1))
            raise ProviderError(f"Codal search request failed: {last_error}") from last_error

    @staticmethod
    def _local_name(tag: str) -> str:
        return tag.rsplit("}", 1)[-1].split(":")[-1]

    @classmethod
    def _parse_xml(cls, content: str) -> tuple[list[dict[str, Any]], int | None]:
        import xml.etree.ElementTree as ET

        try:
            root = ET.fromstring(content)
        except ET.ParseError as exc:
            raise ProviderError("Codal returned malformed XML") from exc
        rows: list[dict[str, Any]] = []
        for element in root.iter():
            if cls._local_name(element.tag).lower() in {
                "codalletterheaderdto", "letter", "letterdto"
            }:
                row = {
                    cls._local_name(child.tag): (child.text or "").strip()
                    for child in element
                }
                if row:
                    rows.append(row)
        page_value = next(
            (
                (node.text or "").strip()
                for node in root.iter()
                if cls._local_name(node.tag).lower() == "page"
                and (node.text or "").strip().isdigit()
            ),
            None,
        )
        return rows, int(page_value) if page_value else None

    @classmethod
    def _extract_rows(cls, response: httpx.Response) -> tuple[list[dict[str, Any]], int | None]:
        content_type = response.headers.get("content-type", "").lower()
        body = response.text.lstrip("\ufeff \t\r\n")
        if "json" in content_type or body.startswith("{") or body.startswith("["):
            try:
                payload = response.json()
            except (ValueError, json.JSONDecodeError) as exc:
                raise ProviderError("Codal returned malformed JSON") from exc
            if isinstance(payload, list):
                return [row for row in payload if isinstance(row, dict)], None
            if not isinstance(payload, dict):
                raise ProviderError("Codal returned an unsupported JSON response")
            rows = payload.get("Letters", payload.get("letters", []))
            if not isinstance(rows, list):
                raise ProviderError("Codal JSON response has no Letters list")
            page = payload.get("Page", payload.get("page"))
            return [row for row in rows if isinstance(row, dict)], int(page) if str(page or "").isdigit() else None
        return cls._parse_xml(body)

    @staticmethod
    def _pick(row: dict[str, Any], *names: str) -> str | None:
        lowered = {str(key).lower(): value for key, value in row.items()}
        for name in names:
            value = lowered.get(name.lower())
            if value is not None and str(value).strip():
                return str(value).strip()
        return None

    @classmethod
    def _to_result(cls, row: dict[str, Any], requested_symbol: str) -> CodalSearchResult:
        title = cls._pick(row, "Title", "title")
        if not title:
            raise ProviderError("Codal filing result is missing its title")
        return CodalSearchResult(
            symbol=cls._pick(row, "Symbol", "symbol") or requested_symbol,
            title=title,
            tracing_no=cls._pick(row, "TracingNo", "tracingNo"),
            letter_serial=cls._pick(row, "LetterSerial", "letterSerial"),
            publish_date_time=cls._pick(row, "PublishDateTime", "publishDateTime"),
            period_end_to_date=cls._pick(row, "PeriodEndToDate", "periodEndToDate"),
            period=cls._pick(row, "Period", "period"),
            url=cls._pick(row, "Url", "url"),
            excel_url=cls._pick(row, "ExcelUrl", "excelUrl"),
            raw_fields=dict(row),
        )

    async def download_excel(self, excel_url: str, *, max_bytes: int = 25_000_000) -> bytes:
        """Download a Codal XLSX with host validation, throttling, and a size limit."""
        from urllib.parse import urljoin, urlparse

        target = urljoin("https://www.codal.ir/", excel_url)
        parsed = urlparse(target)
        allowed_hosts = {"codal.ir", "www.codal.ir", "search.codal.ir"}
        if parsed.scheme != "https" or parsed.hostname not in allowed_hosts:
            raise ValueError("Excel URL must use HTTPS on an approved Codal host")
        if max_bytes <= 0:
            raise ValueError("max_bytes must be positive")
        async with self._lock:
            loop = asyncio.get_running_loop()
            delay = self._min_interval - (loop.time() - self._last_request)
            if delay > 0:
                await asyncio.sleep(delay)
            self._last_request = loop.time()
            last_error: Exception | None = None
            for attempt in range(3):
                try:
                    response = await self._client.get(target, follow_redirects=False)
                    if response.is_redirect:
                        raise ProviderError(
                            "Codal Excel endpoint redirected; refusing an unvalidated redirect"
                        )
                    if response.status_code == 429 or response.status_code >= 500:
                        if attempt < 2:
                            retry_after = response.headers.get("Retry-After", "")
                            wait = (
                                min(float(retry_after), 60.0)
                                if retry_after.isdigit()
                                else 2 ** (attempt + 1)
                            )
                            await asyncio.sleep(wait)
                            continue
                    response.raise_for_status()
                    payload = response.content
                    if len(payload) > max_bytes:
                        raise ProviderError(
                            "Codal Excel file exceeds the configured size limit"
                        )
                    if not payload.startswith(b"PK"):
                        raise ProviderError("Codal Excel response is not an XLSX workbook")
                    return payload
                except ProviderError:
                    raise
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
                        await asyncio.sleep(2 ** (attempt + 1))
            raise ProviderError(f"Codal Excel download failed: {last_error}") from last_error

    async def search_filings(
        self,
        symbol: str,
        *,
        page: int = 1,
        letter_type: int | None = None,
        category: int | None = None,
        page_size: int | None = None,
    ) -> list[CodalSearchResult]:
        """Search filings for a ticker. Page size is not sent as Codal Length."""
        normalized = symbol.strip()
        if not normalized:
            raise ValueError("symbol must not be empty")
        if page < 1:
            raise ValueError("page must be >= 1")
        if page_size is not None and page_size < 0:
            raise ValueError("page_size cannot be negative")
        params = {
            "Symbol": normalized,
            "PageNumber": str(page),
            "search": "true",
        }
        if letter_type is not None:
            params["LetterType"] = str(letter_type)
        if category is not None:
            params["Category"] = str(category)
        response = await self._request(params)
        rows, _ = self._extract_rows(response)
        results = [self._to_result(row, normalized) for row in rows]
        return results[:page_size] if page_size is not None and page_size >= 0 else results
