# Ingestion milestone

README-2.md is the design specification. This implements its HTML collection,
ordered extraction and candidate chunk contracts for American and Delta only.
No model or database is needed. Offline/HTTP extraction needs no browser; the notebook defaults to Selenium Chrome. README.md is legacy context.

## Install and run

From the checkout root, using Python 3.11 or newer:

```bash
python -m pip install -e '.[dev,browser]'
python scripts/ingest.py --offline-root data_raw
python scripts/ingest.py --offline-root data_raw --categories CARRY_ON
python scripts/ingest.py --airlines american delta --categories CARRY_ON --backend selenium
python -m pytest -q
```

The first two commands process local development files. The third is a network run:
only sources with a completed `permission_review: approved` in
`configs/sources.yaml` are fetched. All initial permissions are pending; do not
change them without actual review. Interactive third-party tools are link-only.
There is no automatic crawling or access-control bypass. Select Selenium explicitly
with `--backend selenium` (the notebook selects it by default), or keep the HTTP
CLI default. Install Chrome and allow Selenium Manager to resolve a compatible
driver, or configure a compatible chromedriver on PATH. `--headless` is available
for machines without a display. Each page gets a Chrome session that is closed in
`finally`, including on failure. Waits check document readiness and nonempty main
content; CAPTCHA/access-denied pages are reported as blocked.

HTTP redirects are checked before following them. Selenium follows redirects and
loads subresources inside Chrome: final document URLs are checked against approved
sources before saving, but this is not browser network isolation. Browser snapshots
are UTF-8 rendered DOM; main-document HTTP status, ETag and Last-Modified remain
unknown. HTTPS verification stays enabled.

The notebook uses the same pipeline, defaults to Selenium with both airlines and all registered
categories, and needs no source URL edits. Set `OFFLINE_ROOT` to replay local snapshots. CLI filters are optional. Exit code 1
means at least one selected source is missing, blocked, failed or permission-pending;
inspect the report. `needs_review` means extraction succeeded, not ingestion approval.

## Registry and provenance

`airline_sources.json` remains the full candidate inventory; other airlines are
ignored. `configs/sources.yaml` is a deduplicated, curated selection tied to inventory
keys, categories and URLs, with review state. IDs include a URL hash so multiple
pages in one category cannot overwrite each other. Registry loading checks identity
against the inventory. To generate a new registry at a *new path*:

```bash
python scripts/ingest.py --init-registry --sources /tmp/source-candidates.yaml
```

Compare and merge inventory updates explicitly, preserving review decisions. The
command refuses to overwrite an existing registry. Candidate categories are not
proof that every section on the page concerns that topic. `DELAYED` is split into
baggage versus flight disruption from the registered URL and still requires review.

Offline files resolve by source ID (`<offline-root>/<source_id>`) or by an
unambiguous legacy `<inventory_key>/<CATEGORY>.html`. A category with multiple URLs
cannot be safely assigned one legacy file. Offline extraction never implies source
permission, known download time, HTTP status or freshness. Existing legacy files
are preserved. Do not import additional third-party snapshots without permission.

## Output contracts

- `data/raw/<source_id>/<sha256>.html`: immutable bytes; old versions are retained.
- `data/extracted/<source_id>/<sha256>.json`: Pydantic-validated `Document`, including
  parser version, ordered blocks, heading paths, raw-DOM CSS locations, anchors,
  absolute links, table captions and cells with header/rowspan/colspan attributes.
- The adjacent `.md` is a readable preview; structured JSON is authoritative.
- `data/reports/<run_id>/ingest.json`: one outcome per selected source, fetch metadata,
  known timestamps, failure reason, snapshot hash/path, coverage by airline/topic/
  jurisdiction/status, chunk counts and limitations. Offline check time is not fetch time.
- `data/reports/<run_id>/candidates.jsonl`: validated README-2 chunk records, one JSON
  object per line. IDs include source, full snapshot hash, section and chunk order.
- `data/reports/<run_id>/approved.jsonl`: empty until a separate reviewed approval
  workflow is implemented. Never feed candidate chunks directly into the index.

Unknown scope, fares, routes, dates and carriers remain null/empty; HTML has no PDF
page numbers. Chunk text is grouped by heading section, retaining entire tables.
Large sections are flagged rather than truncated; token-aware rule splitting is a
later review/refinement step. Initially, all other sections on the same page are
conservative required context. Cross-page context and applicability require human
review; an empty applicability list does not mean unrestricted. Numeric tables
always require visual review. Automatic checks do not approve policy semantics.

Repeated raw bytes reuse the immutable snapshot; extraction is deliberately rerun
against the current parser and candidate metadata. Run-scoped reports prevent a
failed rerun from presenting old chunks as current. Permission and content approval
are distinct; no auto-approval is provided by this milestone.

## Validation limits

Tests cover both selector families with original synthetic HTML and the saved
American carry-on snapshot. No Delta snapshot exists in the checkout. A permitted
Delta snapshot and manual table/context review remain necessary to validate the
actual Delta layout. HTTP 200 alone does not prove policy content was extracted.
PDF/OCR, approval tooling, indexing and RAG are later milestones;
unsupported content is reported rather than treated as extracted evidence.

Selenium integration has been reviewed statically only; no browser, notebook or test runs were performed for this change, as requested.
