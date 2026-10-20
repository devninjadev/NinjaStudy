---
name: notion-reference-curator
description: Search and curate the user's Notion research sources. Archive papers and books in 논문 자료실 with linked 레퍼런스 원문; archive newspaper articles, social media posts, webpages, blogs and YouTube transcripts in 스크랩 자료실 with paired 스크랩 원문. Search source bodies as well as metadata, preserve provenance and coverage, and use Korean research notes and GPT anime thumbnails for academic works.
---

# Notion Reference Curator

Preserve the research-library workflow adapted from the local 연구실 에이전트 project. Read [references/workflow.md](references/workflow.md) for schema, writing and image requirements and [references/limits.md](references/limits.md) before publishing.

## Runtime selection: Codex and ChatGPT Chat

This packaged skill supports both the local CLI and the connected Notion app. Before following command examples, select the runtime that is actually available. These runtime instructions override CLI-specific steps in the older references; all source-preservation, routing, duplicate-review, visual-review and readback requirements remain binding.

- **ChatGPT Chat / no authenticated local CLI:** read [ChatGPT runtime](references/chatgpt-runtime.md) and use the connected Notion app's available tools. Do not require `ntn`, macOS, a local filesystem path, PDF Expert or Xcode. Use available Python/file tools only for offline preparation, hashes and PDF rendering. No shell is required for connector-based search and writing.
- **Codex / authenticated local CLI:** use `ntn doctor` and the bundled helpers as documented. If the CLI is absent or cannot authenticate, use the connected Notion app when it has access to the target. Preserve the same reviewed plan and reconcile any previous writes before switching transport.
- Do not switch transports to bypass a denied permission. If neither transport can access the destination, finish source inspection and prepare reviewable artifacts; report the inaccessible scope and pending writes.
- GPT visual transcription is the same in both runtimes: embedded text first, then native GPT image understanding for affected pages. It is conversation-level agent work, not a helper OCR API.
- Publication still requires the user's request to save the actual sources. Plugin installation, maintenance and capability checks authorize no reference creation.

## Default imports: one work per agent (user preference, 2026-10-20)

For requests to add/save sources to a Notion database, use **one dedicated worker agent per distinct work**, including a one-work request, whenever the host exposes delegation. This is standing authorization for source-level delegation; do not ask again. The coordinator dispatches and reconciles results; each worker owns inspection, duplicate review, notes, applicable thumbnail, paired-page publication and readback for its one work. Do not give one worker a batch or split one work's main/raw pair across writers.

Read [per-work parallel imports](references/parallel-imports.md) before dispatch. Start independent workers concurrently up to the host's available capacity, enqueue the rest, and refill a free slot immediately. Share the run's authentication/schema context, keep one-item manifests and checkpoints isolated, and reserve each work/existing page to one writer. Slow or blocked works must not delay independent ones. Preserve all existing quality and publication requirements.

Search-only requests and plugin maintenance do not invoke the import dispatcher. If delegation is unavailable, state that limitation and use the supported runtime without pretending to run parallel agents.

## Choose the destination

- Papers, scholarly preprints, books and academic reports use the existing **academic** workflow below, in `논문 자료실` with linked `레퍼런스 원문`.
- Newspaper articles, social media posts, webpages, blogs and YouTube transcripts use **scrap** mode: reading notes in `스크랩 자료실` and captured original text in the separate `스크랩 원문` DB, joined by reciprocal `스크랩 원문` / `스크랩 항목` relations. Read [references/scrap-workflow.md](references/scrap-workflow.md) when collecting, searching or archiving these sources.
- Classify from the inspected source and user's intent, not file extension, URL keywords or whether a PDF exists. A journal paper hosted on a webpage remains academic; a newspaper PDF remains a scrap. Distinguish a social post from the article it links to. If both are requested, keep separate items with their own provenance.
- A mixed request uses separate academic and scrap manifests/run directories. Do not put scraps in the academic library or its academic raw DB, or move existing records. Inspect the user-approved scrap pair instead of creating another raw DB. Skill maintenance itself does not authorize reference uploads.

## Academic outcome

- Exactly one main library entry per individual paper or book, with bibliographic metadata, a substantive Korean explanation, evidence-based evaluation, and MLA/APA citations. Never combine different works into a collection/bundle entry, even for batch uploads. Splitting long source text must not create multiple main entries for that work.
- Exactly one source-text page per work in the database linked by `🏴‍☠️ 레퍼런스 원문`, with reciprocal `📗 메인 페이지` relations. Append long text to that same page through multiple bounded requests. Never split a work into multiple source pages merely because an API request has a size limit.
- Original PDF attached inside the source page and to the main entry when permitted by its schema. Text and PDF complement each other: PDF preserves figures, equations and layout; Notion text supports reading/search.
- Place the thumbnail as the FIRST image block in the main page body, not as the Notion page cover. Preserve existing page titles unless asked to rename them. Connect the original page exactly once through the `🏴‍☠️ 레퍼런스 원문` property only, retaining the reciprocal `📗 메인 페이지` relation. Do not duplicate this navigation in either page body using URLs, page mentions, link_to_page blocks, or "원문 열기" links. Verify both relation directions and the first body block; a cover image alone is not completion. DOI, publisher and evaluation-source citations are separate from this internal-navigation rule.
- A separate approximately 16:9 anime-style thumbnail for every work, generated with the built-in GPT image generation tool. Do not share one collection cover across works, scrape substitute artwork, or use a non-GPT generator. Record actual dimensions. The user approved the generated 1672x941 originals without cropping or regeneration on 2026-09-17; record this approval with `thumbnail_size_user_approved` when using these images.
- Do not run vector embeddings, local vector indexing or the source project's indexing commands. Do not modify that project's AGENTS.md merely because it was used as a reference.

## Search both library and original text

- Whenever searching the research library, search **both `논문 자료실` and `레퍼런스 원문`**. This applies to literature discovery, research questions, concept/evidence retrieval, and duplicate checks. Do not stop after finding matches in only one database.
- Inspect library titles, bibliographic properties, summaries and research-note bodies, and also the actual source-page body text. Title/property queries alone do not search the full original text. If the available search tool cannot search page bodies, retrieve the relevant source blocks with complete pagination; for library-wide searches, cover all source pages or a verified complete full-text export/index. Do not claim a complete search when only selected bodies were checked.
- Resolve the live data sources and follow `🏴‍☠️ 레퍼런스 원문` / `📗 메인 페이지` relations to combine results by work. Use identifiers to retrieve candidates and LLM reasoning to judge relevance. Deduplicate the main entry and its original-text page into one literature result.
- Ground findings in the matched original passage when available, distinguish it from the library's summary or interpretation, and provide the relevant Notion page link and PDF page marker when present. Preserve edition, excerpt and OCR limitations. If either database or required body text is unavailable, state the unsearched scope rather than treating it as no matches.
- For search-only requests, apply the authentication and retrieval steps without running the archive/publish workflow.
- General research-source searches also cover `스크랩 자료실` metadata and actual page bodies with pagination; merge its results with the paired academic results while labeling each source type and evidentiary limits. Explicit academic-only searches can omit scraps, stating that scope. Scrap duplicate review checks its target DB and both academic databases for plausible cross-library matches; report existing matches rather than migrating them automatically.

## Standalone notes and visual tone (user preference, 2026-09-20)

- Write each explanation as a standalone account of that paper: its question, background, method, findings, contribution and limitations. Do not frame it around the current project, manuscript, upload batch or why the user collected it unless explicitly requested. Apply this to database summaries and evaluation fields as well as page bodies.
- Use moderately cute moe anime character design as the default thumbnail style (updated 2026-09-23): children through adolescents by default; vary the apparent age within this range to suit each work rather than limiting every thumbnail to teenagers. Use soft youthful faces, expressive eyes, natural anime body proportions, lively gestures and charming expressions in wholesome non-sexual scenes. Do not reinterpret natural proportions or avoidance of chibi as a request for adult characters. Use ordinary age-appropriate clothing and everyday or learning scenes; go outside the default age range only when the subject requires it. Avoid excessive deformation, chibi/SD proportions, oversized heads, extremely tiny infant/toddler-like bodies or exaggerated eyes; child characters should retain natural age-appropriate anime proportions. The character design itself should convey gentle moe appeal; bright colors alone do not satisfy this preference. Keep the paper's concept legible through the scene and props; adapt sensitive subjects respectfully.
- This explicit style preference takes precedence over older library artwork and its descriptions. Older images may inform composition or conceptual storytelling only. Identify them as existing references before displaying them; do not present them as newly generated work. Inspect every new thumbnail for the moe character design before upload and regenerate an image that misses it. Detailed visual acceptance criteria are in references/workflow.md.

## Academic workflow

1. Confirm authentication using `ntn doctor`; retrieve the live main data-source schema and follow its relation to the original-text data source. Use saved CLI credentials without reading or printing tokens. Recheck IDs from the workflow reference.
2. Inspect each actual source. Determine type, original language, edition, completeness, OCR needs, and duplicate candidates using LLM reasoning over title, author, DOI, pages and content. Exact identifiers and queries retrieve candidates; do not implement keyword-based semantic classification.
   For international literature, distinguish the language of the original body from the author's country, case-study country, and abstract language. After checking the live schema, populate `문서 작성 언어` with the original body's language. Do not infer publication dates from received/revised dates, search-engine timestamps, or PDF generation dates. Compare substantive differences between publisher HTML and PDF, retain the selected edition's content, and record discrepancies instead of silently merging rows or correcting the author's reported results.
3. Write a reviewed manifest as described below. The LLM must provide evidence and explicit uncertainty. Missing text is `missing`; an excerpt remains `excerpt`. Never present abstracts, reviews or previews as a complete source.
4. Search both databases under the search rules above and retrieve plausible existing entries before creating. Reuse a confidently matched work and preserve its existing content. For ambiguous matches, continue independent items and ask a focused question. Supply `existing_main_id` for a reviewed reuse. The upload helper does not make semantic duplicate decisions.
5. Produce Korean notes following the workflow reference, grounded in the supplied pages plus identified contextual sources. Do not claim to have read pages not inspected. Generate the GPT thumbnail and retain its actual local file path. Load the imagegen skill for execution guidance.
   Always include the four-row qualitative star-rating table used by existing library entries and an integer `importance_stars` (1-5) for the DB select. These are classification judgments, not precise bibliometric scores. Do not refuse the classification merely because exact citation metrics are unavailable. Native Notion evaluation tables must be verified after publication; plain Markdown pipe text is not a substitute.
6. Run the helper `prepare` (local only), review `plan.json`, extraction coverage and source snippets, then run `publish` only when the user requested Notion upload. Creating this skill alone is not authorization to publish references.
7. Verify the linked pages, each uploaded block's text/order, and PDF attachment. Record returned page URLs in the durable run directory. Report partial/missing sources separately, and report any uncompleted thumbnail or extraction work.

## Academic manifest and commands

Manifest: JSON object with `main_source`, `raw_source`, and `items`. Each item has its own distinct local `thumbnail` path (16:9), `key`, `title`, `authors` (array), `year`, `korean_title`, `venue`, `url`, `doi` (empty if unverified), `summary`, `claims`, `importance`, `keywords`, `apa`, `mla`, `notes` (complete Korean Markdown), `coverage` (`full`, `alternate_edition`, `excerpt`, `missing`), `evidence`, `confidence` (0..1), optional `pdf` path and `existing_main_id`. `reviewed` must be true after an LLM reviews metadata, coverage and duplicate candidates. Do not fabricate dates: a year alone is stored in notes, not as January 1.

For new academic entries, provide `importance_stars` and `evaluation_ratings`: four ordered objects with `label`, integer `stars` (1-5), and a substantive `reason`. Labels are `논문·저서의 저명성`, `저자의 저명성`, `게재 학술지·출판사의 수준`, `종합 별점평가`. Include one `## 평가` heading in `notes`; the helper inserts a native three-column Notion table there and reads back its nested rows. The last row must match `importance_stars`. Do not put pipe-table text into `notes`. Legacy manifests remain readable, but a new entry is not complete without the native table.

The existing academic manifest remains compatible without a `mode` field; `mode: "academic"` is also accepted. `mode: "scrap"` selects the separate paired scrap path and manifest described in [scrap-workflow.md](references/scrap-workflow.md).

```bash
python3 scripts/archive.py prepare --manifest /absolute/manifest.json --run-dir /absolute/run
python3 scripts/archive.py publish --manifest /absolute/manifest.json --run-dir /absolute/run
```

The local helper route requires `ntn`, Python with `pypdf`, and `pdftotext` for embedded UTF-8 text. ChatGPT Chat uses the connected Notion app and available file/PDF tools as described in the runtime reference. Render selected pages with an available PDF renderer and inspect them using GPT's native image understanding. Default extraction needs neither PDF Expert nor Apple Vision/Xcode.

## PDF extraction: embedded text first, GPT visual transcription (2026-09-29)

- Default `extraction_engine` is `native_gpt`. Extract embedded PDF text first; do not OCR every page of an already readable digital PDF. This supersedes the Apple-first/PDF Expert fallback policy.
- For scanned pages, missing text, damaged characters, or broken reading order, render **only the affected pages** and use GPT's native image understanding to transcribe and compare them. This is agent work in the conversation, not an OCR API called by the helper. Use readable resolution; enlarge important table/equation regions as needed. Do not use image generation for OCR.
- Preserve page order and original language. Transcribe rather than summarize; mark genuinely unreadable passages explicitly instead of guessing. Review names, numbers, equations and multi-column order. Nonempty text and sparse-page counts do not prove completeness. Do not render/view every page through a desktop app by default.
- Store reviewed GPT page transcripts in a JSON file bound to the original PDF hash and point the item to it with `gpt_transcript`. The helper uses these explicitly reviewed replacements and retains the embedded text separately. Empty embedded pages stop preparation with an actionable draft, including blank pages until visually confirmed. See [references/workflow.md](references/workflow.md#pdf-extraction-and-fallback) for the format.
- **Do not launch PDF Expert Computer Use as an automatic fallback.** Apple OCR and PDF Expert remain explicit legacy options only when the user specifically requests them; an old manifest selecting them is not a fresh request. No automatic Tesseract or other OCR fallback. If GPT cannot resolve a passage, record the limitation and preserve the original PDF.
- Keep the original `pdf` for attachment. Use a new run directory when changing extraction policy, source or GPT transcript; old caches are rejected. Review extraction coverage and snippets before publication, and never claim full-text completion with unresolved substantive pages.


The helper counts UTF-8 JSON bytes and UTF-16 units conservatively, splits requests and long works, checks readback, and checkpoints page IDs and attachments. It never retries an uncertain create automatically: inspect the checkpoint and remote target before resolving. For an append timeout, rerun only after examining remote content; the helper compares the entire prefix before continuing. Changed manifests require a new run directory; do not overwrite an older plan. Keep run directories outside the skill directory and source repository.
