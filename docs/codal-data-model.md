# Codal data model and ingestion boundary

Codal is the official Iranian issuer-disclosure system. It publishes financial statements, monthly activity reports, meeting notices, and other issuer disclosures. Its search service and report pages do not provide a stable, documented public API contract; endpoints and response formats may change and access may be restricted by network location.

## Canonical filing model

Each filing is identified by its stable source reference (prefer Codal LetterSerial or an equivalent opaque identifier), not by its title. The model stores symbol, title, reporting-period length and end date, publication timestamp, audited/consolidated flags, correction status, source URL, and retrieval timestamp.

Corrections and audited re-publications are distinct filings. Preserve each published version; do not overwrite an earlier filing merely because it covers the same fiscal period.

## Statement rows

Rows are normalized into income statement, balance sheet, cash flow, equity changes, or other. Every row has a stable line key, source line code when available, Persian line label, decimal value, explicit unit, and period label.

**Units must remain explicit.** Codal amounts can be reported in rial, thousand rial, million rial, shares, or other units. Never infer a unit from numeric magnitude. Convert only in a separate, auditable transformation.

## Implemented provider boundary

`providers/codal.py` implements a throttled, retrying search client for the commonly observed Codal search endpoint. It can parse JSON and XML search responses and returns filing metadata, source URLs, and original response fields. It does **not** yet download and parse report workbooks or HTML into normalized statement rows.

`data/codal_models.py` and `data/codal_repository.py` validate and persist filings and normalized statement rows. `analysis/codal_fundamentals.py` maps explicit canonical line keys into fundamental metrics. The caller must provide an explicit line-key mapping when the source account labels have not been normalized. Missing values remain missing.

## Required next steps before production use

- Capture original response payloads and store them in `data/raw`.
- Confirm current endpoint parameters and response shape against live Codal responses from the deployment network.
- Download report HTML/Excel only after validating filing identity and source URL.
- Parse Persian/Jalali dates with dedicated tests; preserve original strings.
- Build a versioned account taxonomy for issuer-specific statement labels and units.
- Apply request throttling, retry-after handling, and provider health monitoring.
- Verify report units, audited/consolidated status, correction lineage, and publication timestamps.

## Source notes

- Official disclosure site: https://www.codal.ir
- Commonly observed search service: https://search.codal.ir/api/search/
- Endpoint behavior is not treated as an official API guarantee.
