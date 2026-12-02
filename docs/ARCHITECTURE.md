# Architecture

## Request flow

1. A local FastAPI endpoint accepts a supported file and user metadata.
2. Extraction produces units with text, section, location and type. Table records retain column labels. Adjacent prose is grouped up to 1,500 characters within the same section; long units overlap by 180 characters.
3. SQLite stores document metadata and chunks. FTS5 retrieves up to 200 BM25 candidates after project, document, category, version and cloud-permission filters. Body matches outweigh repeated title matches. Lexical coverage, small synonym expansion and location diversity select six results. A selected category also includes shared `general` documents within the project.
4. Local mode conservatively extracts an explicit quantity, duration or amount from labeled rows, or returns the six fragments. Every entity qualifier must occur in the row. Multiple distinct items require an explicit total row; no partial-result aggregation is performed. Matching entities with different values in different documents produce a conflict.
5. Gemini mode sends only permitted retrieved fragments and the question. Structured JSON contains short claims, source identifiers and exact quotations.
6. Validation rejects unknown source identifiers, missing/invalid quotes, invented numerals and malformed outputs. Numeric notation is preserved: `5.0` is not `50`, and `-50` is not `50`. This check can reject a harmless reformatting; it favors review over silently changing figures. Claims display first, with expandable evidence and source locations.

```mermaid
flowchart TD
    U[Upload supported document] --> E[Local structure extraction]
    E --> T[Sections and labeled table rows]
    T --> DB[(SQLite + FTS5)]
    U --> P[Optional local Word-to-PDF reference]
    P --> DB
    Q[Question + category + version filters] --> DB
    DB --> L[Local source results]
    DB --> C{Gemini mode and document permission?}
    C -->|Yes| G[Question + up to 6 fragments to Gemini]
    G --> V[Validate JSON, source IDs and literal quotes]
    V --> A[Direct claims + evidence + source links]
```

## Module map

| Module | Responsibility |
| --- | --- |
| `app/structure.py` | Word/PDF structure, section paths and table row relationships |
| `app/ingest.py` | Format dispatch, limits and bounded chunks |
| `app/rendering.py` | Local reference PDFs and conservative page lookup |
| `app/store.py` | Additive schema migrations, retrieval, filters, cache and call budget |
| `app/retrieval.py` | Normalization, bounded lexical expansion, candidate rescoring and labeled cells |
| `app/tableqa.py` | Conservative extractive table answers; no generated calculations |
| `app/qa.py` | Gemini request, structured output, provenance and quotation validation |
| `app/config.py` | Local configuration, key persistence and model allowlist |
| `app/main.py` | Local HTTP endpoints, upload metadata and document lifecycle |
| `app/static/` | Spanish UI without a frontend build step |
| `tests/` | Synthetic regression fixtures; no provider calls |
| `app/cli.py` | Serve, local diagnostics and reproducible offline evaluation |
| `evaluation/` | Legacy smoke checks and 40 synthetic questions with explicit expected values/scopes |

## Scope and tradeoffs

Lexical retrieval keeps installation and search local and inexpensive, but can miss paraphrases. There are no embeddings, neural reranker, OCR, cross-document numerical aggregation engine or autonomous tools. Headings and table structures are extracted heuristically and should be inspected on complex layouts. Citation matching establishes provenance and a literal substring, not semantic entailment. Six fragments cannot prove that an entire document has been reviewed or that no other contradictory row exists.

Word does not have stable page numbers in its XML. Page references therefore point to a locally rendered PDF; if matching is ambiguous the page remains unknown. PDF page numbers refer to the file's page order, which may differ from printed page labels.

The API retains `block` as the category field for compatibility with the original infrastructure prototype. Categories are now arbitrary user-supplied names. Existing databases keep their numeric category values and cloud permissions.

## Operation and privacy

`answer_async` runs SQLite/retrieval work in a worker thread and awaits an asynchronous `httpx` provider request on the event loop. The synchronous facade supports CLI evaluation and older callers. Tests verify that health requests remain available while a provider is waiting. Timeouts are 10 seconds for connection and 60 seconds for the request; quota failures are not retried. Each network attempt consumes an atomic local budget reservation.

Additive migrations introduce `project`, `document_type` and `traces`; original chunks and cloud settings remain in place. Status, permission and metadata edits commit together and invalidate answer caches. Cached answers are scoped by project, selected document IDs, category, state, model and library fingerprint.

Each trace contains an opaque request ID, UTC timestamp, question hash, status, mode, source count, elapsed/provider milliseconds and cache flag. It omits raw questions, document text and keys. Hashes are fingerprints, not anonymization; keep the local database private. `DOCUGUIA_HOME` separates writable state from wheel assets. This remains a local single-user SQLite app, without PostgreSQL or multi-user authentication.
