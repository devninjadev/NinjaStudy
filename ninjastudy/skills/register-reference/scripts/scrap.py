"""Paired scrap notes and original-text archive. Check is read-only."""
import argparse
import json
import re
import uuid
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

import archive
import library

VERSION = "scrap-2"
TYPES = {"신문기사", "소셜 미디어", "웹페이지", "블로그", "유튜브"}


def same_id(a, b):
    return uuid.UUID(a) == uuid.UUID(b)


def url(value):
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or len(value) > 2000:
        raise ValueError("Source URL must be an HTTP(S) URL of at most 2000 characters")
    if parsed.username or parsed.password:
        raise ValueError("Do not store credentials in source URLs")


def timestamp(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("accessed_at requires a timezone-aware ISO timestamp")


def publication(value):
    if value in (None, ""):
        return
    if re.fullmatch(r"\d{4}", value):
        if not 1 <= int(value) <= 9999:
            raise ValueError("Invalid publication year")
    elif re.fullmatch(r"\d{4}-\d{2}", value):
        datetime.strptime(value, "%Y-%m")
    elif re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        datetime.strptime(value, "%Y-%m-%d")
    else:
        timestamp(value)


def validate(m):
    if m.get("mode") != "scrap" or m.get("reviewed") is not True:
        raise ValueError("A reviewed mode=scrap manifest is required")
    if not isinstance(m.get("items"), list) or not m["items"]:
        raise ValueError("items must be a nonempty list")
    keys, urls = set(), set()
    for i in m["items"]:
        for field in ("key", "title", "url", "source_type", "publisher", "summary", "notes", "limitations", "evidence", "accessed_at"):
            if not isinstance(i.get(field), str) or not i[field].strip():
                raise ValueError(f"Missing nonempty string: {field}")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", i["key"]):
            raise ValueError("key must be a safe local identifier")
        if i["key"] in keys or i["url"] in urls:
            raise ValueError("Duplicate manifest key or source URL")
        keys.add(i["key"])
        urls.add(i["url"])
        url(i["url"])
        if i["source_type"] not in TYPES:
            raise ValueError("Unsupported scrap source_type")
        if not isinstance(i.get("authors"), list) or any(not isinstance(a, str) or not a.strip() for a in i["authors"]):
            raise ValueError("authors must be a list; use [] for unknown authors")
        if i.get("duplicate_reviewed") is not True:
            raise ValueError("LLM duplicate review required before preparation")
        if type(i.get("confidence")) not in (int, float) or not 0 <= i["confidence"] <= 1:
            raise ValueError("confidence must be between 0 and 1")
        timestamp(i["accessed_at"])
        publication(i.get("published_at"))
        if i.get("published_at") and not i.get("publication_evidence"):
            raise ValueError("A publication date requires source evidence")
        if i.get("coverage") not in {"full", "excerpt", "missing"}:
            raise ValueError("coverage must be full, excerpt or missing")
        source = i.get("source_text")
        if i["coverage"] == "missing":
            if source:
                raise ValueError("Missing coverage must not claim source text")
        elif not source or not Path(source).is_absolute() or not Path(source).is_file() or not Path(source).read_text(encoding="utf-8").strip():
            raise ValueError("full/excerpt requires a nonempty absolute UTF-8 source_text file")
        if i.get("existing_page_id"):
            uuid.UUID(i["existing_page_id"])
        if i.get("existing_raw_id"):
            uuid.UUID(i["existing_raw_id"])
            if i["coverage"] == "missing":
                raise ValueError("Missing text cannot claim a raw page")
        if i.get("content_kind", "text") not in {"text", "transcript"}:
            raise ValueError("content_kind must be text or transcript")
        if i.get("content_kind") == "transcript" and not i.get("transcript_evidence"):
            raise ValueError("Transcript requires language/track and inspection evidence")


def properties(i):
    return {"이름": {"title": archive.rich(i["title"])},
            "선택": {"select": {"name": i["source_type"]}},
            "출처 URL": {"url": i["url"]}}


def body(i, text):
    b = archive.block
    meta = [f"자료 유형: {i['source_type']}", f"출처 URL: {i['url']}",
            "작성자/계정: " + (", ".join(i["authors"]) or "미확인"),
            f"매체/플랫폼: {i['publisher']}",
            "게시일: " + (i.get("published_at") or "미확인"),
            f"수집 시각: {i['accessed_at']}", f"원문 확보 범위: {i['coverage']}"]
    if i.get("publication_evidence"):
        meta.append("게시일 근거: " + i["publication_evidence"])
    out = [b("출처와 수집 범위", "heading_2")] + [b(x) for x in meta]
    out += [b("한국어 요약", "heading_2")] + archive.blocks(i["summary"])
    out += [b("읽기 메모", "heading_2")] + archive.note_blocks(i["notes"])
    out += [b("신뢰성과 한계", "heading_2")] + archive.blocks(i["limitations"])
    out += [b("확인 근거", "heading_2")] + archive.blocks(i["evidence"])
    for field, label in (("mla", "MLA 인용"), ("apa", "APA 인용")):
        if i.get(field):
            out += [b(label, "heading_3")] + archive.blocks(i[field])
    if text is None:
        out += [b("원문 미확보", "heading_2"), b("본문을 확보하지 못했다. 위 요약의 근거와 한계를 확인할 것.")]
    return out


def raw_body(i, text):
    b = archive.block
    out = [b("원문 보존 범위", "heading_2"), b("출처 URL: " + i["url"]),
           b("작성자/계정: " + (", ".join(i["authors"]) or "미확인")),
           b("게시일: " + (i.get("published_at") or "미확인")),
           b("수집 시각: " + i["accessed_at"]), b("확보 범위: " + i["coverage"])]
    out += archive.blocks(i["limitations"])
    out += archive.blocks(i["evidence"])
    if i.get("transcript_evidence"):
        out += archive.blocks(i["transcript_evidence"])
    out += [b("SHA-256: " + archive.digest(Path(i["source_text"]).read_bytes())),
            b("수집한 원문", "heading_2")]
    out += archive.blocks(text)
    return out


def prepare(m, run):
    validate(m)
    run.mkdir(parents=True, exist_ok=True)
    plan = {"version": VERSION, "mode": "scrap", "manifest_hash": archive.digest(archive.encoded(m)),
            "items": []}
    for i in m["items"]:
        text = Path(i["source_text"]).read_text(encoding="utf-8") if i.get("source_text") else None
        intended = body(i, text)
        # Exercise the same byte/block limits used for publication.
        chunks = list(archive.batches(intended))
        plan["items"].append({"key": i["key"], "properties": properties(i), "blocks": intended,
                              "source_sha256": archive.digest(Path(i["source_text"]).read_bytes()) if text is not None else None,
                              "raw_blocks": raw_body(i, text) if text is not None else [],
                              "append_requests": len(chunks)})
    path = run / "plan.json"
    if path.exists():
        previous = json.loads(path.read_text())
        for key in ("database", "data_source", "raw_database", "raw_data_source"):
            if key in previous:
                plan[key] = previous[key]
        if previous != plan:
            raise ValueError("Manifest, source text or helper changed; use a new run directory")
    else:
        archive.save(path, plan)
    return plan


def schema(m):
    roles = library.resolve(archive.api, m.get("root_page"), ("scraps", "scrap_originals"))["roles"]
    source = roles["scraps"]["data_source_id"]
    raw_source = roles["scrap_originals"]["data_source_id"]
    for key, target in (("scrap_source", source), ("scrap_raw_source", raw_source)):
        if m.get(key) and not same_id(m[key], target):
            raise ValueError(f"{key} does not match the selected NinjaStudy library")
    actual = archive.api("v1/data_sources/" + source)
    for name, kind in (("이름", "title"), ("선택", "select"), ("출처 URL", "url")):
        if actual["properties"].get(name, {}).get("type") != kind:
            raise ValueError(f"Scrap schema changed: expected {name} ({kind})")
    options = {v["name"] for v in actual["properties"]["선택"]["select"]["options"]}
    if not TYPES.issubset(options):
        raise ValueError("Scrap type options changed; inspect schema, do not invent options")
    raw = archive.api("v1/data_sources/" + raw_source)
    for data, name, target in ((actual, "스크랩 원문", raw_source), (raw, "스크랩 항목", source)):
        prop = data["properties"].get(name, {})
        if prop.get("type") != "relation" or not same_id(prop.get("relation", {}).get("data_source_id", ""), target):
            raise ValueError("Scrap reciprocal relation mismatch: " + name)
    for name, kind in (("이름", "title"), ("출처 URL", "url"), ("확보 범위", "select"),
                       ("자료 유형", "select"), ("원문 파일", "files"), ("수집 시각", "date"), ("보존 설명", "rich_text")):
        if raw["properties"].get(name, {}).get("type") != kind:
            raise ValueError("Scrap raw schema mismatch: " + name)
    return roles


def candidates(i, source):
    found, cursor = [], None
    while True:
        payload = {"filter": {"property": "출처 URL", "url": {"equals": i["url"]}}, "page_size": 100}
        if cursor:
            payload["start_cursor"] = cursor
        data = archive.api(f"v1/data_sources/{source}/query", "POST", payload)
        found.extend(data["results"])
        if not data.get("has_more"):
            return found
        cursor = data["next_cursor"]


def page_target(page, i, source):
    if page.get("in_trash") or page.get("archived"):
        raise ValueError("Existing scrap page is archived or in trash")
    if not same_id(page["parent"].get("data_source_id", ""), source):
        raise ValueError("Existing page belongs to another data source")
    if page["properties"]["출처 URL"]["url"] != i["url"]:
        raise ValueError("Existing page URL mismatch; review duplicate identity")


def relation_ids(page, name):
    prop = page["properties"][name]
    if prop.get("has_more"):
        raise ValueError("Relation exceeds inline readback; inspect full property pagination")
    return [v["id"] for v in prop["relation"]]


def raw_properties(i, main_id, file_id):
    label = "자막 전문" if i["coverage"] == "full" and i.get("content_kind") == "transcript" else {"full": "전문", "excerpt": "발췌"}[i["coverage"]]
    return {"이름": {"title": archive.rich(i["title"] + " — 원문")},
            "출처 URL": {"url": i["url"]}, "확보 범위": {"select": {"name": label}},
            "자료 유형": {"select": {"name": i["source_type"]}},
            "수집 시각": {"date": {"start": i["accessed_at"]}},
            "보존 설명": {"rich_text": archive.rich(i["limitations"])},
            "스크랩 항목": {"relation": [{"id": main_id}]},
            "원문 파일": {"files": [{"name": Path(i["source_text"]).name, "type": "file_upload", "file_upload": {"id": file_id}}]}}


def publish_raw(i, p, record, state, receipt_path, raw_source):
    if i["coverage"] == "missing":
        record.update(raw_written=False, raw_coverage="missing")
        return
    if not record.get("raw_id"):
        if i.get("existing_raw_id"):
            record["raw_id"] = i["existing_raw_id"]
        else:
            if candidates(i, raw_source):
                raise ValueError("Raw URL already stored; review identity and supply existing_raw_id")
            if record.get("raw_file") == "pending" or record.get("raw_create") == "pending":
                raise RuntimeError("Uncertain raw create/upload; reconcile remote before retry")
            if not record.get("raw_file"):
                text_file = Path(i["source_text"])
                cap = archive.api("v1/users/me")["bot"]["workspace_limits"]["max_file_upload_size_in_bytes"]
                if text_file.stat().st_size > min(cap, 20 * 1024**2):
                    raise ValueError("Text file exceeds single-part or workspace cap; inspect before uploading")
                record["raw_file"] = "pending"
                archive.save(receipt_path, state)
                upload = archive.api("v1/file_uploads", "POST", {"mode": "single_part", "filename": text_file.name, "content_type": "text/plain"})
                record["raw_upload_id"] = upload["id"]
                archive.save(receipt_path, state)
                archive.api(f"v1/file_uploads/{upload['id']}/send", "POST", file=text_file)
                if archive.api(f"v1/file_uploads/{upload['id']}")["status"] != "uploaded":
                    raise RuntimeError("Raw text file upload not complete")
                record["raw_file"] = upload["id"]
                archive.save(receipt_path, state)
            record["raw_create"] = "pending"
            archive.save(receipt_path, state)
            page = archive.api("v1/pages", "POST", {"parent": {"data_source_id": raw_source},
                              "properties": raw_properties(i, record["page_id"], record["raw_file"])})
            record.update(raw_id=page["id"], raw_create="created")
            archive.save(receipt_path, state)
    raw_id = record["raw_id"]
    raw = archive.api("v1/pages/" + raw_id)
    page_target(raw, i, raw_source)
    # An explicitly reused raw page must already contain this exact reviewed snapshot.
    # append_verified preserves every prefix and stops rather than overwriting a different edition.
    archive.append_verified(raw_id, p["raw_blocks"])
    main = archive.api("v1/pages/" + record["page_id"])
    existing = relation_ids(main, "스크랩 원문")
    if not any(same_id(x, raw_id) for x in existing):
        archive.api("v1/pages/" + main["id"], "PATCH", {"properties": {"스크랩 원문": {"relation": [{"id": x} for x in existing + [raw_id]]}}})
    main = archive.api("v1/pages/" + main["id"])
    raw = archive.api("v1/pages/" + raw_id)
    if not any(same_id(x, raw_id) for x in relation_ids(main, "스크랩 원문")) or not any(same_id(x, main["id"]) for x in relation_ids(raw, "스크랩 항목")):
        raise RuntimeError("Scrap reciprocal relation readback mismatch")
    files = raw["properties"]["원문 파일"]["files"]
    if not any(f["name"] == Path(i["source_text"]).name and f.get(f["type"], {}).get("url") for f in files):
        raise RuntimeError("Raw text file attachment readback mismatch")
    expected_label = "자막 전문" if i["coverage"] == "full" and i.get("content_kind") == "transcript" else {"full": "전문", "excerpt": "발췌"}[i["coverage"]]
    if raw["properties"]["확보 범위"]["select"]["name"] != expected_label:
        raise RuntimeError("Raw coverage readback mismatch")
    record.update(raw_url=raw["url"], raw_written=True, raw_verified=True,
                  relation_verified=True, raw_file_verified=True, raw_coverage=i["coverage"],
                  raw_source_sha256=p["source_sha256"])


def check(m):
    validate(m)
    roles = schema(m)
    source = roles["scraps"]["data_source_id"]
    raw_source = roles["scrap_originals"]["data_source_id"]
    result = []
    for i in m["items"]:
        found = candidates(i, source)
        if i.get("existing_page_id"):
            page_target(archive.api("v1/pages/" + i["existing_page_id"]), i, source)
        if i.get("existing_raw_id"):
            page_target(archive.api("v1/pages/" + i["existing_raw_id"]), i, raw_source)
        result.append({"key": i["key"], "exact_url_candidates": [p["id"] for p in found],
                       "reviewed_reuse": i.get("existing_page_id"),
                       "raw_exact_url_candidates": [p["id"] for p in candidates(i, raw_source)],
                       "reviewed_raw_reuse": i.get("existing_raw_id")})
    return result


def publish(m, plan, run):
    validate(m)
    if plan.get("version") != VERSION or plan.get("manifest_hash") != archive.digest(archive.encoded(m)):
        raise ValueError("Plan does not belong to the current manifest/helper")
    if [p["key"] for p in plan["items"]] != [i["key"] for i in m["items"]]:
        raise ValueError("Plan item identities do not match the manifest")
    for i, p in zip(m["items"], plan["items"]):
        actual_hash = archive.digest(Path(i["source_text"]).read_bytes()) if i.get("source_text") else None
        if actual_hash != p["source_sha256"]:
            raise ValueError("Source text changed after preparation; use a new run directory")
    for field, legacy in (("scrap_source", "data_source"), ("scrap_raw_source", "raw_data_source")):
        if not m.get(field) and not (not m.get("root_page") and plan.get(legacy)):
            raise ValueError(f"Reviewed publication manifest is missing {field}")
    roles = schema(m)
    source = roles["scraps"]["data_source_id"]
    raw_source = roles["scrap_originals"]["data_source_id"]
    for key, expected in (("database", roles["scraps"]["database_id"]), ("data_source", source),
                          ("raw_database", roles["scrap_originals"]["database_id"]), ("raw_data_source", raw_source)):
        if key in plan and not same_id(plan[key], expected):
            raise ValueError("Saved scrap plan belongs to a different NinjaStudy library")
    path = run / "receipt.json"
    state = json.loads(path.read_text()) if path.exists() else {"version": VERSION, "manifest_hash": plan["manifest_hash"], "items": {}}
    if state.get("manifest_hash") != plan["manifest_hash"] or state.get("version") != VERSION:
        raise ValueError("Receipt does not belong to this plan")
    destination = {"data_source": source, "raw_data_source": raw_source}
    if state.get("destination", destination) != destination:
        raise ValueError("Receipt belongs to a different NinjaStudy library")
    state["destination"] = destination
    # Preflight every item before the first write.
    for i in m["items"]:
        record = state["items"].get(i["key"], {})
        if record.get("create") == "pending":
            raise RuntimeError(f"Uncertain create for {i['key']}; reconcile remote, do not retry")
        page_id = record.get("page_id") or i.get("existing_page_id")
        found = candidates(i, source)
        if page_id:
            page_target(archive.api("v1/pages/" + page_id), i, source)
        if any(not page_id or not same_id(p["id"], page_id) for p in found):
            raise ValueError(f"Exact URL already stored for {i['key']}; LLM review required, supply existing_page_id in a new run")
        raw_id = record.get("raw_id") or i.get("existing_raw_id")
        if record.get("raw_create") == "pending" or record.get("raw_file") == "pending":
            raise RuntimeError("Uncertain raw operation; reconcile remote before retry")
        if raw_id:
            page_target(archive.api("v1/pages/" + raw_id), i, raw_source)
        if any(not raw_id or not same_id(p["id"], raw_id) for p in candidates(i, raw_source)):
            raise ValueError("Raw URL duplicate requires reviewed reuse")
    for i, p in zip(m["items"], plan["items"]):
        record = state["items"].setdefault(i["key"], {})
        if i.get("existing_page_id"):
            page = archive.api("v1/pages/" + i["existing_page_id"])
            page_target(page, i, source)
            # Existing notes/assets are preserved; only the paired relation is backfilled.
            record.update(page_id=page["id"], url=page["url"], outcome="reused", verified_identity=True,
                          requested_coverage=i["coverage"], content_written=False)
        else:
            if not record.get("page_id"):
                # Repeat exact-URL check immediately before creation.
                if candidates(i, source):
                    raise ValueError("A matching URL appeared during publication; review before creating")
                record["create"] = "pending"
                archive.save(path, state)
                page = archive.api("v1/pages", "POST", {"parent": {"data_source_id": source}, "properties": p["properties"]})
                record.update(page_id=page["id"], create="created")
                archive.save(path, state)
            archive.append_verified(record["page_id"], p["blocks"])
            page = archive.api("v1/pages/" + record["page_id"])
            page_target(page, i, source)
            props = page["properties"]
            title = "".join(v.get("plain_text", v.get("text", {}).get("content", "")) for v in props["이름"]["title"])
            if title != i["title"] or props["선택"]["select"]["name"] != i["source_type"]:
                raise RuntimeError("Scrap property readback mismatch")
            record.update(url=page["url"], outcome="created", verified=True, coverage=i["coverage"],
                          source_sha256=p["source_sha256"], content_written=True)
        publish_raw(i, p, record, state, path, raw_source)
        archive.save(path, state)
        print(json.dumps({"key": i["key"], **record}, ensure_ascii=False), flush=True)
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "check", "publish"])
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--run-dir", type=Path, required=True)
    args = parser.parse_args()
    m = json.loads(args.manifest.read_text(encoding="utf-8"))
    plan = prepare(m, args.run_dir.resolve())
    if args.action == "check":
        result = check(m)
        archive.save(args.run_dir / "check.json", {"read_only": True, "results": result})
        print(json.dumps(result, ensure_ascii=False))
    elif args.action == "publish":
        publish(m, plan, args.run_dir.resolve())
    else:
        print(f"Prepared {len(plan['items'])} scrap items; no Notion writes")


if __name__ == "__main__":
    main()
