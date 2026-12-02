# Changelog

## 0.3.0 — 2026-12-02

- Project and document scope, document types and atomic metadata updates preserving cloud permissions.
- Body-first lexical candidate ranking, bounded query expansion and location diversity.
- Offline extractive answers for explicit quantities, durations and amounts in labeled rows; explicit totals only, with conflict detection.
- Numerical quotation guard preserves decimal separators and signs; semantic entailment still requires review.
- Asynchronous Gemini transport, fixed error messages and no automatic quota retries.
- Extraction inspection, table cell views, paginated chunks, JSON query export and privacy-conscious timing traces.
- Nine fictional investment/cross-domain documents and 40 scored development cases, separate from the original six examples.
- Installable wheel with bundled assets, CLI, health check, Docker Compose and expanded CI configuration.
- Validation: 82 tests and 40 development cases pass on Windows/Ubuntu; Docker image build and offline evaluation pass in [CI](https://github.com/Andres-Vallejo/DocuguIA/actions/runs/46935181343). New live Gemini answer quality remains unevaluated.

## 0.2.0 — 2026-11-25

- General document library with user-defined categories and preserved version/status filters.
- CSV, TSV and HTML text/table extraction alongside PDF, DOCX, TXT and Markdown.
- Table rows retain column labels, including combined Word headers and vertical merges.
- Section and page references, local Word-to-PDF previews, and explicit unknown page locations.
- Direct answer first, followed by expandable quotations and links to source pages.
- Fictional examples across operations, inventory and infrastructure, reproducible evaluation, contributor and privacy documentation.

## 0.1.0 — 2026-11-25

- Initial local FTS5/BM25 retrieval and Gemini generation prototype.
- Document version filters, per-document cloud permission, quotation checks, local caching and request limits.
