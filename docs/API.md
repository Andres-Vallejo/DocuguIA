# Local API

Run the app and open [interactive API documentation](http://127.0.0.1:8765/docs) for the request schemas. These endpoints are intended for local use.

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/api/status` | Model/configuration flags and local daily usage; never returns the key |
| GET | `/healthz` | Lightweight health/version response |
| GET | `/api/diagnostics` | Local counts for documents, chunks, tables, located chunks and traces |
| GET | `/api/documents` | Library metadata, categories and version warnings |
| POST | `/api/documents` | Multipart upload and metadata |
| PATCH | `/api/documents/{id}` | Atomically set status, cloud permission and optional project/document type |
| DELETE | `/api/documents/{id}` | Remove local document entries, saved files and answer caches |
| GET | `/api/documents/{id}/preview` | Local reference PDF if available |
| GET | `/api/documents/{id}/chunks?limit=50&offset=0` | Inspect extracted units; max limit 100 |
| POST | `/api/demo` | Import only the bundled invented examples |
| POST | `/api/demo/investment` | Import nine additional fictional investment/cross-domain examples |
| POST | `/api/ask` | Retrieve evidence or generate a cited response |
| POST | `/api/settings` | Save a key locally and confirm the project's Free tier |

Example search (no external provider request):

```sh
curl http://127.0.0.1:8765/api/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"Microscopio Laboratorio Cantidad","block":"Inventario","status":"active","mode":"local"}'
```

The UI calls categories «Categoría». The JSON/multipart field remains `block`. `all` is reserved for no category filter; `general` is shared across categories. Valid document states are `draft`, `current` and `historical`; the default query state `active` includes current and draft documents.

Uploads accept optional `project` and `document_type` (up to 120 visible characters). Ask requests accept `project` (empty means all) and `document_ids` (up to 30 opaque IDs; an empty list means all). These filters are intersected, before retrieval and before cloud permission checks. Example body:

```json
{"question":"¿Cuántos equipos se pide para Amazonía?","project":"Aurora · ficticio","status":"current","mode":"local"}
```

`answer_method` is `retrieval`, `table_extraction` or `gemini`. `request_id`, `elapsed_ms`, `retrieval_ms` and `provider_ms` explain the execution. Sources include project, document type and parsed labeled `fields` for tables. A successful local extraction returns `answered` or `conflict` with claims and exact quotations, without spending an API call. An unsupported local question returns evidence (`matches`), not an invented answer.

Generated answer states are `answered`, `partial`, `insufficient`, `conflict` and `unverified`. Retrieval and permission states distinguish `matches`, `empty_library`, `filtered` and `cloud_permission_required`. `api_called`, `cached` and `stage` identify whether the result came from local search, cache, provider or validation. A claim's `source_id` maps to the trusted source metadata supplied separately by the API.

Use invented samples when integrating or testing. Keep API keys out of command lines, URLs, issues and screenshots; configure the real key through the local password field.
