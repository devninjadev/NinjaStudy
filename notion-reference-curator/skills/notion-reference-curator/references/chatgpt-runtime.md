# ChatGPT Chat and connected Notion app

Use this route when the local authenticated `ntn` CLI is unavailable. It is a transport adaptation of the academic and scrap workflows, not permission to change their destinations, preservation rules or completeness standards. The packaged plugin declares the verified Notion app as a required dependency; the user must connect an account with access to the intended databases.

## Per-work delegation

For database additions, apply the [per-work parallel import policy](parallel-imports.md): one dedicated worker per work when the host exposes delegation. The coordinator resolves this connection's capabilities and schema once, shares that context, and reserves each work/page pair to one writer. Workers use isolated checkpoints and own both pages through readback. If ChatGPT Chat exposes no delegation tools, say so and follow the supported connector workflow; plugin installation does not add a delegation capability.

## Resolve capabilities and destinations

1. Discover the connected Notion tools in the current conversation. Tool names vary by host; select by the current tool descriptions, not a hard-coded namespace. If `get_tool_access` is exposed, call it and respect the access map and parameter restrictions. If it is not exposed, a successful `fetch` confirms access only to the requested entity, not to all tools or all sources.
2. Use `fetch` on the academic database ID in `workflow.md`, then follow the returned data-source URLs and the `🏴‍☠️ 레퍼런스 원문` / `📗 메인 페이지` schema. For scraps, fetch both confirmed databases in `scrap-workflow.md` and verify `스크랩 원문` / `스크랩 항목`. A database may contain several linked data sources: use the selected source's exact ID as a creation parent, never the first source by position.
3. Read the connection's current `notion://docs/enhanced-markdown-spec` through Notion `fetch` before preparing writes. Use the tool's property representation and the inspected live schema; connector properties are not raw REST API property objects. Preserve all unrelated relations and file attachments; never write rollups or system-managed properties.
4. Available operations can include `fetch`, `ai_search`/`search`, `query_data_sources`, `create_pages`, `update_page`, `create_attachment`, `create_file_upload`, `download_attachment`, and `get_async_task`. Do not invent a missing tool or parameter. Only the available authenticated tools carry authority to Notion; no local token or cookie extraction is needed.

## Search, body coverage and duplicates

- Select `ai_search` when live access says it is available; otherwise use `search`. When access discovery is unavailable, follow the exposed search tool's guidance and returned access/fallback notices. Exact identifiers retrieve candidates; the agent reviews their content and edition to judge identity and relevance.
- Search both academic data sources. General source research also searches the scrap main and raw pair. Fetch every candidate main page and linked original page; report metadata-only results separately from evidence in the actual original text. Quote or cite an inspected passage and its original PDF page when known.
- Queries over titles/properties do not search page bodies. Search snippets are retrieval leads, not proof of complete text coverage. Inspect `truncated`, `unknown_block_count`, `unknown_block_ids` and any continuation links on fetched pages. Follow exposed continuations, page/block URLs and pagination before claiming full body coverage. If there is no complete retrieval path, state the exact unsearched scope.
- To claim a library-wide scan, enumerate all relevant source pages with a supported query/view or complete export and retrieve their bodies. In view mode use the exact returned `view://` URL and follow `has_more` / `next_cursor` as `start_cursor`, including empty bounded results. A ranked search result list is not a complete inventory. SQL can enumerate metadata only; use columns and tables from the fetched schema and bound parameters. Do not assume generic columns or treat lossy SQL rich text as corruption.
- Before creation, inspect plausible duplicates across the required pairs. Reuse a confidently matched work and preserve its content. Immediately recheck exact identifiers and any reviewed existing IDs before writing. Record uncertainty rather than automatically overwriting, moving or merging records.

## Source inspection, PDF text and GPT visual transcription

Inspect the actual supplied source, original language, edition and pages. Preserve original bytes when files are available. A file reference or excerpt supplied by the host does not prove that its complete PDF has been inspected.

Prefer embedded PDF text. If Python/file access is available, `pypdf` can extract embedded text and an available renderer can create page images; use `pdftotext` when it is actually installed. The bundled CLI helper still requires `pdftotext`; if that executable is absent, perform offline extraction and connector preparation directly rather than pretending the helper ran. Rendering is not OCR.

For scanned, empty, damaged or reordered pages, inspect only the affected page images using native GPT image understanding. Transcribe the complete replacement page in original reading order, review names, numbers, columns, tables and equations, and mark genuinely unreadable spans. Save hash-bound reviewed `gpt_transcript` JSON as specified in `workflow.md` when the original PDF and writable file runtime are available. Never invent a hash or mark a page reviewed without visual comparison. If hashes or complete images cannot be obtained, record that limit; do not label unresolved substantial pages `full`.

Do not call image generation for OCR. No automatic Apple OCR, PDF Expert, Tesseract or paid OCR fallback. Keep the original PDF; extracted text complements its geometry, figures and equations.

## Prepare reviewable artifacts before writing

Use the original manifest contracts for academic and scrap mode. Keep the modes in separate run directories when a file runtime is available. Preserve the reviewed manifest, original-language capture, hashes, page coverage, source evidence, intended properties and body order. The original helper `prepare` can be used offline when its dependencies are present; its `publish` path is CLI-only and must not be run in an unauthenticated ChatGPT environment.

For connector publishing, save a reviewed plan and a checkpointed `receipt.json` in the available file runtime. If no durable file runtime exists, preserve the exact plan and returned IDs in the conversation, disclose the lack of durable checkpoints, and reconcile remote state before any resumed write. Do not invent an `/absolute/path` when no file was written.

Academic notes retain the standalone Korean explanation, MLA/APA citations, original-body language, four qualitative ratings and integer `importance_stars`. Use the currently documented native table markup, with three columns and the header plus four ordered evaluation rows. A pipe table, screenshot or prose list is not a verified native Notion evaluation table. Escape source text as needed so markup does not silently change mathematical symbols or create links/blocks. Store bibliographic and source text separately from analysis.

Generate one approximately 16:9 thumbnail per academic work using the host's built-in GPT image-generation capability. Apply all visual criteria in `workflow.md`, inspect the actual output and record real dimensions. If that tool is not exposed, report the thumbnail step as pending; an instruction in the plugin cannot enable an unavailable tool. Do not depend on a separate locally installed `imagegen` skill in ChatGPT: use built-in generation guidance. Do not substitute another image provider. Scrap mode does not acquire academic thumbnails or star tables.

## Files and thumbnails through the connector

- For a small exact UTF-8 scrap capture, `create_attachment` may accept `content` and `filename` (currently up to 200 KiB). Retain the returned file upload ID and Markdown source, attach it promptly to the raw page, then use `download_attachment` when available to compare the returned content with the original, including a byte hash when local files exist.
- For an original PDF or generated image present as local bytes, use `create_file_upload` when exposed. Follow its actual short-lived upload URL, headers and single multipart POST instructions using an available authorized HTTP/file transport. Current single-part support is up to 20 MiB and the workspace cap still applies. No token export, secret logging or cross-integration upload-ID substitution.
- `create_attachment` with `source_url` requires an actual direct publicly reachable HTTPS file URL satisfying the live tool's restrictions. Do not publish a private document to make this route work. For an existing upload ID use only one owned by this same integration and already uploaded. Never treat a `sandbox:` link, local path, data URL or inaccessible ChatGPT download link as a Notion file source.
- Use the returned `markdown_source` / `suggested_markdown` in the page body as directed by the upload response and current Notion Markdown specification. For an image, verify it becomes the first image block in the main body; a generic file block or cover is not a thumbnail. Attach the unchanged original PDF to the raw page and the main file property when permitted. Read the current property upload representation before writing it.
- Do not store an expiring URL as a permanent external image. A signed URL that was successfully imported into a Notion-owned file is distinct from leaving that URL as an external reference; verify the resulting attachment.
- If a needed upload, multipart flow, authorized HTTP transport or binary readback is unavailable, complete independent preparation, report that specific step as pending, and leave the item incomplete. Do not replace an original PDF with a summary or claim file verification from the filename alone.

## Publish and read back

1. Publish only when the user asked to save the actual sources. Search-only and plugin-maintenance requests cause no reference writes.
2. Inspect the destination and existing item before each mutation. Checkpoint `create: pending` before a create when possible; capture returned page IDs immediately. A timeout, uncertain create or append requires remote inspection, not a retry. Never create a replacement page just because the first request's result is unknown.
3. Use `create_pages` with the confirmed `data_source_id` and exact live properties. Academic works and captured scraps each have one main and one raw page; do not create an empty raw placeholder for missing text. Preserve existing titles, notes, assets and links when reusing records.
4. Create the reviewed main body with its thumbnail first for academic mode; put original text and the original attachment in the raw page. Use the reciprocal relation properties for navigation. Do not add internal page links or mentions to the body. Relations may auto-populate their inverse; read both pages and verify rather than inserting duplicates.
5. Append bounded original-text chunks to that same raw page using the supported append/insert operation. Preserve order and page markers, keep within the live tool/API limits, and confirm the intended prefix before resuming. Do not add summaries or silently normalize words into the source body. If the connector cannot return a complete body for verification, record that scope as unverified even when creation succeeded.
6. For asynchronous results, retain the returned task ID, follow the indicated backoff and use `get_async_task` until success or failure before taking dependent actions. An accepted job is not a saved page receipt.
7. Fetch both pages after structural writes. Verify metadata, complete intended body order, source coverage, both relation directions, preserved old content, thumbnail placement, native table rows, and original attachment. Retrieve/download attachments through supported tools for hash comparison when possible. Verification of body text and verification of PDF bytes are separate claims.
8. The final receipt identifies runtime/transport, created vs reused pages, their URLs, input hashes where measured, inspected PDF/GPT page numbers, coverage, relations, body/file/thumbnail/table checks, and unresolved limits. Keep `verified`, `raw_verified`, `raw_file_verified`, `relation_verified` and coverage honest; mark a check false or unavailable if it was not completed.

Plugin installation and account creation do not prove a live archival run. A read-only database fetch proves only the recorded schema/read access. Preserve this distinction in reports.
