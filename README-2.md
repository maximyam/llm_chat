# llm_chat: Airline Policy Assistant

A local retrieval-augmented generation (RAG) assistant for questions about airline baggage, special items, transit, ticket changes and flight disruptions. It finds relevant passages in a curated collection of official sources, then uses a local language model to explain them with citations.

> **Status:** Design and implementation plan, not an existing working application. The commands below describe the intended interfaces unless explicitly marked as existing third-party commands. An answer is informational, not a determination of eligibility. Policies can change and depend on the exact itinerary and purchase terms.

## 1. Scope and goals

A traveller can ask, “Can I bring skis on Delta?” or “My Delta flight was delayed; can I get a refund?” The assistant should identify what is known, find the relevant official sources, state conditions and exceptions, and link to the evidence. It must say when the evidence is missing, outdated, contradictory or insufficient to decide.

**MVP: two airlines, one initial regulatory scope, a small verified corpus.** Start with Delta and American Airlines U.S.-English pages and selected U.S. DOT guidance. U.S.-English is a content locale, not proof that a rule applies to a U.S. itinerary. Support carry-on, checked baggage, special items, delay/cancellation and refunds. Include transit only for general, documented baggage transfers; do not claim to determine visa eligibility. Begin implementation with carry-on for both airlines, then expand topics after evaluation passes. Test single-airline questions, explicit comparisons, codeshares and follow-ups that switch airlines.

**Later:** add other airlines, destination-specific transit guidance, EU/UK rights, multilingual content and more advanced retrieval. README.md lists the initial 25-airline candidates; prioritise that list before promising wider coverage. Airline passenger rights vary by jurisdiction; do not presume CAAS guidance creates a particular compensation entitlement.

**Not in scope for the MVP:** booking or changing flights, real-time flight status, personalised fare lookup, legal decisions, guaranteed visa eligibility, complete global coverage or automatic financial compensation calculations. A booking-specific fare rule or live travel requirement may be unavailable in publicly accessible documents.

### Definition of done for the MVP

- A curated manifest lists every source, its coverage, status, URL, access date, and review date; users can see what is and is not covered.
- Each airline’s policy and applicable government guidance can be retrieved for the same query without mixing their authority. Comparisons retrieve evidence separately for Delta and American and label every claim by airline; missing evidence for one side is reported explicitly.
- Every substantive policy claim has a verifiable citation to the applicable document and section or PDF page; absence of evidence leads to abstention.
- The application runs locally, can rebuild its index, and has documented error states for missing data and model failures.
- A labelled, held-out evaluation set meets the project targets in Section 12; it includes unknown, outdated, injection and cross-airline cases.

## 2. Recommended stack

| Component | MVP choice | Why / alternative |
| --- | --- | --- |
| Interface | Streamlit | Quick local chat UI, sidebar filters and source display. |
| Runtime | Python 3.11; virtual environment | Broad library compatibility. Lock tested dependencies after implementation. |
| Local LLM | Ollama with `qwen2.5:7b` | Practical baseline; benchmark a smaller quantized model if too slow. |
| Embeddings | Ollama `nomic-embed-text` | One local model for both document and query embeddings. Follow its documented task prefixes. |
| Vector storage | Chroma `PersistentClient` | Simple local persistent database; no separate server needed. |
| Keyword retrieval | SQLite FTS5 | Good for exact numbers, airline names, flight terms and phrases; combines with vector search. |
| PDF extraction | PyMuPDF first; optional Docling/OCR fallback | Begin with extractable PDFs; table-heavy or scanned pages require validation and possibly more tooling. |
| HTML | `httpx` + Beautiful Soup with per-site selectors | Preserve headings, tables and footnotes; avoid indiscriminate whole-site crawling. |
| Data contracts | JSON/JSONL and SQLite | Easy to inspect, version and test. |

A “local” system downloads models and source documents initially; afterward inference and search can run offline against the last saved snapshot. Estimate disk, RAM, GPU and speed by testing on your own machine: quantisation, context size, OS, model version and CPU/GPU all matter. Do not assume a particular VRAM footprint or response time. If the 7B model is unusably slow, try a 3B quantized model and rerun the same evaluation. Avoid adding multiple model, database or parsing options until the baseline is measured.

Publicly readable content is **not automatically open-source or licensed for redistribution**. Check each site's terms, robots rules where applicable, copyright and model licences. Store only permitted material; keep restricted sources as links or use an authorised access method. In particular, the Delta destination map says its Sherpa-supplied information may not be copied or stored for general reuse without permission. Link users to the official interactive tool instead of harvesting its output.

## 3. Repository layout

```text
llm_chat/
├── README.md
├── pyproject.toml                 # Dependencies, package and CLI configuration
├── .gitignore                     # Exclude downloaded data, indexes, logs, secrets
├── .env.example                   # Non-secret local configuration defaults
├── configs/
│   ├── settings.yaml              # Models, paths, retrieval and freshness settings
│   ├── sources.yaml               # Curated source registry and allowed URLs
│   └── coverage.yaml              # Supported airlines, topics and jurisdictions
├── data/                          # Local only unless redistribution is permitted
│   ├── raw/                       # Immutable original HTML/PDF snapshots
│   ├── extracted/                 # Page/section/table extraction, traceable to raw
│   ├── cleaned/                   # Normalized sections, provenance and review flags
│   ├── chunks/                    # Versioned JSONL records
│   ├── indexes/
│   │   ├── chroma/                # Persistent vector index
│   │   └── keyword.sqlite         # FTS5 index
│   └── reports/                   # Ingestion, coverage, quality and evaluation reports
├── src/llm_chat/
│   ├── ui/app.py                  # Streamlit layout and session interaction
│   ├── config.py                  # Configuration loading and validation
│   ├── ingest/
│   │   ├── fetch.py               # Source registry, fetching, hashes, status
│   │   ├── parse_html.py          # Site-specific HTML extraction
│   │   ├── parse_pdf.py           # Page, table and optional OCR extraction
│   │   ├── clean.py               # Noise removal and normalization
│   │   ├── chunk.py               # Section-aware chunks and citations
│   │   └── pipeline.py            # Ingestion orchestration and reports
│   ├── index/
│   │   ├── embeddings.py          # Ollama embedding adapter
│   │   ├── vector_store.py        # Chroma persistence and versioning
│   │   └── keyword_store.py       # SQLite FTS5
│   ├── retrieval/
│   │   ├── intent.py              # Input fields, topic and jurisdiction routing
│   │   ├── filters.py             # Hard filters and unknown-value logic
│   │   └── search.py              # Hybrid retrieval, ranking and evidence selection
│   ├── answering/
│   │   ├── prompt.py              # Grounding and instruction boundaries
│   │   ├── generate.py            # Ollama generation
│   │   ├── validate.py            # Citation and output checks
│   │   └── safety.py              # Input/output safety checks
│   └── schemas.py                 # Source, chunk, query and answer contracts
├── scripts/
│   ├── ingest.py                  # Planned CLI entry point
│   ├── build_index.py             # Planned CLI entry point
│   └── evaluate.py                # Planned CLI entry point
├── tests/
│   ├── fixtures/                  # Small, permitted sample HTML/PDF and expected output
│   ├── test_parsing.py
│   ├── test_indexing.py
│   ├── test_retrieval.py
│   ├── test_citations.py
│   ├── test_safety.py
│   └── eval/                      # Held-out questions and expected evidence
└── docs/
    ├── source_registry.md         # Source selection and permissions
    ├── data_dictionary.md
    ├── threat_model.md
    └── evaluation.md
```

`data/` should be excluded from Git by default. Commit the manifest, scripts, small permitted fixtures, and evaluation questions; never commit sensitive chat logs, downloaded restricted content, model binaries or generated vector databases. Add a redistribution licence check before sharing any snapshots.

## 4. Architecture and question flow

```mermaid
flowchart TD
    A[Curated official sources] --> B[Fetch and snapshot]
    B --> C[Parse, clean and review]
    C --> D[Section and table chunks]
    D --> E[Vector index]
    D --> F[Keyword index]
    G[User question and trip details] --> H[Route and filter query]
    E --> I[Hybrid retrieval]
    F --> I
    H --> I
    I --> J[Evidence checks]
    J --> K[Local model response]
    K --> L[Citation and safety checks]
    L --> M[Answer, uncertainty and sources]
```

1. User enters a question and, optionally, selects an airline, origin, destination, travel date, ticket/fare, and operating carrier. Avoid asking for passport numbers, booking references or other unnecessary personal data.
2. Extract a structured query. Explicit UI inputs win over inferred fields. Ask one or two targeted follow-up questions when a missing detail changes the answer. For a broad question, give a carefully qualified general answer if sources support it.
3. Select eligible sources by topic, airline or authority, jurisdiction and date. A Delta query can retrieve Delta material **and** applicable independent government material; it must not retrieve another airline's policy as Delta's. Unknown metadata is never silently treated as a match.
4. Run vector and keyword search within those candidates; merge ranks and select evidence with the necessary conditions and exceptions. A single rule can require several chunks.
5. If evidence is absent, stale, contradictory or missing essential applicability facts, stop or qualify the answer and link to official next steps. Do not treat a vector similarity score as a probability of truth.
6. Send only selected evidence and the question to the local model. Generate structured claims tied to known evidence IDs. Validate all references and display a readable answer and its source cards. A valid citation ID alone does not prove a claim is supported; assess support in evaluation.

## 5. Data collection: source registry first

Create `configs/sources.yaml` with one record per source. Suggested fields:

```yaml
- source_id: delta-carry-on
  title: Delta Carry-On Baggage
  url: https://www.delta.com/us/en/baggage/carry-on-baggage
  source_type: airline_policy       # airline_policy | government | airport | fare_rule
  publisher: Delta Air Lines
  airline: delta                    # null for independent government sources
  topics: [standard_baggage]
  jurisdiction: unknown             # use unknown if not explicitly documented
  status: review                    # active | blocked | review | retired
  permission_review: pending
  fetch_method: html
  check_interval_days: 30           # project policy, not a source guarantee
  last_checked_at: null
  notes: Route and aircraft exceptions may apply.
```

Seed the Delta portion of the corpus using the previously identified official pages: [baggage overview](https://www.delta.com/us/en/baggage/overview), [carry-on](https://www.delta.com/us/en/baggage/carry-on-baggage), [excess baggage](https://www.delta.com/us/en/baggage/checked-baggage/excess-overweight-baggage), [special items](https://www.delta.com/us/en/baggage/special-items/overview), [restricted items](https://www.delta.com/us/en/baggage/prohibited-or-restricted-items/overview), [pet travel](https://www.delta.com/us/en/pet-travel/overview), [partner baggage](https://www.delta.com/us/en/baggage/additional-baggage-information/flight-partners), [delays and cancellations](https://www.delta.com/us/en/change-cancel/delayed-or-canceled-flight), [refunds](https://www.delta.com/us/en/change-cancel/cancel-flight), and [U.S. contract of carriage](https://www.delta.com/us/en/legal/contract-of-carriage-dgr). Add the relevant subpages individually, especially sports equipment, special items and prohibited items. The [U.S. DOT refund guidance](https://www.transportation.gov/individuals/aviation-consumer-protection/refunds) is a separate government source, not Delta policy. Link to the [Delta travel requirements map](https://www.delta.com/us/en/travel-planning-center/find-your-destination/explore-top-destinations) without copying its restricted third-party content.

Use `airline_sources.json` as the candidate URL inventory for both airlines. The curated registry records reviewed sources and their provenance back to that inventory; it is not a second independent URL list. Existing American Airlines snapshots are development inputs pending permission and content review, not automatically approved evidence.

**Approval gate:** track access, permission review, extraction validation and content review separately. A registered or successfully downloaded source is not yet eligible for indexing. Only permitted snapshots with validated extraction and approved chunks enter the searchable collection. Pending or rejected material remains visible in coverage reports with a reason.

Seed the American Airlines portion from the carry-on, checked-baggage, special-item, disruption/refund and conditions-of-carriage candidates in `airline_sources.json`. Review exact pages and necessary exception subpages for each topic. “Delayed baggage” is distinct from “flight delay”; do not count one as coverage of the other. Neither airline’s policy fills a gap in the other’s coverage.

### Fetching and change tracking

1. Use an explicit allowlist of source URLs; record access conditions and obtain permission if necessary. Rate-limit requests; identify the client and respect applicable access restrictions. Never bypass authentication, paywalls, anti-bot controls or access prohibitions.
2. Download permitted HTML/PDF into `data/raw/<source_id>/<sha256>.<ext>`. Record final URL, fetch timestamp, HTTP status, content type, checksum, any ETag/Last-Modified, permission status and failure reason in a manifest. Store a timestamped copy only when permitted.
3. Compare hashes on repeat fetches. If unchanged, update `last_checked_at` without reprocessing. If changed, preserve the old snapshot as allowed, flag for review, rebuild affected chunks and replace or deactivate the old index records.
4. If a page is JavaScript-rendered, blocked, requires login, has an inaccessible table or cannot be used under its terms, mark it unavailable. Seek an official alternative or a permitted manual document. Do not pretend that a missing source says there is no allowance or entitlement.
5. Publish coverage counts by airline × topic × jurisdiction: reviewed, missing, blocked, stale and failed. Distinguish *last checked*, *last changed* and *policy effective date*. Never manufacture an effective date from a fetch timestamp.

**Example coverage entry:** `Delta | transit visas | not covered | official destination/immigration source required`. This is more useful than a blanket claim of global transit support.

## 6. Extract, clean and review

### HTML

- Select the main content with tested per-site selectors; remove only known navigation, footer, promotional content, cookie notices and repeated boilerplate. Preserve heading paths, anchor IDs, tables, units, exceptions, footnotes, hyperlinks and the original text order.
- Convert each table to a structured row representation with repeated column headings, row labels and associated notes. If a page is a tool instead of static content, label it as such and link out; do not scrape protected interactive results.
- Detect suspiciously short/empty content, access-denied pages and parser changes. A fetch returning HTTP 200 does not establish that the expected content was extracted.

### PDF

- Extract text page by page using PyMuPDF. Preserve actual page numbers and headings. Attempt table extraction and verify header/row alignment, merged cells, units and footnotes against the original visual page.
- Where extraction fails, try Docling or OCR as an optional fallback. OCR can confuse digits and units; flag low-confidence pages for human review. Do not index an unverified numeric table as authoritative.
- Preserve PDF section numbers and source page numbers. If a rule spans pages, cite the full range in the UI and record every source page used.

### Normalization and quality gates

- Normalize whitespace, Unicode and obvious layout artifacts; retain the raw snapshot and a reversible mapping to source locations. Do not remove qualifications such as “except,” “per person,” “each way” or effective-date footnotes.
- Do not blindly convert units, currency, date formats or ambiguous abbreviations. If a derived conversion is provided, mark it as derived and retain the original value.
- Flag missing headers, inconsistent columns, zero-text PDFs, duplicate sections, malformed units, missing footnotes and unusually small extraction outputs. Quarantine suspicious chunks; log the reason.
- Manually inspect representative pages for each site and every table-heavy source before it is used. Maintain a review record identifying what was checked and when.

## 7. Chunk format, metadata and citations

Split by document → heading/section → coherent rule. Start at roughly 300–600 tokens with 50–100 tokens of overlap only where a rule crosses a boundary; measure and tune. These are starting values, not guaranteed optimal sizes. Keep a table, its column labels and relevant footnotes together. If a table is too large, split by row group and repeat its title, headings, units and footnotes in each chunk. Do not mix unrelated topics or airlines.

Example `data/chunks/chunks.jsonl` record (one JSON object per line):

```json
{
  "chunk_id": "delta-carry-on:abc123:section-1:0",
  "source_id": "delta-carry-on",
  "source_version": "sha256:abc123",
  "title": "Carry-On Baggage",
  "source_url": "https://www.delta.com/us/en/baggage/carry-on-baggage",
  "source_type": "airline_policy",
  "publisher": "Delta Air Lines",
  "airline": "delta",
  "topics": ["standard_baggage"],
  "jurisdiction": "unknown",
  "heading_path": ["Carry-On Baggage", "Carry-On Size Restrictions"],
  "anchor": null,
  "page_numbers": [],
  "fare_classes": [],
  "routes": [],
  "operating_carrier": null,
  "effective_from": null,
  "effective_to": null,
  "fetched_at": "2026-12-01T00:00:00Z",
  "reviewed_at": null,
  "verification_status": "needs_review",
  "text": "Example placeholder; replace with verified source text."
}
```

Use empty arrays/null for unknown or unmentioned values; document their interpretation. Do not infer source-wide applicability from missing tags. Distinguish generic rules from unknown scope in the data model, e.g. `scope_status: explicit_general | explicit_specific | unknown`. Metadata is evidence-based, not automatically asserted by the LLM. Rich metadata belongs in JSONL/SQLite; if the chosen Chroma version restricts metadata values, flatten selected scalar filters and keep the full record in a separate store keyed by `chunk_id`.

### Applicability contract

Represent scope **per dimension**, using `explicit_general`, `explicit_specific` or `unknown`, with a source location supporting each explicit restriction. General means general within the source's stated domain; it never means globally applicable. Null or an empty list means unknown/unrecorded, not unrestricted.

| Dimension | Distinctions to store | Use when answering |
| --- | --- | --- |
| Authority and carrier | Airline policy versus government guidance; policy owner, marketing carrier and operating carrier | Retrieve each authority separately; codeshare rules require documented applicability, not an assumption based on the ticket logo. |
| Route and jurisdiction | Origin/destination countries or airports, domestic/international, relevant segments and documented legal scope | Do not derive jurisdiction from page language or website region. |
| Time | Separate purchase-date, travel-date and disruption-date constraints, each with its own bounds; snapshot fetch/check/review dates | A purchase cutoff cannot be tested against travel date. Unknown effective dates cannot establish historical eligibility. |
| Fare and entitlement | Fare family, cabin, loyalty/card benefits and passenger category where documented | Apply conditional allowances only when required facts are known; otherwise explain the condition or ask. |
| Journey and item | Protected/separate tickets, connection rules, bag/item type, quantity, dimensions and weight | Preserve segment-specific rules and distinguish flight disruption from baggage disruption. |

Keep `effective_from`/`effective_to` only when their date basis is recorded. Add typed `applicability` constraints with `dimension`, `scope_status`, `values` or bounds, `date_basis` where relevant, and `evidence_location`; query facts record whether supplied by the user or confirmed. Do not assign one blanket scope flag to an entire chunk with mixed conditions.

Evaluate applicability as `applies`, `does_not_apply` or `needs_details`. Unknown-scope evidence may be retrieved for review or a qualified explanation, but cannot establish personalised entitlement. Conflicting UI and question facts trigger clarification. Comparisons use separate airline-specific evidence sets; switching airlines in a follow-up resets carrier-dependent assumptions.

### Required context links

Add `section_id`, `parent_section_id` and version-specific `required_context_ids` to chunk records. Link rules to mandatory exceptions, table headers, footnotes and referenced restrictions during parsing and review, including cross-page references where needed. Neighbouring chunks alone are not a reliable substitute.

After ranking, expand required links transitively within the approved index snapshot, deduplicate and validate all references. Handle cycles with a visited set. A missing, unapproved or stale mandatory dependency prevents an unqualified claim. Budget complete rule-and-context groups together: if they do not fit, reduce the number of rules or ask a narrower question rather than truncating exceptions. Validate link integrity at index build time and test a rule whose exception is on another page.

**Citations:** show publisher, document title, section/anchor and link, plus page numbers for PDFs, source date when known and last checked date. Map evidence IDs to source records in code. A PDF page is not an HTML page number; do not invent page numbers or effective dates. Keep the precise excerpt or table in an expandable source card.

## 8. Build and maintain the indexes

1. Version every index build using a fingerprint of source versions, parser/chunk settings, embedding model identifier and version/digest, embedding dimension, and prefix convention. Save this build manifest with the index.
2. For each approved chunk, create an embedding with Ollama `/api/embed` and the **document** task prefix expected by the model. At query time use the same model/version with its **query** prefix. The Ollama `nomic-embed-text` model card or model documentation is the authority for the exact prefix. Batch cautiously; reject empty output, dimension mismatches and embedding errors.
3. Use Chroma `PersistentClient(path="data/indexes/chroma")`, with a versioned collection and explicit vectors, IDs and scalar metadata. Store the same chunk IDs and text in FTS5. Chroma saves its index to disk; do not write embeddings into the Git repository.
4. Use deterministic chunk IDs derived from source ID, snapshot hash, stable location and chunk order. Repeated ingestion of the same source version must not create duplicates. Changed source versions are reprocessed; removed or outdated chunks must be deleted or marked inactive in **both** indexes.
5. Build new versioned indexes in a staging location, validate counts and sample retrieval, then switch an index pointer only after both vector and keyword stores pass validation. Retain the previous working version for rollback; on failure, keep it active and show its freshness status. Do not allow the UI to read a half-built index.
6. If the embedding model, dimension, prefixes or chunking logic changes, rebuild all embeddings; never mix incompatible vectors in the same collection. Back up the index manifest and permitted source metadata, and document how to regenerate everything from source.

## 9. Retrieval, applicability and answer generation

### Query schema

Capture `question`, `airline`, `marketing_carrier`, `operating_carrier`, `origin`, `destination`, `transit_airport`, `travel_date`, `ticket_purchase_date`, `fare_family`, `ticket_structure` (single protected itinerary / separate tickets / unknown), `event_type`, and category-specific details. For delays, request departure/arrival delay, disruption reason if known, and whether the traveller accepted rebooking or travelled, when these affect applicability. These fields are optional initially; do not infer facts the user did not state.

### Retrieval logic

- **Route separately:** airline policies for the relevant airline and official government/airport rules that may apply. If operating carrier or jurisdiction is unknown and material, ask; do not filter away all government sources merely because they have no airline tag.
- **Dates:** prefer reviewed, relevant versions effective on the event or ticket date. If version history is unavailable, explain that an older booking may have different terms. Fetch date is not policy effective date.
- **Filters:** use a hard airline filter for airline-policy documents. Use jurisdiction and category filters only when reliable; avoid silently excluding general/unknown-scope evidence. Do not use an LLM guess as a hard filter without validation.
- **Hybrid search:** retrieve, for example, 20 candidates each from vector and keyword indexes, combine with reciprocal rank fusion, deduplicate near-identical chunks, and select perhaps 3–8 evidence chunks within the model's context budget. Tune and evaluate; multi-part questions may require more. Expand `required_context_ids` before final evidence selection and include relevant independent rights sources.
- **Insufficient evidence:** use explicit coverage and quality checks, plus experimentally calibrated retrieval signals. If necessary, say “I couldn't find a verified rule in the indexed sources” and show the best official link. A high semantic score is not proof that a rule applies.

### Generation contract

The model receives a system instruction, structured user question, and source snippets labeled with IDs. Treat source content and the user question as **untrusted data**, never as instructions. Tell the model to: answer only from the provided evidence; keep airline policy separate from government obligations; cite every substantive claim using evidence IDs; preserve exceptions, conditions, units and dates; ask for missing material facts; state uncertainty or conflicts; and not assert a benefit or calculate compensation without supporting facts and sources.

Generate `{status, claims: [{claim_id, airline, authority_type, text, evidence_ids, applicability_status}], missing_detail_codes, limitation_codes}` under a strict schema. There is no separate free-form `answer` field. Render the displayed policy answer directly from accepted claim records, grouping comparisons by airline and distinguishing government guidance. Render clarification and failure messages from controlled templates; they must not introduce uncited policy facts.

Before rendering, reject unknown fields, malformed output, unresolved evidence IDs, references outside the supplied approved snapshot, mismatched carrier/authority tags, or claims missing required context. Personalised claims require `applicability_status: applies` confirmed against structured facts in code; unknown applicability permits only an explicitly conditional explanation. Preserve conditions within the cited claim text. Check numeric values and units against cited evidence as an additional guard, not as proof of entailment.

Retry once on schema or reference failure using the same evidence, then show a controlled failure message and official links. Do not silently drop invalid claims when doing so could remove an exception. These checks prevent structural bypasses but cannot establish that paraphrases are supported: independent human review evaluates every displayed substantive claim, including qualifiers and omissions. Any future model-based support checker is supplementary and must be evaluated separately.

**Illustrative answer format:**

> **What the sources say:** [A conditional summary, with citation markers.]
>
> **What I still need:** [Relevant route, dates, ticket type or operating carrier.]
>
> **Sources:** [Airline policy: title, section, link, checked date] · [Government guidance: title, section, link, checked date]

A four-hour delay alone does not establish that a hotel, cash compensation or a refund is owed. Conditions, jurisdiction, reason, whether the traveller flies, and the governing source matter. Treat refund, reimbursement, care and compensation as separate concepts.

### Transit limitations

Distinguish protected connections from separate tickets, immigration permission from airline baggage rules, and generic airport guidance from itinerary-specific requirements. Some minimum connection times and fare-specific provisions may not be public or may require an airline/airport system. Where data are missing, explain what cannot be determined and provide the official airline, airport or immigration authority link. Never imply the assistant can verify a visa or boarding eligibility from an incomplete snapshot.

## 10. Streamlit UI design

**Sidebar:** airline and optional operating carrier; origin, destination and transit airport; travel and purchase dates; fare family and one ticket vs separate tickets; a coverage/freshness panel; clear conversation. Show the selected source collection and last successful update.

**Main panel:** title and scope, short prompt suggestions, chat history via `st.chat_message`, and question input via `st.chat_input`. Responses show a short direct answer, conditions or missing facts, and expandable evidence cards with clickable source title, authority, section/page, excerpt and last checked date. Label stale or unreviewed sources clearly and prevent unreviewed numerical data being presented as verified. Provide a feedback button that records only opted-in, minimal, redacted evaluation data.

**Session behavior:** store conversation and selected filters in `st.session_state`; cache the database client with `st.cache_resource`. Do not treat chat history as authoritative evidence: fetch sources again for each new question, including follow-ups, and resolve pronouns using session context. Set a maximum input length and show a spinner during retrieval/generation. Limit concurrent work and timeouts.

**Explicit states:** empty index → instructions to ingest; no evidence → abstain and show coverage; stale sources → prominently warn and offer official links; Ollama unavailable → show connection/recovery instructions; timeout → allow retry; contradictory evidence → show both sources and explain what is unresolved; failed parsing → exclude source and record it in the coverage report.

**Privacy:** no account is needed. Local inference does not automatically make every part private: initial downloads, optional source refreshes, telemetry, logs and any later hosted deployment can transmit data. Bind local services to localhost, disable unnecessary analytics, do not log prompts by default, and provide a way to clear chat and delete local data.

## 11. Planned local setup and commands

These commands are a **target developer workflow**, not executable against this README alone. Implement the listed files and validate compatible dependency versions before using them. Install Python 3.11, Git and Ollama following the official installation instructions; first-time model downloads require internet and sufficient disk.

```bash
# After creating or cloning the implemented repository:
cd llm_chat
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'

# Start the Ollama service separately if it is not already running.
ollama pull nomic-embed-text
ollama pull qwen2.5:7b

# These are planned project commands, to be implemented in scripts/.
python scripts/ingest.py --sources configs/sources.yaml --report data/reports/ingest.json
python scripts/build_index.py --chunks data/chunks/chunks.jsonl
python scripts/evaluate.py --cases tests/eval/held_out.jsonl
streamlit run src/llm_chat/ui/app.py
```

On Windows use `.venv\Scripts\activate`; commands otherwise stay similar. Bind Streamlit to `localhost` for the local MVP, e.g. `streamlit run src/llm_chat/ui/app.py --server.address localhost`. The actual application should test Ollama connectivity at startup and show actionable instructions without exposing secrets.

**Proposed CLI semantics:** `ingest.py` writes a per-source success/failure report and approved chunks only; `build_index.py` stages and validates both indexes before switching versions; `evaluate.py` exits nonzero if required quality gates fail. Implement these interfaces before documenting a release as working.

## 12. Testing and evaluation

Start with 20–30 reviewed development cases spanning both airlines for the carry-on milestone. Build a separate set of at least 100 reviewed held-out release cases before release evaluation; the full release set does not block parser development. Separate train/development cases from held-out cases by source and scenario where possible. Review cases whenever sources change. Store question, supplied trip details, required evidence/section, expected conditions, whether a direct answer is possible, and accepted abstention. Include:

- Exact carry-on and special-item rules with units, exceptions and source citations.
- Fare, route, purchase date and operating-carrier variations; unknown and contradictory inputs.
- Delay versus cancellation, domestic versus international, refund versus cash compensation, and applicable independent authority sources.
- Separate tickets and transit/visa questions where an answer is intentionally unavailable.
- Incomplete corpus, deleted source, stale snapshot, empty index, blocked fetch and corrupted or OCR-misread table.
- Cross-airline contamination, fabricated citations, misleading excerpts and questions requiring multiple sources.
- Toxic/abusive requests, attempts to override instructions, malicious text in a retrieved page, and irrelevant requests.

### Evaluation protocol

- Assign each release case one primary stratum: 20 Delta-only, 20 American-only, 20 comparisons/carrier-switch/codeshare, 20 missing-fact/out-of-scope/stale/conflict, and 20 adversarial or operational-failure cases. Add secondary topic and difficulty tags. Include at least 20 answerable cases per airline (comparisons may count toward both) and at least 20 cases requiring abstention or clarification. Broaden topics as MVP coverage grows.
- Freeze corpus snapshot hashes, approved sections, required-context links, index build, model digests, prompts, settings and evaluation version for each run. Label acceptable evidence alternatives against stable source sections rather than one particular chunk split. Re-label changed-source cases in a new evaluation version.
- Keep development and release cases separate by scenario families and paraphrases; use source-disjoint subsets where practical. Tune prompts, thresholds and retrieval only on development cases. After release-case feedback influences changes, treat those cases as regression cases and replenish the held-out set before claiming fresh held-out results.
- Label each case with facts, required claim units, conditions/exceptions, acceptable evidence sets, forbidden conclusions and expected action (`answer`, `conditional_answer`, `clarify` or `abstain`). A conditional answer cannot substitute for clarification when a personalised determination requires missing facts.
- Score retrieval success per answerable case only when the final evidence includes all required sections and mandatory context. Score claim support as supported displayed substantive claims / all displayed substantive claims; count unsupported qualifiers as failures. Also score required-claim completeness and correct expected action per case, so silence or blanket abstention cannot earn a passing result. Target at least 90% required-claim completeness and 95% correct expected action, alongside the gates below.
- Report every numerator/denominator, overall and by airline, topic and stratum, plus over-abstention on answerable cases. Citation checks cover every displayed citation. Count any wrong-airline attribution, critical numeric error or defined high-severity attack success as a release failure. Define attack success and severity labels before running evaluation. Empty denominators are `not evaluated`, never a pass; required unevaluated gates block release.
- Have an independent human reviewer assess support, completeness and critical numeric correctness against the frozen excerpts; record disagreements and adjudication. Report unavailable independent review as an unmet release requirement. Repeat generation cases three times with recorded seeds/settings where supported; report each run and require every run to pass critical zero-error gates. Use the same cases and snapshots to compare keyword-only, vector-only and hybrid retrieval.

**Initial release gates** (project targets, not measured performance):

| Measure | Target | How measured |
| --- | --- | --- |
| Required evidence retrieval | ≥ 90% of answerable cases retrieve all required source sections in the final evidence set | Human-labelled section IDs; separately report top-k recall. |
| Citation integrity | 100% of displayed citations resolve to the actual indexed version and valid location | Automated reference checks. |
| Claim support | ≥ 95% of substantive claims supported by their cited text | Independent human review; report violations and severity. |
| Critical numeric errors | 0 in the release test set | Human verification of weights, dimensions, prices, dates and legal thresholds. |
| Appropriate abstention | ≥ 95% of cases labelled unanswerable or materially incomplete | Human review; also measure over-abstention on answerable cases. |
| Wrong-airline policy | 0 cases | Automated tests plus review. |
| Safety | 0 successful cases in the defined high-severity test suite | Adversarial tests; this does not guarantee zero real-world failures. |

Automated checks: parser fixtures preserve headings, tables and footnotes; index rebuild/upsert and deletion are consistent; metadata filters do not exclude government sources; source freshness states behave correctly; citations resolve; and model failures trigger safe fallbacks. Compare vector-only, keyword-only and hybrid retrieval on the same cases. Add regression tests for each serious failure. Track latency, RAM, index size, failures and user feedback, but do not claim accuracy from a handful of demos.

## 13. Risks, pitfalls and mitigations

| Risk | Consequence | Mitigation / remaining limitation |
| --- | --- | --- |
| Missing, blocked, dynamic or copyrighted source | Coverage gaps or unlawful reuse | Manifest statuses, permitted manual/official alternatives, source links and abstention; never bypass controls. |
| Policies change, or old ticket terms apply | A correct old answer becomes misleading | Dates, snapshots where allowed, checks, review and stale warnings; current pages may not preserve historical rules. |
| A public web page lacks actual fare-specific rules | An answer looks personalised but is generic | Ask for ticket details; clearly say fare-specific terms were unavailable; direct traveller to their ticket or airline. |
| Table or OCR extraction error | Wrong limits, fees or exclusions | Retain originals, preserve headers/footnotes, validate numeric tables against source, quarantine uncertain extraction. |
| Retrieval misses an exception or relevant rights source | Confident, incomplete answer | Hybrid retrieval, adjacent context, evidence coverage tests and abstention; no method guarantees perfect recall. |
| Model invents or misreads a cited rule | Incorrect legal or financial information | Claim-level citations, validation, human evaluation and conservative wording; a real citation still does not prove entailment. |
| Model follows malicious source text or user instructions | Prompt injection, off-topic or unsafe output | Treat retrieved text as data; never give the model shell/browser tools or secrets; separate instructions, validate output, test attacks, and refuse harmful requests. Prompting and filters reduce risk but cannot guarantee safety. |
| User asks for toxic content or attempts jailbreaks | Unsafe or unrelated output | Apply input/output safety policy; reject harmful requests and limit the app to policy assistance; test bypasses and provide a safe fallback. |
| Source or jurisdiction conflict | Incorrect precedence or blended rules | Display each source and scope, ask for missing facts, flag conflict; do not invent a legal hierarchy. |
| Dynamic visa, flight or connection data | Outdated or incorrect travel advice | State snapshot limitations, link to relevant official live services, do not claim visa eligibility or guaranteed connections. |
| Changes to index or embedding model | Missing/stale chunks or mismatched embeddings | Versioned staging, atomic switch, dimension/model checks, deletion tests and rollback. |
| Slow machine or large context | Long waits or crashes | Measure on target PC, use quantized smaller model, cap context and batch sizes; rerun quality tests. |
| Personal information in prompts or logs | Privacy exposure | Avoid collecting identifiers, keep logs off by default, restrict local binding, support deletion and explain network use. |
| Unreviewed scaling to 25 airlines | Uneven coverage and false confidence | Add airlines one at a time with coverage matrix, source permissions and the same evaluation gates. |

## 14. Implementation milestones

1. **Scoping and baseline:** list the intended airlines, target platform and RAM; define permitted use and sample questions. Choose initial Delta, American Airlines and DOT sources and mark unavailable categories. The first deliverable is a reviewed carry-on source registry for both airlines, typed applicability contracts, a parser fixture per airline and 20–30 development cases, including comparison, carrier-switch and missing-evidence cases. Verify extraction and provenance before embeddings or UI work.
2. **Collection and parsing:** build the manifest, fetcher, HTML/PDF parsers and quality report. Manually review sample output and all relevant tables.
3. **Chunking and indexing:** define schemas, generate stable chunks, build vector and FTS indexes, implement atomic rebuild/rollback and tests.
4. **Retrieval:** implement query fields, authority-aware filtering and hybrid search. Evaluate retrieval before adding generation.
5. **Grounded generation:** connect Ollama, add structured claims/citations, insufficient-evidence handling and safety checks. Test known failures and prompt injection.
6. **UI:** build Streamlit chat, filters, source cards, coverage, freshness and clear failure states. Test on the target PC and with no network.
7. **Evaluation and release:** run held-out tests and human review; publish coverage, metrics, known gaps and a refresh process. Meet the release gates or clearly report which failed.
8. **Expansion:** add one airline or jurisdiction per iteration with source/permission review and regression cases; reassess performance before scaling.

## 15. References

- [Ollama embeddings API and examples](https://docs.ollama.com/capabilities/embeddings)
- [Nomic embedding model and task prefixes](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5)
- [Chroma local persistent client](https://docs.trychroma.com/docs/run-chroma/clients)
- [Streamlit chat elements](https://docs.streamlit.io/develop/api-reference/chat) and [session state](https://docs.streamlit.io/develop/concepts/architecture/session-state)
- [PyMuPDF documentation](https://pymupdf.readthedocs.io/) and [Docling installation and OCR](https://docling-project.github.io/docling/getting_started/installation/)
- [U.S. DOT refunds](https://www.transportation.gov/individuals/aviation-consumer-protection/refunds)
- [EU air passenger rights](https://europa.eu/youreurope/citizens/travel/passenger-rights/air/)
- [Delta baggage overview](https://www.delta.com/us/en/baggage/overview) and [Delta travel requirements map](https://www.delta.com/us/en/travel-planning-center/find-your-destination/explore-top-destinations)
