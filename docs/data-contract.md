# Market data contract

## Canonical conventions

- Instrument symbols are stored exactly as provided by the source after trimming whitespace. Do not assume symbols are globally unique across every venue; use ISIN where available.
- Session dates use Python `date` values representing Gregorian calendar dates. If a provider supplies Jalali dates, preserve the original string in raw storage and convert through a separately tested calendar adapter before creating canonical records.
- Prices and monetary values use `Decimal`, never binary floating-point arithmetic.
- Every price record declares `IRR` (rial) or `IRT` (toman). Conversion is an explicit operation, not an implicit normalization.
- Volume is a non-negative integer.
- Retrieval timestamps must include a timezone.
- Raw provider payloads should be retained unchanged in `data/raw`; normalized records belong in `data/processed`.

## Quality controls

The first validation layer checks OHLC consistency, non-negative volume, duplicate sessions, ordering, symbol consistency, and currency-unit consistency. A failed check must be reported; it must not silently rewrite source observations.

## Provenance

Every imported batch should record a source name, retrieval timestamp, and (where available) a URL, provider identifier, or source request reference. Provider integrations must document rate limits, licensing, delays, and known gaps before production use.

## Backtesting safety

Historical simulations must align each signal with the timestamp when its underlying information became publicly available. Financial statement publication dates and later revisions must not be backdated to the reporting period. Corporate actions and adjusted-price methodology must be documented.
