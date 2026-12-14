# Codal data model and ingestion boundary

Codal is the official Iranian issuer-disclosure system. It publishes financial statements, monthly activity reports, meeting notices, and other issuer disclosures. There is no documented, stable public API contract; community-maintained integrations use the website search service and report pages, which may change and may be geo-restricted.

## Canonical filing model

Each filing is identified by its stable source reference (prefer the Codal LetterSerial or equivalent opaque identifier), not by its title. The model stores symbol, title, reporting-period length and end date, publication timestamp, audited/consolidated flags, correction status, source URL, and retrieval timestamp.

Corrections and audited re-publications are distinct filings. Do not overwrite an earlier filing merely because it covers the same fiscal period. The source reference preserves each published version.

## Statement rows

Rows are normalized into one of the statement types: income statement, balance sheet, cash flow, equity changes, or other. Every row has a stable line key, source line code when available, Persian line label, decimal value, explicit unit, and period label.

**Units must remain explicit.** Codal amounts can be reported in rial, thousand rial, million rial, shares, or other units. Never infer a unit from numeric magnitude. Convert only in a separate, auditable transformation.

## Current implementation boundary

This commit adds validated data contracts, SQLAlchemy persistence, and mocked tests. It does not claim to fetch live Codal pages yet. The live adapter is deliberately separate because the public search endpoint and report HTML are undocumented and can change. A later adapter must preserve the original source payload, throttle requests, handle Persian/Jalali dates, and run from a network location that can reach Codal.

## Source notes

- Official disclosure site: https://www.codal.ir
- Commonly observed search service: https://search.codal.ir/api/search/
- Public community implementation notes describe endpoint behavior, but are not an official API specification.
