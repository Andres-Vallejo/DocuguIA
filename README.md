# DocuguIA

[![Tests](https://github.com/Andres-Vallejo/DocuguIA/actions/workflows/ci.yml/badge.svg)](https://github.com/Andres-Vallejo/DocuguIA/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Ask questions about your documents and inspect the sources behind each answer.**

[Español](docs/GUIA_ES.md) · [Architecture](docs/ARCHITECTURE.md) · [API](docs/API.md) · [Validation](docs/VALIDACION.md)

![Local document search with labeled table evidence](docs/preview.jpg)

A local document assistant built with **Python, FastAPI, SQLite FTS5/BM25 and Gemini**. Organize manuals, reports, procurement files and tabular records by project and category. Answer explicit table questions without an API, or generate short Gemini answers with checked source identifiers, literal quotations and figures. The interface is in Spanish.

## What's new in 0.3

- **Scoped evidence:** filter by project, document, category and version before retrieval or cloud processing.
- **Direct table answers without an API:** extract explicit quantities, durations and amounts, with page/section references and expandable labeled cells. Partial rows are not silently summed, and a national total is not treated as a regional quantity.
- **Reviewable results:** inspect extracted content, compare conflicting values across versions and export a query with its filters and sources.
- **Stronger engineering checks:** asynchronous provider requests, numerical quotation checks, timing traces, bundled wheel assets and reproducible offline evaluation.

**Validated on Windows and Ubuntu:** 82 automated tests and 40 synthetic development cases pass with zero real provider calls. The Docker image also builds and passes the offline evaluation in [GitHub Actions](https://github.com/Andres-Vallejo/DocuguIA/actions/runs/46935181343). The [recorded evaluation](evaluation/structured_baseline.json) includes per-case outcomes and corpus/case hashes; see the [evaluation methodology](docs/EVALUACION.md) for scope and limitations.

## Features

- Project/document filters, custom categories, document types, families, versions and draft/current/historical states.
- Local retrieval without an API; optional Gemini generation with permission per document.
- Direct answer first, expandable evidence, section/location references and PDF page links.
- Table rows retain their column labels, including merged Word headers and cells.
- Local Word-to-PDF references with LibreOffice; ambiguous pages stay unverified.
- Local key storage, request budget, response cache and no automatic paid-model fallback.
- Fictional examples across operations, inventory and infrastructure; offline tests and CI.
- Explicit quantities, durations and amounts extracted locally from labeled rows; conflicting versions shown separately.
- Inspect extracted text/tables, export a query with its evidence, and measure retrieval/provider timing without storing question text in traces.

<details>
<summary>View the document library</summary>

![Upload supported documents and organize categories and versions](docs/library.jpg)

</details>

## Supported formats

| Format | What is extracted |
| --- | --- |
| PDF | Selectable text, file page order, detected headings and bordered tables |
| DOCX | Paragraphs, heading hierarchy, labeled table rows; optional local PDF page links |
| TXT / Markdown | UTF-8 text, paragraphs and detected headings |
| CSV / TSV | UTF-8 records, first-row column labels and logical record locations |
| HTML / HTM | Uploaded local text, headings and simple tables; scripts/styles ignored |

General purpose refers to the subject matter, not every file format. Scans and images need OCR first. Legacy DOC, XLSX, presentations and audio/video are not parsed: export relevant content to a supported format. Complex layouts require checking the original. Limits: **10 MB per file, 200 PDF pages and one million extracted characters**.

## Run from a clone

Requires **Python 3.12+**. Local search needs no API key, frontend build or vector database.

```sh
git clone https://github.com/Andres-Vallejo/docuguia.git
cd docuguia
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8765 --no-access-log
```

Linux/macOS:

```sh
.venv/bin/python -m pip install -e .
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8765 --no-access-log
```

Alternatively run `./start.ps1` in PowerShell or `sh start.sh` on Linux/macOS. The installable wheel includes examples, evaluation cases and UI assets. `DOCUGUIA_HOME` selects the local configuration/storage directory; a checkout defaults to its root, an installed wheel to `~/.docuguia`. Lock files describe the previous validated dependency environment; `pyproject.toml` declares direct dependencies.

Open [DocuguIA](http://127.0.0.1:8765), click **Cargar ejemplo**, then ask:

- “¿Cuántos microscopios tiene el laboratorio?” — inspect a labeled CSV row.
- “¿Cuánto tiempo se conservan las copias de seguridad de Atlas?” — inspect an operations guide.
- “¿Qué pruebas de aceptación se exigen para la red inalámbrica?” — compare document versions.

The six demo documents are completely fictional. No work documents or private data are included.

In **Documentos**, click **Expediente de inversión ficticio** to load nine additional documents. The app selects project **Aurora**, current versions and local mode. Ask “¿Cuántos equipos se pide para Amazonía?”: the fictional explicit total is **23**, cited to **page 2, section 2**, with expandable table cells. Ask about switches with **Actuales y borradores** to see the example's conflicting values. All figures were invented for this example; no real procurement records are included.

## Optional Gemini setup

1. Create a key in [Google AI Studio](https://aistudio.google.com/api-keys).
2. Verify that its project is on the **Free** tier without active billing. Some projects require verification.
3. Save the key in **Conectar Gemini** in the local UI. Never paste it into a chat or commit it.
4. Enable cloud permission only for documents you may share, then select **Respuesta con Gemini**.

The app sends the question and up to six retrieved fragments, not the original file. The free tier may use submitted content to improve Google's products. Availability and quotas vary by project; review [current pricing](https://ai.google.dev/gemini-api/docs/pricing) and [rate limits](https://ai.google.dev/gemini-api/docs/rate-limits). A local call limit cannot verify your billing tier or guarantee no charges on a paid account.

LibreOffice is optional and runs locally to generate Word reference PDFs. Page numbers refer to that copy and can differ from Word. Without it, section, paragraph and table references remain available.

## How it works

```mermaid
flowchart LR
    D[Supported documents] --> E[Local extraction: sections and tables]
    E --> S[(SQLite FTS5 / BM25)]
    Q[Question + project/document/category/version] --> S
    S --> L[Local source fragments]
    L --> T{Explicit labeled table value?}
    T -->|Yes| X[Extract value or show conflicting versions]
    T -->|No| R[Inspect matching evidence]
    S --> P[Permitted fragments only]
    P --> G[Gemini structured JSON]
    G --> V[Check source IDs, literal quotations and numerals]
    V --> A[Direct answer + evidence + source links]
```

Prose chunks are bounded to 1,500 characters with a 180-character overlap for long units. Up to 200 FTS candidates are rescored using body term coverage, small synonym expansion and location diversity; up to six are returned. Retrieval remains lexical and can miss paraphrases. There are no embeddings, neural reranker, OCR or autonomous tools. Local extraction does not sum partial rows. A selected category includes shared `general` documents **within the selected project**. See [architecture and tradeoffs](docs/ARCHITECTURE.md).

## Validation

```sh
python -m pip install -e ".[dev]"
python -m pytest -q
python -m evaluation.run
python -m app.cli evaluate --output evaluation/results-v03.json
python -m app.cli doctor
```

Use the activated environment or its Python executable. **82 automated tests pass on Windows and Ubuntu** using synthetic documents and mocked providers. The expanded development evaluation passes **40/40 cases**, including **32/32 explicit table answers** and **34/34 literal citation/location checks**, with zero API calls. The original evaluation remains 10 checks plus 3 pending live-generation cases. These development cases were used during implementation; they are **not held out** and do not measure general RAG or Gemini accuracy. [GitHub Actions for version 0.3](https://github.com/Andres-Vallejo/DocuguIA/actions/runs/46935181343) passed installation, tests, both evaluations and wheel builds on Windows/Ubuntu, plus a Docker image build and offline evaluation.

| Check | Observed result | Evidence |
| --- | --- | --- |
| Automated regression tests | 82 passed on Windows/Ubuntu, Python 3.12 | [CI logs](https://github.com/Andres-Vallejo/DocuguIA/actions/runs/46935181343) · [Tests](tests/) · [Validation record](docs/VALIDACION.md) |
| Synthetic development scenarios | 40/40 passed, zero API calls | [Case results](evaluation/structured_baseline.json) · [Reference cases](evaluation/structured_cases.json) |
| Explicit table values and scope | 32/32 correct in these examples | [Evaluation runner](evaluation/benchmark.py) |
| Literal citations and expected locations | 34/34 passed where claims were produced | [Methodology and limits](docs/EVALUACION.md) |
| Retrieval on 35 evidence-labeled questions | Recall@6 = 1.0; MRR@6 = 1.0 | [Recorded metrics](evaluation/structured_baseline.json) |
| Docker image build and offline evaluation | Build succeeded; 40/40 cases passed | [Docker CI job](https://github.com/Andres-Vallejo/DocuguIA/actions/runs/46935181343/job/143654791172) |
| Installed wheel outside the checkout | UI, examples, query and evaluation passed | [Validation record](docs/VALIDACION.md) |

These small development-set results are not an independent accuracy estimate. Real Gemini answer quality, semantic citation support and scanned-document OCR are outside this evaluation.

Quotation validation confirms source identity, an exact substring and that claim numerals appear literally in the quote, including separators and signs. **It does not prove that the quote supports the generated claim.** A real figure can still be attributed to the wrong scope or unit. Review quantities, scope and conflicts in the original. See [evaluation plan](docs/EVALUACION.md) and [observed validation](docs/VALIDACION.md).

## Project structure

```text
app/          FastAPI, extraction, retrieval, generation and static UI
demo/         Fictional documents, including investment/ fixtures
tests/        Offline regression tests
evaluation/   Isolated retrieval cases and recorded results
docs/         Architecture, API, Spanish guide and validation
.github/      Windows/Ubuntu CI
```

Local state is in ignored `data/`: SQLite, originals, reference PDFs and answer caches. The key is in ignored `.env`. Deleting a document clears its current saved files and the answer cache; separate backups and content already sent to Google are not removed. This single-user prototype has no multi-user authentication: bind it to localhost. See [data handling](SECURITY.md).

<details>
<summary>Document library and custom categories</summary>

![Local upload form with document metadata and category selection](docs/library.jpg)

</details>

Run `docker compose up --build` or build with `docker build -t docuguia .` and bind locally with `docker run --rm -p 127.0.0.1:8765:8765 -v docuguia-data:/home/appuser/.docuguia docuguia`. The volume persists the local database and UI-saved key. The image omits LibreOffice, so Word keeps paragraph/table references. The image build and its offline evaluation passed in [GitHub Actions](https://github.com/Andres-Vallejo/DocuguIA/actions/runs/46935181343/job/143654791172). Docker is not installed on the author's Windows machine; local container serving and multi-user deployment are not claimed.

## Next improvements

- Reserve held-out paraphrase, contradiction and unanswerable questions before tuning retrieval.
- Compare lexical retrieval against a local embedding baseline.
- Add OCR and more formats with measured extraction coverage.
- Improve difficult tables and semantic citation evaluation.

These are planned, not current features. [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [Learning walkthrough](docs/APRENDER.md).

## Credits and license

**Juan Andrés Vallejo Rozo** — problem definition, use-case design, iterative testing and project direction. Implementation and documentation developed with **Codex** assistance. Fictional examples were created for this repository; no employer or institution endorses the project.

Conceptual references: [RAG From Scratch](https://github.com/langchain-ai/rag-from-scratch), [Gemini structured output](https://ai.google.dev/gemini-api/docs/structured-output), [FastAPI](https://fastapi.tiangolo.com/) and [pdfplumber](https://github.com/jsvine/pdfplumber). Independent implementation; third-party dependencies retain their respective licenses. Code and original examples: [MIT](LICENSE).
