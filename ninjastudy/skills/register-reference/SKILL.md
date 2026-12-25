---
name: register-reference
description: Register requested academic originals or web scraps in the selected Notion or Google Drive library, verify saved records, and handle explicitly requested Korean translations.
---

# Register a reference

복합 과제에서 개념·방법·검증 기준이 열려 있으면 본 작업 전에 [reframe·sharpen 적용 기준](../ninjastudy/references/refinement.md)을 한 번 적용한다. 단순 작업이나 이미 검토한 결정은 건너뛴다.

자료실 접근 전에 [계정과 위치](../install-library/references/storage.md)를 확인한다. 학술문헌은 저장소에 관계없이 [공통 해설 규격](references/workflow.md#korean-research-note)을 먼저 읽고 다섯 섹션과 평점을 작성·검증한다. Google Drive이면 [Drive 절차](../install-library/references/drive.md)를 적용하고 Notion 전용 단계는 건너뛴다.


Preserve the research-library workflow adapted from the local 연구실 에이전트 project. Read [references/workflow.md](references/workflow.md) for schema, writing and image requirements and [references/limits.md](references/limits.md) before publishing.

## Requested Korean translations

For an explicit request such as “이 논문 번역해줘”, “한국어 번역본을 올려줘”, or a combined request to register and translate a work, follow [Korean reference translation](references/korean-translation.md). This route applies to an already registered work as well as a new import. A library import, Korean research note, summary, or plugin maintenance request alone does not start a translation. For a full translation, the coordinator dispatches parallel translators and independent proofreaders. The one-worker-per-work rule governs registration only. Honor an explicitly different language, excerpt, or delivery destination.

## Mandatory execution order for Notion academic imports

These checks apply to both the coordinator and the worker. The coordinator may share verified evidence with the worker. A plugin-only repair, inspection, or test never starts or resumes a live import.

1. Select transport before the first Notion operation. On a host with a shell, run `command -v ntn`. If found, run `ntn doctor` and attempt a read-only CLI request against the intended database. Use the CLI throughout when that read succeeds. A zero doctor exit code alone does not establish authentication. Record the concrete reason before using the connector when CLI is missing or unauthenticated. Do not bypass a permission denial.
2. Before creating either page, read references/workflow.md and references/limits.md and inspect a well-formed entry if the selected library has one. In an empty library use the documented schema and note format for the first entry. Prepare the complete source, metadata and Korean body. Require these sections in order: 논문 개요, 논문 설명, 평가, 종합 평가, Citation. 평가 must be a native Notion table with the four named criteria in workflow.md, each with a star rating and a specific reason. Include both MLA and APA. Check the required writable bibliographic and assessment properties individually. An unavailable property must be reported explicitly.
3. Before creating either page, prepare the paper-specific thumbnail via [host routing](references/thumbnails.md), inspect the actual image and record its dimensions; ensure the artifact is accessible for upload. A prompt, an outstanding tool call or a worker's progress report cannot satisfy this check. Do not publish a placeholder pair while waiting.
For Notion research notes, use flat lists and simple inline bold, italic, code or HTTPS links. Avoid nested markup. When writing blocks directly, use native list types, text annotations and links. Check the rendered text for visible Markdown delimiters and verify the intended formatting on readback. Preserve literal notation and source text.

4. After publication, read both pages back. Verify that the very first main body block is the uploaded image, the five sections occur in order, the evaluation is an actual table with four rated rows, both citations and required properties are present, and the original text, PDF and reciprocal relation resolve. If verification fails, repair the existing pair and recheck, or report the exact outstanding item. Mark a work complete only from this readback. The coordinator must inspect the evidence before reporting success.

## Runtime selection across hosts

This packaged skill supports both the local CLI and the connected Notion app. Before following command examples, select the runtime that is actually available. These runtime instructions override CLI-specific steps in the older references; all source-preservation, routing, duplicate-review, visual-review and readback requirements remain binding.

- **ChatGPT Chat / no authenticated local CLI:** read [ChatGPT runtime](references/chatgpt-runtime.md) and use the connected Notion app's available tools. Do not require `ntn`, macOS, a local filesystem path, PDF Expert or Xcode. Use available Python/file tools only for offline preparation, hashes and PDF rendering. No shell is required for connector-based search and writing.
- **Codex, Antigravity, Claude Code or Hermes / authenticated local CLI:** use `ntn doctor` and the bundled helpers as documented. If the CLI is absent or cannot authenticate, use the connected Notion app when it has access to the target. Preserve the same reviewed plan and reconcile any previous writes before switching transport.
- Do not switch transports to bypass a denied permission. If neither transport can access the destination, finish source inspection and prepare reviewable artifacts; report the inaccessible scope and pending writes.
- For all hosts, GPT vision examples below refer to the active host’s native visual inspection. Preserve legacy JSON keys for compatibility and identify the actual reviewer in the receipt. If unavailable, stop affected transcription. Use embedded text first, then native image understanding for affected pages. It is conversation-level agent work, not a helper OCR API.
- Publication still requires the user's request to save the actual sources. Plugin installation, maintenance and capability checks authorize no reference creation.

## Full text required before academic registration (user instruction, 2026-11-04)

- Inspect and secure the complete text of the intended academic work before any reference-library mutation. An abstract, bibliographic record, review, preview, excerpt or summary of the work does not satisfy this requirement. Complete publisher HTML is acceptable; a PDF link or filename alone is not evidence of access or completeness.
- If the full text cannot be obtained, mark that work **failed: full text unavailable** (`전문 미확보로 등록 실패`) and tell the user its title, verified identifying details, source URL and concrete access/completeness problem. Do not count it as registered, reused or partially successful. Report failures in the chat/run ledger, without creating a reference record to hold the failure.
- For a failed work, create neither a main entry in `논문 자료실` nor a page in `레퍼런스 원문`. Do not attach abstracts/excerpts, add source-page relations, upload files/thumbnails, or update an existing entry as a substitute for full text. Existing records remain untouched; this prospective rule does not authorize retrospective deletion.
- Apply the gate in Codex, ChatGPT and every worker before generating publication assets or writing either side of a pair, including reuse and resumed runs. Continue independent works whose complete text is available. A later user-supplied full text can reopen the failed work after completeness and duplicate review.
- Only reviewed `full` or `alternate_edition` coverage is eligible for academic publication. `alternate_edition` must be a complete inspected edition of the intended work with its differences disclosed; do not relabel an abstract, abridgment or official summary as an alternate edition. `excerpt` and `missing` describe failed acquisition only and must stay out of publication manifests. A separately requested summary document is its own source, never a substitute for the underlying work.
- This rule supersedes older instructions allowing bibliographic-only or incomplete-source registration. Search-only discovery may still report incomplete candidates with their limits; it creates no library entries. Scrap mode retains its separate capture rules.

## Default imports: one work per agent (user preference, 2026-10-20)

For requests to add/save sources to a Notion database, use **one dedicated worker agent per distinct work**, including a one-work request, whenever the host exposes delegation. This is standing authorization for source-level delegation; do not ask again. The coordinator dispatches and reconciles results; each worker owns inspection, duplicate review, notes, applicable thumbnail, paired-page publication and readback for its one work. Do not give one worker a batch or split one work's main/raw pair across writers.

Read [per-work parallel imports](references/parallel-imports.md) before dispatch. Start independent workers concurrently up to the host's available capacity, enqueue the rest, and refill a free slot immediately. Share the run's authentication/schema context, keep one-item manifests and checkpoints isolated, and reserve each work/existing page to one writer. Slow or blocked works must not delay independent ones. Preserve all existing quality and publication requirements.

Search-only requests and plugin maintenance do not invoke the import dispatcher. If delegation is unavailable, state that limitation and use the supported runtime without pretending to run parallel agents.

## Locate the library

Use the read-only discovery steps in [install-library](../install-library/SKILL.md). In Codex run `python3 scripts/library.py` from this skill, with `--root-page <page-id-or-url>` when the user selected a specific root. Use its `root_page` and the returned database/data-source IDs throughout the run. Search and registration do not create missing infrastructure. If a destination cannot be identified, report the missing role or ask which matching root to use. Scope every worker to the same root.

## Choose the destination

- Papers, scholarly preprints, books and academic reports use the existing **academic** workflow below, in `논문 자료실` with linked `레퍼런스 원문`.
- Newspaper articles, social media posts, webpages, blogs and YouTube transcripts use **scrap** mode: reading notes in `스크랩 자료실` and captured original text in the separate `스크랩 원문` DB, joined by reciprocal `스크랩 원문` / `스크랩 항목` relations. Read [references/scrap-workflow.md](references/scrap-workflow.md) when collecting, searching or archiving these sources.
- Classify from the inspected source and user's intent, not file extension, URL keywords or whether a PDF exists. A journal paper hosted on a webpage remains academic; a newspaper PDF remains a scrap. Distinguish a social post from the article it links to. If both are requested, keep separate items with their own provenance.
- A mixed request uses separate academic and scrap manifests/run directories. Do not put scraps in the academic library or its academic raw DB, or move existing records. Inspect the user-approved scrap pair instead of creating another raw DB. Skill maintenance itself does not authorize reference uploads.

## Academic author relations

Academic author credits are page relations. Inspect the live `저자` relation, follow its target data source, and query the title property for each credited person or organization. Reuse the verified page for the same author, create a missing author once, and preserve byline order and existing links. When names collide or identity is uncertain, resolve from the work and existing author pages before writing. Never write author names as select options. The coordinator serializes shared-author resolution across parallel workers; workers may use the reviewed name-to-page-ID mapping. Verify every author ID from the saved work, including paginated relation values. A missing permission, ambiguous identity or truncated read blocks completion.

## Academic outcome

- Exactly one main library entry per individual paper or book, with bibliographic metadata, a substantive Korean explanation, evidence-based evaluation, and MLA/APA citations. Never combine different works into a collection/bundle entry, even for batch uploads. Splitting long source text must not create multiple main entries for that work.
- Exactly one source-text page per work in the database linked by the [verified forward relation](references/workflow.md), with reciprocal `📗 메인 페이지` relations. Append long text to that same page through multiple bounded requests. Never split a work into multiple source pages merely because an API request has a size limit.
- Original PDF attached inside the source page and to the main entry when permitted by its schema. Text and PDF complement each other: PDF preserves figures, equations and layout; Notion text supports reading/search.
- Place the thumbnail as the FIRST image block in the main page body, not as the Notion page cover. Preserve existing page titles unless asked to rename them. Connect the original page exactly once through that verified forward relation, retaining the reciprocal `📗 메인 페이지` relation. Do not duplicate this navigation in either page body using URLs, page mentions, link_to_page blocks, or "원문 열기" links. Verify both relation directions and the first body block; a cover image alone is not completion. DOI, publisher and evaluation-source citations are separate from this internal-navigation rule.
- Follow [host thumbnail rules](references/thumbnails.md) for each paper, including rights review, dimensions and upload.
- Do not run vector embeddings, local vector indexing or the source project's indexing commands. Do not modify that project's AGENTS.md merely because it was used as a reference.

## Search and duplicate review

Use the [library search rules](references/library-search.md) for discovery and duplicate review. For search-only requests, open [search-references](../search-references/SKILL.md).

## Standalone notes and visual tone (user preference, 2026-09-20)

- Write each explanation as a standalone account of that paper: its question, background, method, findings, contribution and limitations. Do not frame it around the current project, manuscript, upload batch or why the user collected it unless explicitly requested. Apply this to database summaries and evaluation fields as well as page bodies.
- For GPT and Gemini generation only, use moderately cute moe anime character design as the default thumbnail style (updated 2026-09-23): children through adolescents by default; vary the apparent age within this range to suit each work rather than limiting every thumbnail to teenagers. Use soft youthful faces, expressive eyes, natural anime body proportions, lively gestures and charming expressions in wholesome non-sexual scenes. Do not reinterpret natural proportions or avoidance of chibi as a request for adult characters. Use ordinary age-appropriate clothing and everyday or learning scenes; go outside the default age range only when the subject requires it. Avoid excessive deformation, chibi/SD proportions, oversized heads, extremely tiny infant/toddler-like bodies or exaggerated eyes; child characters should retain natural age-appropriate anime proportions. The character design itself should convey gentle moe appeal; bright colors alone do not satisfy this preference. Keep the paper's concept legible through the scene and props; adapt sensitive subjects respectfully.
- This explicit style preference takes precedence over older library artwork and its descriptions. Older images may inform composition or conceptual storytelling only. Identify them as existing references before displaying them; do not present them as newly generated work. Inspect every newly generated thumbnail for the moe character design before upload and regenerate an image that misses it. Detailed visual acceptance criteria are in references/workflow.md.

## Academic workflow

1. Confirm authentication using `ntn doctor`; retrieve the live main data-source schema and follow its relation to the original-text data source. Use saved CLI credentials without reading or printing tokens. Recheck IDs from the workflow reference.
2. Inspect each actual source. Determine type, original language, edition, completeness, OCR needs, and duplicate candidates using LLM reasoning over title, author, DOI, pages and content. Exact identifiers and queries retrieve candidates; do not implement keyword-based semantic classification.
   For international literature, distinguish the language of the original body from the author's country, case-study country, and abstract language. After checking the live schema, populate `문서 작성 언어` with the original body's language. Do not infer publication dates from received/revised dates, search-engine timestamps, or PDF generation dates. Compare substantive differences between publisher HTML and PDF, retain the selected edition's content, and record discrepancies instead of silently merging rows or correcting the author's reported results.
3. Apply the full-text gate before preparing any publication manifest or asset. If only metadata, an abstract, excerpt or summary is available, report `전문 미확보로 등록 실패` and stop that work without library writes. For complete sources, write a reviewed manifest with evidence of the inspected edition and completeness; never present abstracts, reviews or previews as a complete source.
4. Search both databases under the [library search rules](references/library-search.md) and retrieve plausible existing entries before creating. Reuse a confidently matched work and preserve its existing content. For ambiguous matches, continue independent items and ask a focused question. Supply `existing_main_id` for a reviewed reuse. The upload helper does not make semantic duplicate decisions.
5. Produce Korean notes about the work being registered from the inspected source. For contextual research claims, cite only evidence verified under the [registered evidence rules](references/registered-evidence.md). Verify bibliographic metadata as directed by the workflow reference. Use the reviewed host thumbnail and retain the actual artifact.
   Always include the four-row qualitative star-rating table used by existing library entries and an integer `importance_stars` (1-5) for the DB select. These are classification judgments, not precise bibliometric scores. Do not refuse the classification merely because exact citation metrics are unavailable. Native Notion evaluation tables must be verified after publication; plain Markdown pipe text is not a substitute.
6. Run the helper `prepare` (local only), review `plan.json`, extraction coverage and source snippets, then run `publish` only when the user requested Notion upload. Creating this skill alone is not authorization to publish references.
7. Verify the linked pages, each uploaded block's text/order, and PDF attachment. Record returned page URLs in the durable run directory. Report failed full-text acquisition separately with the reason and confirmation that no reference entry/page was created or linked; distinguish any later publication/verification failures.

## Academic manifest and commands

Manifest: JSON object with `root_page` from discovery and `items`. Before publishing, include the reviewed `main_source`, `raw_source` and `author_source` data source IDs returned by discovery. Resolve the same library on publish and stop on any mismatch. Earlier manifests without `root_page` can retain their existing main and raw source pins. Offline preparation remains available. Each item has its own distinct local `thumbnail` path (16:9), `key`, `title`, `authors` (array), `year`, `korean_title`, `venue`, `url`, `doi` (empty if unverified), `summary`, `claims`, `importance`, `keywords`, `apa`, `mla`, `notes` (complete Korean Markdown), `coverage` (`full`, `alternate_edition`, `excerpt`, `missing`), `evidence`, `confidence` (0..1), optional `pdf` path and `existing_main_id`. `reviewed` must be true after an LLM reviews metadata, coverage and duplicate candidates. Do not fabricate dates: a year alone is stored in notes, not as January 1.

For publication, `coverage` must be `full` or a complete inspected `alternate_edition`. The local helper rejects `excerpt` and `missing` before preparation or any Notion call, including old cached plans and reuse. Keep failed acquisition in a separate local run ledger/chat report, not in `items`. The helper validates declared coverage; the agent must inspect the source to justify that declaration.

For new academic entries, provide `importance_stars` and `evaluation_ratings`: four ordered objects with `label`, integer `stars` (1-5), and a substantive `reason`. Labels are `논문·저서의 저명성`, `저자의 저명성`, `게재 학술지·출판사의 수준`, `종합 별점평가`. Include one `## 평가` heading in `notes`; the helper inserts a native three-column Notion table there and reads back its nested rows. The last row must match `importance_stars`. Do not put pipe-table text into `notes`. Old manifests must also pass the current full-text gate; a new entry is not complete without the native table.

The existing academic manifest remains compatible without a `mode` field; `mode: "academic"` is also accepted. `mode: "scrap"` selects the separate paired scrap path and manifest described in [scrap-workflow.md](references/scrap-workflow.md).

```bash
python3 scripts/archive.py prepare --manifest /absolute/manifest.json --run-dir /absolute/run
python3 scripts/archive.py publish --manifest /absolute/manifest.json --run-dir /absolute/run
```

The local helper route requires `ntn`, Python with `pypdf`, and `pdftotext` for embedded UTF-8 text. ChatGPT Chat uses the connected Notion app and available file/PDF tools as described in the runtime reference. Render selected pages with an available PDF renderer and inspect them using GPT's native image understanding. Default extraction needs neither PDF Expert nor Apple Vision/Xcode.

## PDF extraction: embedded text first, GPT visual transcription (2026-09-29)

On every host, inspect rendered originals for each pending page. The draft lists private-use and replacement characters by code point and count in each affected page's `glyph_issues`. Compare every occurrence, including spaces and inequalities. Supply complete corrected pages via `gpt_transcript` (shared field name across hosts) and prepare in a fresh directory. Never guess or globally replace font codes. If visual review is unavailable, stop and report the pages. Check formulas visually even when no flags appear.

- Default `extraction_engine` is `native_gpt`. Extract embedded PDF text first; do not OCR every page of an already readable digital PDF. This supersedes the Apple-first/PDF Expert fallback policy.
- For scanned pages, missing text, damaged characters, or broken reading order, render **only the affected pages** and use GPT's native image understanding to transcribe and compare them. This is agent work in the conversation, not an OCR API called by the helper. Use readable resolution; enlarge important table/equation regions as needed. Do not use image generation for OCR.
- Preserve page order and original language. Transcribe rather than summarize; mark genuinely unreadable passages explicitly instead of guessing. Review names, numbers, equations and multi-column order. Nonempty text and sparse-page counts do not prove completeness. Do not render/view every page through a desktop app by default.
- Store reviewed GPT page transcripts in a JSON file bound to the original PDF hash and point the item to it with `gpt_transcript`. The helper uses these explicitly reviewed replacements and retains the embedded text separately. Empty embedded pages stop preparation with an actionable draft, including blank pages until visually confirmed. See [references/workflow.md](references/workflow.md#pdf-extraction-and-fallback) for the format.
- **Do not launch PDF Expert Computer Use as an automatic fallback.** Apple OCR and PDF Expert remain explicit legacy options only when the user specifically requests them; an old manifest selecting them is not a fresh request. No automatic Tesseract or other OCR fallback. If GPT cannot resolve a passage, record the limitation and preserve the original PDF.
- Keep the original `pdf` for attachment. Use a new run directory when changing extraction policy, source or GPT transcript; old caches are rejected. Review extraction coverage and snippets before publication, and never claim full-text completion with unresolved substantive pages.


The helper counts UTF-8 JSON bytes and UTF-16 units conservatively, splits requests and long works, checks readback, and checkpoints page IDs and attachments. It never retries an uncertain create automatically: inspect the checkpoint and remote target before resolving. For an append timeout, rerun only after examining remote content; the helper compares the entire prefix before continuing. Changed manifests require a new run directory; do not overwrite an older plan. Keep run directories outside the skill directory and source repository.
