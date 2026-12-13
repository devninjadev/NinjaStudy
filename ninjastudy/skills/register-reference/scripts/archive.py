"""Prepare lossless text batches, then archive reviewed references through ntn."""
import argparse
import fcntl
import hashlib
import json
import mimetypes
import re
import subprocess
import tempfile
import time
from pathlib import Path
import library
from pdf_extract import glyph_issues, VERSION as EXTRACTION_VERSION, identity as extraction_identity

VERSION = "2025-09-03"


def encoded(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()


def save(path, obj):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(encoded(obj))
    tmp.replace(path)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def split_text(text, limit=1800):
    # UTF-16 counting is conservative for APIs counting astral characters twice.
    out, current, units = [], [], 0
    for char in text:
        n = len(char.encode("utf-16-le")) // 2
        if units + n > limit:
            out.append("".join(current))
            current, units = [], 0
        current.append(char)
        units += n
    if current:
        out.append("".join(current))
    return out


def rich(text):
    result = [{"type": "text", "text": {"content": s}} for s in split_text(text)]
    if len(result) > 100:
        raise ValueError("Property exceeds 100 rich-text objects; move it into body")
    return result


def block(text, kind="paragraph"):
    return {"object": "block", "type": kind, kind: {"rich_text": rich(text)}}


def blocks(text):
    return [block(s) for s in split_text(text)]


RATING_LABELS = ("논문·저서의 저명성", "저자의 저명성", "게재 학술지·출판사의 수준", "종합 별점평가")


INLINE = re.compile(
    r"(?P<code>`[^`]+`)|(?P<bold>\*\*[^*]+\*\*)|"
    r"(?P<italic>(?<![\w*])\*[^\s*](?:[^*]*?[^\s*])?\*(?![A-Za-z0-9_*]))|"
    r"(?P<link>\[[^\]]+\]\(https?://[^\s()]+\))"
)


def note_rich(text):
    spans = []
    start = 0
    for match in INLINE.finditer(text):
        spans.extend(rich(text[start:match.start()]))
        style, token = match.lastgroup, match.group()
        if style == "link":
            label, url = token[1:-1].split("](", 1)
            pieces = rich(label)
            for span in pieces:
                span["text"]["link"] = {"url": url}
        else:
            width = 2 if style == "bold" else 1
            pieces = rich(token[width:-width])
            for span in pieces:
                span["annotations"] = {style: True}
        spans.extend(pieces)
        start = match.end()
    spans.extend(rich(text[start:]))
    if len(spans) > 100:
        raise ValueError("Split the note line into fewer than 100 formatted runs")
    return spans


def rating_table(ratings):
    if [r.get("label") for r in ratings] != list(RATING_LABELS):
        raise ValueError("Evaluation must contain the four ordered rating labels")
    rows = [["평가 항목", "별점", "판단 근거"]]
    for r in ratings:
        if type(r.get("stars")) is not int or not 1 <= r["stars"] <= 5 or not r.get("reason", "").strip():
            raise ValueError("Each evaluation requires 1-5 stars and a reason")
        rows.append([r["label"], "★" * r["stars"], r["reason"]])
    return {"object": "block", "type": "table", "table": {
        "table_width": 3, "has_column_header": True, "has_row_header": False,
        "children": [{"object": "block", "type": "table_row", "table_row": {"cells": [note_rich(c) for c in row]}} for row in rows]}}


def note_blocks(text, ratings=None):
    result = []
    next_number = 1
    inserted = False
    for line in text.splitlines():
        if not line.strip():
            continue
        kind = "paragraph"
        for prefix, heading in [("### ", "heading_3"), ("## ", "heading_2"), ("# ", "heading_1"), ("- ", "bulleted_list_item")]:
            if line.startswith(prefix):
                line, kind = line[len(prefix):], heading
                break
        marker = re.match(r"^\s*([-+] |\d+\. )", line) if kind == "paragraph" else None
        if marker and marker[1] in ("- ", "+ ", f"{next_number}. "):
            kind = "numbered_list_item" if marker[1][0].isdigit() else "bulleted_list_item"
            line = line[marker.end():]
        next_number = next_number + 1 if kind == "numbered_list_item" else 1
        result.append({"object": "block", "type": kind, kind: {"rich_text": note_rich(line)}})
        if ratings and kind.startswith("heading_") and line == "평가":
            if inserted:
                raise ValueError("Evaluation heading must be unique")
            result.append(rating_table(ratings))
            inserted = True
    if ratings and not inserted:
        raise ValueError("Native ratings require a heading named 평가")
    return result


def batches(items):
    batch = []
    for item in items:
        trial = batch + [item]
        if len(trial) > 50 or len(encoded({"children": trial})) > 400000:
            if not batch:
                raise ValueError("Single block exceeds request budget")
            yield batch
            batch = [item]
        else:
            batch = trial
    if batch:
        if len(encoded({"children": batch})) > 400000:
            raise ValueError("Single block exceeds request budget")
        yield batch


def parts(items):
    # A work has one source page; only HTTP requests are split by batches().
    if items:
        yield items


def api(path, method="GET", body=None, file=None):
    if body is not None and len(encoded(body)) > 400000:
        raise ValueError("Request exceeds conservative byte budget")
    cmd = ["ntn", "api", path, "-X", method, "--notion-version", VERSION]
    if body is not None:
        cmd += ["--data", "@-"]
    if file is not None:
        cmd += ["--file", str(file)]
    p = subprocess.run(cmd, input=encoded(body) if body is not None else None,
                       capture_output=True, timeout=240)
    if p.returncode:
        raise RuntimeError(f"{method} {path}: {p.stderr.decode()[:1500]}; reconcile before retry")
    result = json.loads(p.stdout)
    if result.get("object") == "error":
        raise RuntimeError(str(result))
    time.sleep(.4)
    return result


def author_directory(main_schema):
    prop = main_schema["properties"]["저자"]
    if prop["type"] != "relation":
        raise ValueError("Expected a 저자 relation to the author directory")
    source_id = prop["relation"]["data_source_id"]
    schema = api("v1/data_sources/" + source_id)
    title_key = next(p["id"] for p in schema["properties"].values() if p["type"] == "title")
    return source_id, title_key


def resolve_author(directory, name):
    source_id, title_key = directory
    # Separate per-work processes on this host may share a new author.
    lock_key = digest(encoded([source_id, name.casefold()]))
    lock_dir = Path(tempfile.gettempdir()) / "notion-reference-curator-authors"
    lock_dir.mkdir(mode=0o700, exist_ok=True)
    with (lock_dir / lock_key).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        query = {"filter": {"property": title_key, "title": {"equals": name}}, "page_size": 2}
        result = api(f"v1/data_sources/{source_id}/query", "POST", query)
        rows = result["results"]
        if len(rows) > 1 or result.get("has_more"):
            raise ValueError(f"Multiple author pages match {name}. Resolve identity before publishing.")
        if rows:
            return rows[0]["id"]
        body = {"parent": {"data_source_id": source_id}, "properties": {title_key: {"title": rich(name)}}}
        return api("v1/pages", "POST", body)["id"]


def linked_author_ids(page):
    return linked_relation_ids(page, "저자")


def linked_relation_ids(page, name):
    prop = page["properties"][name]
    if not prop.get("has_more"):
        return [item["id"] for item in prop["relation"]]
    path = f"v1/pages/{page['id']}/properties/{prop['id']}?page_size=100"
    result = api(path)
    ids = [item["relation"]["id"] for item in result["results"]]
    while result.get("has_more"):
        result = api(path + "&start_cursor=" + result["next_cursor"])
        ids.extend(item["relation"]["id"] for item in result["results"])
    return ids


def raw_receipt_pages(state, key):
    prefix = key + ":raw:"
    return {
        int(part): page_id
        for name, page_id in state.items()
        if name.startswith(prefix)
        and (part := name[len(prefix):]).isascii()
        and part.isdecimal()
        and not part.startswith("0")
    }


def trashed(page):
    return page.get("in_trash") or page.get("archived")


def page_in_source(page_id, source_id):
    page = api("v1/pages/" + library.uid(page_id))
    parent = page["parent"].get("data_source_id")
    if not parent or library.uid(parent) != library.uid(source_id):
        raise ValueError(f"Existing page {page_id} does not belong to this library")
    return page


def raw_page_for_work(page_id, raw_source, main_id, *, allow_trashed=False):
    page = page_in_source(page_id, raw_source)
    if trashed(page) and not allow_trashed:
        raise ValueError(f"Existing original {page_id} is in trash")
    owners = {library.uid(owner) for owner in linked_relation_ids(page, "📗 메인 페이지")}
    if not main_id or (owners != {library.uid(main_id)} and (owners or not trashed(page))):
        raise ValueError(f"Existing original {page_id} does not belong to this work")
    return page


def retire_surplus_originals(state, key, main_id, main_source, raw_source, active_ids, journal_path):
    retired_key = key + ":retired_source_pages"
    retired = state.get(retired_key, [])
    surplus = [
        page_id for part, page_id in raw_receipt_pages(state, key).items()
        if part > 1 and page_id not in active_ids and page_id not in retired
    ]
    if not surplus:
        return
    pages = [raw_page_for_work(page_id, raw_source, main_id, allow_trashed=True) for page_id in surplus]
    surplus_ids = {library.uid(p["id"]) for p in pages}

    def read_relation_cleanup():
        main = page_in_source(main_id, main_source)
        relation_name = library.original_relation_name(main["properties"])
        current = linked_relation_ids(main, relation_name)
        retained = [item for item in current if library.uid(item) not in surplus_ids]
        if retained != current and len(retained) > 100:
            raise ValueError("Too many linked originals to remove legacy parts in one relation write")
        return relation_name, current, retained

    relation_name, current, retained = read_relation_cleanup()
    changed = False
    for page in pages:
        if not trashed(page):
            api("v1/pages/" + page["id"], "PATCH", {"in_trash": True})
            changed = True
    if changed:
        relation_name, current, retained = read_relation_cleanup()
    if retained != current:
        api("v1/pages/" + main_id, "PATCH", {"properties": {
            relation_name: {"relation": [{"id": item} for item in retained]}}})
        updated = linked_relation_ids(page_in_source(main_id, main_source), relation_name)
        if surplus_ids.intersection(map(library.uid, updated)) or not set(retained).issubset(updated):
            raise RuntimeError("Original relation cleanup did not preserve existing links")
    state[retired_key] = retired + surplus
    save(journal_path, state)


def children(page):
    result, cursor = [], None
    while True:
        path = f"v1/blocks/{page}/children?page_size=100"
        if cursor:
            path += "&start_cursor=" + cursor
        data = api(path)
        result += data["results"]
        if not data.get("has_more"):
            return result
        cursor = data["next_cursor"]


def formatted_ranges(spans):
    ranges = []
    offset = 0
    for span in spans:
        end = offset + len(span.get("plain_text", span.get("text", {}).get("content", "")))
        styles = tuple(k for k in ("bold", "italic", "code") if span.get("annotations", {}).get(k))
        url = (span.get("text", {}).get("link") or {}).get("url")
        if styles or url:
            if ranges and ranges[-1][1:] == (offset, styles, url):
                offset = ranges.pop()[0]
            ranges.append((offset, end, styles, url))
        offset = end
    return ranges


def canonical(b):
    kind = b["type"]
    value = b[kind]
    if kind == "table":
        return (kind, value["table_width"], value["has_column_header"], value["has_row_header"])
    if kind == "table_row":
        return (kind, [formatted_ranges(cell) for cell in value["cells"]], tuple("".join(t.get("plain_text", t.get("text", {}).get("content", "")) for t in cell) for cell in value["cells"]))
    if kind == "link_to_page":
        return (kind, value.get("page_id"))
    if kind == "image":
        return (kind, "".join(t.get("plain_text", t.get("text", {}).get("content", "")) for t in value.get("caption", [])))
    if kind == "file":
        return (kind, value.get("name"), "".join(t.get("plain_text", t.get("text", {}).get("content", "")) for t in value.get("caption", [])))
    spans = value.get("rich_text", [])
    text = "".join(t.get("plain_text", t.get("text", {}).get("content", "")) for t in spans)
    ranges = formatted_ranges(spans)
    return (kind, text, ranges) if ranges else (kind, text)


def append_verified(page, intended):
    have = children(page)
    if [canonical(b) for b in have] != [canonical(b) for b in intended[:len(have)]]:
        raise RuntimeError(f"Remote content diverged on {page}; refusing duplicate append")
    def verify_tables(actual):
        for found, wanted in zip(actual, intended):
            if wanted["type"] == "table":
                rows = children(found["id"])
                if [canonical(r) for r in rows] != [canonical(r) for r in wanted["table"]["children"]]:
                    raise RuntimeError(f"Native table readback mismatch {found['id']}")
    verify_tables(have)
    for batch in batches(intended[len(have):]):
        api(f"v1/blocks/{page}/children", "PATCH", {"children": batch})
    actual = children(page)
    if [canonical(b) for b in actual] != [canonical(b) for b in intended]:
        raise RuntimeError(f"Readback mismatch {page}")
    verify_tables(actual)


def extract(pdf, run, options=None):
    from pdf_extract import extract as extract_document
    return extract_document(pdf, run, options)


def validate(m):
    if not m.get("reviewed"):
        raise ValueError("LLM review required")
    required = {"key", "title", "authors", "year", "korean_title", "venue", "url", "doi", "summary", "claims", "importance", "keywords", "apa", "mla", "notes", "coverage", "evidence", "confidence"}
    keys = set()
    for i in m["items"]:
        if required - i.keys():
            raise ValueError(f"Missing fields: {required - i.keys()}")
        if i["key"] in keys:
            raise ValueError("Duplicate manifest key")
        keys.add(i["key"])
        if i["coverage"] not in {"full", "alternate_edition", "excerpt", "missing"} or not 0 <= i["confidence"] <= 1 or not i["evidence"]:
            raise ValueError("Invalid LLM decision")
        if i["coverage"] not in {"full", "alternate_edition"}:
            raise ValueError(f"전문 미확보로 등록 실패: {i['title']} ({i['coverage']}); no reference writes permitted")
        source = Path(i["pdf"]) if i.get("pdf") else None
        if source is None or not source.is_file() or source.stat().st_size == 0:
            raise ValueError(f"전문 미확보로 등록 실패: {i['title']}; missing or empty source PDF")
        if len(i["url"]) > 2000:
            raise ValueError("URL exceeds limit")
        if i.get("evaluation_ratings"):
            note_blocks(i["notes"], i["evaluation_ratings"])
            if i.get("importance_stars") != i["evaluation_ratings"][-1]["stars"]:
                raise ValueError("Overall table rating and importance_stars disagree")


def prepare(m, run):
    # Recheck even when called directly or resuming a pre-policy cached plan.
    validate(m)
    path = run / "plan.json"
    fingerprint = digest(encoded(m))
    if path.exists():
        old = json.loads(path.read_text())
        if old.get("extraction_version") != EXTRACTION_VERSION:
            raise ValueError("Extraction policy changed: use a new run directory")
        if old["manifest_hash"] != fingerprint:
            raise ValueError("Changed manifest: use a new run directory")
        by_key = {item["key"]: item for item in old["items"]}
        for source in m["items"]:
            if source.get("pdf") and by_key[source["key"]].get("extraction_identity") != extraction_identity(Path(source["pdf"]), source):
                raise ValueError("Extraction source changed: use a new run directory")
        for item in old["items"]:
            if len(item["parts"]) > 1:
                item["parts"] = [[b for part in item["parts"] for b in part]]
        old["layout"] = "one-source-page-per-work"
        save(path, old)
        return old
    plan = {"manifest_hash": fingerprint, "extraction_version": EXTRACTION_VERSION, "layout": "one-source-page-per-work", "items": []}
    for i in m["items"]:
        item = {"key": i["key"], "parts": []}
        if i.get("pdf"):
            pdf = Path(i["pdf"])
            item["sha256"] = digest(pdf.read_bytes())
            cache = run / (i["key"] + "-extracted.json")
            if cache.exists():
                extracted = json.loads(cache.read_text())
                if extracted.get("extraction_identity") != extraction_identity(pdf, i):
                    raise ValueError("Extraction inputs/policy changed: use a new run directory")
                if extracted["sha256"] != item["sha256"]:
                    raise ValueError("Source changed")
            else:
                extracted = extract(pdf, run, i)
                extracted["sha256"] = item["sha256"]
                save(cache, extracted)
            content = []
            for p in extracted["pages"]:
                if i.get("source_page_end") and p["page"] > i["source_page_end"]:
                    continue
                content.append(block(f"PDF page {p['page']}", "heading_2"))
                content.extend(blocks(p["text"] or "[Visually confirmed blank PDF page]"))
            item.update({"parts": list(parts(content)), "page_count": len(extracted["pages"]), "sparse_pages": extracted["sparse_pages"], "ocr_pages": extracted["ocr_pages"], "extraction_engine": extracted["extraction_engine"], "extraction_identity": extracted["extraction_identity"]})
        plan["items"].append(item)
        print(f"Prepared {i['key']}: {len(item['parts'])} parts", flush=True)
    save(path, plan)
    return plan


def publish(m, plan, run):
    # Reject every ineligible item before any Notion API call or attachment.
    validate(m)
    if plan.get("manifest_hash") != digest(encoded(m)) or plan.get("extraction_version") != EXTRACTION_VERSION:
        raise ValueError("Publication plan does not match the reviewed manifest/extraction policy")
    if [p.get("key") for p in plan.get("items", [])] != [i["key"] for i in m["items"]]:
        raise ValueError("Publication plan items do not match the reviewed manifest")
    for i, p in zip(m["items"], plan["items"]):
        if len(p.get("parts", [])) != 1 or not p["parts"][0]:
            raise ValueError(f"Missing prepared full text: {i['title']}; no reference writes permitted")
        if digest(Path(i["pdf"]).read_bytes()) != p.get("sha256"):
            raise ValueError("PDF changed after preparation")
        if (i.get("gpt_transcript") or "extraction_identity" in p) and p.get("extraction_identity") != extraction_identity(i["pdf"], i):
            raise ValueError("Extraction inputs changed after preparation")
        for entry in p["parts"][0]:
            for span in entry.get(entry.get("type"), {}).get("rich_text", []):
                if glyph_issues(span.get("text", {}).get("content", "")):
                    raise ValueError("Unresolved PDF glyphs in prepared text. Review and prepare again.")
    journal_path = run / "receipt.json"
    state = json.loads(journal_path.read_text()) if journal_path.exists() else {}
    required_destinations = ("main_source", "raw_source", "author_source") if m.get("root_page") else ("main_source", "raw_source")
    for field in required_destinations:
        if not m.get(field):
            raise ValueError(f"Reviewed publication manifest is missing {field}")
    roles = library.resolve(api, m.get("root_page"), ("papers", "originals", "authors"))["roles"]
    main_source = roles["papers"]["data_source_id"]
    raw_source = roles["originals"]["data_source_id"]
    for key, expected in (("main_source", main_source), ("raw_source", raw_source),
                          ("author_source", roles["authors"]["data_source_id"])):
        if m.get(key) and library.uid(m[key]) != library.uid(expected):
            raise ValueError(f"{key} does not match the selected NinjaStudy library")
    destination = {"main_source": main_source, "raw_source": raw_source}
    if state.get("destination", destination) != destination:
        raise ValueError("Receipt belongs to a different NinjaStudy library")
    state["destination"] = destination
    for item in m["items"]:
        key = item["key"]
        main_id = item.get("existing_main_id") or state.get(key + ":main")
        if main_id == "pending":
            raise RuntimeError(f"Uncertain main create for {key}: reconcile remote before retry")
        if main_id and trashed(page_in_source(main_id, main_source)):
            raise ValueError(f"Existing work {main_id} is in trash")
        retired = state.get(key + ":retired_source_pages", [])
        for part, page_id in raw_receipt_pages(state, key).items():
            if page_id == "pending":
                raise RuntimeError(f"Uncertain original create for {key}: reconcile remote before retry")
            if part == 1 or page_id not in retired:
                raw_page_for_work(page_id, raw_source, main_id, allow_trashed=part > 1)
    main_schema = api("v1/data_sources/" + main_source)
    directory = author_directory(main_schema)
    if library.uid(directory[0]) != library.uid(roles["authors"]["data_source_id"]):
        raise ValueError("Author directory changed during preflight")
    cap = api("v1/users/me")["bot"]["workspace_limits"]["max_file_upload_size_in_bytes"]

    def once(key, fn):
        if key in state:
            if state[key] == "pending":
                raise RuntimeError(f"Uncertain operation {key}: reconcile remote before clearing pending")
            return state[key]
        state[key] = "pending"
        save(journal_path, state)
        state[key] = fn()
        save(journal_path, state)
        return state[key]

    def upload(path, key):
        path = Path(path)
        size = path.stat().st_size
        if size > cap:
            raise ValueError("File exceeds workspace limit; split PDF by page first")
        def perform():
            mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            body = {"mode": "single_part", "filename": path.name, "content_type": mime}
            if size > 20 * 1024**2:
                body.update(mode="multi_part", number_of_parts=(size + 10*1024**2-1)//(10*1024**2))
            u = api("v1/file_uploads", "POST", body)
            uid = u["id"]
            if body["mode"] == "single_part":
                api(f"v1/file_uploads/{uid}/send", "POST", file=path)
            else:
                with path.open("rb") as src, tempfile.TemporaryDirectory() as temp:
                    for n in range(1, body["number_of_parts"] + 1):
                        part = Path(temp) / path.name
                        part.write_bytes(src.read(10*1024**2))
                        cmd = ["ntn", "api", f"v1/file_uploads/{uid}/send", "-X", "POST", "--file", str(part), f"part_number={n}", "--notion-version", VERSION]
                        subprocess.run(cmd, check=True, capture_output=True, timeout=240)
                api(f"v1/file_uploads/{uid}/complete", "POST", {})
            if api(f"v1/file_uploads/{uid}")["status"] != "uploaded":
                raise RuntimeError("File upload not complete")
            return uid
        return once(key, perform)

    for i, p in zip(m["items"], plan["items"]):
        key = i["key"]
        if i.get("pdf") and digest(Path(i["pdf"]).read_bytes()) != p["sha256"]:
            raise ValueError("PDF changed after preparation")
        from PIL import Image
        with Image.open(i["thumbnail"]) as image:
            if image.width * 9 != image.height * 16 and not i.get("thumbnail_size_user_approved"):
                raise ValueError(f"Thumbnail must be exactly 16:9: {key}")
        cover = upload(i["thumbnail"], key+":cover")
        print(f"Publishing {key}", flush=True)
        names = i["authors"]
        if not isinstance(names, list) or any(not isinstance(n, str) or not n.strip() for n in names):
            raise ValueError("authors must be a list of credited names")
        names = list(dict.fromkeys(n.strip() for n in names))
        if len(names) > 100:
            raise ValueError("Byline exceeds single relation write limit; reconcile through reciprocal author links")
        authors = list(dict.fromkeys(resolve_author(directory, name) for name in names))
        props = {"이름": {"title": rich(i["title"])}, "저자": {"relation": [{"id": aid} for aid in authors]}, "URL": {"url": i["url"] or None}}
        for field, value in {"제목 (원문)":i["title"], "한국어 제목":i["korean_title"], "학술지":i["venue"], "doi":i["doi"], "AI 요약":i["summary"], "핵심적 주장과 근거들":i["claims"], "해당 논문의 성과와 중요성의 수준":i["importance"], "키워드":i["keywords"], "APA 인용":i["apa"], "MLA 인용":i["mla"]}.items():
            # The current library stores the original title in 이름. Some older
            # schemas also have a separate rich-text copy; preserve compatibility.
            if field == "제목 (원문)" and field not in main_schema["properties"]:
                continue
            props[field] = {"rich_text": rich(value)}
        if i.get("importance_stars"):
            if type(i["importance_stars"]) is not int or not 1 <= i["importance_stars"] <= 5:
                raise ValueError("importance_stars must be an integer from 1 to 5")
            props["논문의 중요성 수준"] = {"select": {"name": "★" * i["importance_stars"]}}
        if i.get("existing_main_id"):
            mid = i["existing_main_id"]
            # Reuse without overwriting existing notes or metadata.
        else:
            body = {"parent": {"data_source_id": main_source}, "properties": props}
            mid = once(key+":main", lambda: api("v1/pages", "POST", body)["id"])
        current_authors = linked_author_ids(api("v1/pages/" + mid))
        expected_authors = list(dict.fromkeys(authors + current_authors))
        if current_authors != expected_authors:
            if len(expected_authors) > 100:
                raise ValueError("Author relation union exceeds single write limit")
            api("v1/pages/" + mid, "PATCH", {"properties": {
                "저자": {"relation": [{"id": aid} for aid in expected_authors]}}})
        fid = upload(i["pdf"], key+":pdf") if i.get("pdf") else None
        raw_ids = []
        for n, content in enumerate(p["parts"], 1):
            title = f"{i['title']} | {i['coverage']} | {p['sha256'][:8]}"
            body = {"parent":{"data_source_id":raw_source}, "properties":{"이름":{"title":rich(title)}, "📗 메인 페이지":{"relation":[{"id":mid}]}}}
            rid = once(f"{key}:raw:{n}", lambda: api("v1/pages", "POST", body)["id"])
            intro = [block(i["evidence"]), block(f"Source SHA-256: {p['sha256']}\nPDF text extraction/OCR, not a translation or summary. OCR may contain errors; consult the PDF for formulas, figures and original layout.")]
            if n == 1:
                intro.append({"object":"block", "type":"file", "file":{"type":"file_upload", "file_upload":{"id":fid}, "name":Path(i["pdf"]).name, "caption":rich(i["coverage"]+"; original supplied PDF")}})
            append_verified(rid, intro + content)
            api("v1/pages/" + rid, "PATCH", {"properties": {"이름": {"title": rich(title)}}})
            raw_ids.append(rid)
            print(f"Verified {key} part {n}/{len(p['parts'])}", flush=True)
        retire_surplus_originals(state, key, mid, main_source, raw_source, raw_ids, journal_path)
        main = api("v1/pages/" + mid)
        relation_name = library.original_relation_name(main["properties"])
        relations = linked_relation_ids(main, relation_name)
        if not set(raw_ids).issubset(relations):
            raise RuntimeError("Reciprocal relation verification failed")
        if fid:
            current = main["properties"]["원문 파일"]["files"]
            if not any(f["name"] == Path(i["pdf"]).name for f in current):
                if len(current) >= 100:
                    raise ValueError("Files property full")
                files = [{"name":f["name"], "type":f["type"], f["type"]:{"url":f[f["type"]]["url"]}} for f in current]
                files.append({"name":Path(i["pdf"]).name,"type":"file_upload","file_upload":{"id":fid}})
                api("v1/pages/" + mid, "PATCH", {"properties":{"원문 파일":{"files":files}}})
        if not i.get("existing_main_id"):
            image_block = {"object":"block", "type":"image", "image":{"type":"file_upload", "file_upload":{"id":cover}, "caption":rich(i["title"])}}
            append_verified(mid, [image_block] + note_blocks(i["notes"], i.get("evaluation_ratings")))
        verified_main = api("v1/pages/" + mid)
        if not set(expected_authors).issubset(linked_author_ids(verified_main)):
            raise RuntimeError("Author relation verification failed")
        if not i.get("existing_main_id") and children(mid)[0]["type"] != "image":
            raise RuntimeError("Body thumbnail missing after publish")
        if fid and not any(f["name"] == Path(i["pdf"]).name for f in verified_main["properties"]["원문 파일"]["files"]):
            raise RuntimeError("PDF attachment missing after publish")
        state[key+":result"] = {"main_url":"https://www.notion.so/"+mid.replace("-", ""), "source_urls":["https://www.notion.so/"+r.replace("-", "") for r in raw_ids], "coverage":i["coverage"], "verified":True}
        save(journal_path, state)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["prepare", "check", "publish"])
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--run-dir", type=Path, required=True)
    args = parser.parse_args()
    m = json.loads(args.manifest.read_text())
    if m.get("mode") == "scrap":
        import scrap
        plan = scrap.prepare(m, args.run_dir.resolve())
        if args.action == "check":
            result = scrap.check(m)
            save(args.run_dir.resolve() / "check.json", {"read_only": True, "results": result})
            print(json.dumps(result, ensure_ascii=False))
        elif args.action == "publish":
            scrap.publish(m, plan, args.run_dir.resolve())
        else:
            print(f"Prepared {len(plan['items'])} scrap items; no Notion writes")
        return
    if m.get("mode") not in (None, "academic"):
        raise ValueError("Unknown archive mode")
    if args.action == "check":
        raise ValueError("check is the read-only scrap preflight; academic manifests use the existing workflow")
    validate(m)
    run = args.run_dir.resolve()
    run.mkdir(parents=True, exist_ok=True)
    plan = prepare(m, run)
    if args.action == "publish":
        publish(m, plan, run)


if __name__ == "__main__":
    main()

