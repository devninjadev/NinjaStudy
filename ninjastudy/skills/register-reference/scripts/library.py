"""Resolve NinjaStudy destinations by following the selected page's live schema."""
import argparse
import json
import re
from urllib.parse import urlencode, urlsplit
from uuid import UUID


ORIGINAL_RELATION = "🥷 레퍼런스 원문"
LEGACY_ORIGINAL_RELATION = "🏴\N{ZERO WIDTH JOINER}☠️ 레퍼런스 원문"


MAIN = {"papers": "논문 자료실", "scraps": "스크랩 자료실"}
RELATED = {
    "originals": ("papers", ORIGINAL_RELATION, "레퍼런스 원문"),
    "translations": ("papers", "🇰🇷 한국어 레퍼런스 번역", "한국어 레퍼런스 번역"),
    "notes": ("papers", "📔 논문 읽기 노트", "논문 읽기 노트"),
    "authors": ("papers", "저자", "저자 목록"),
    "scrap_originals": ("scraps", "스크랩 원문", "스크랩 원문"),
}


def original_relation_name(properties):
    matches = [name for name in (ORIGINAL_RELATION, LEGACY_ORIGINAL_RELATION) if name in properties]
    if len(matches) != 1:
        raise ValueError("Expected one forward relation to 레퍼런스 원문")
    return matches[0]


def uid(value):
    return str(UUID(value))


def pages(api, path, query=None):
    cursor = None
    while True:
        params = {"start_cursor": cursor} if cursor else {}
        if query is None:
            request = path + ("?" + urlencode(params) if params else "")
            result = api(request)
        else:
            result = api(path, "POST", {**query, **params})
        yield from result["results"]
        if not result["has_more"]:
            break
        cursor = result["next_cursor"]


def resolve_root(api, root_page=None):
    if root_page:
        if root_page.startswith("https://"):
            slug = urlsplit(root_page).path.rstrip("/").split("/")[-1]
            match = re.search(r"([0-9a-f]{32}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})$", slug, re.I)
            if not match:
                raise ValueError("Root page URL must contain the Notion page ID")
            root_page = match.group(1)
        page = api("v1/pages/" + uid(root_page))
        if page.get("object") != "page" or page.get("in_trash") or page.get("archived"):
            raise ValueError("Select an active NinjaStudy root page")
        return page["id"]
    query = {"query": "NinjaStudy", "filter": {"property": "object", "value": "page"}}
    roots = []
    for page in pages(api, "v1/search", query):
        if page.get("object") != "page" or page.get("in_trash") or page.get("archived"):
            continue
        title = next(p["title"] for p in page["properties"].values() if p["type"] == "title")
        if "".join(t["plain_text"] for t in title) == "NinjaStudy":
            roots.append(page["id"])
    if len(roots) != 1:
        raise ValueError(f"Found {len(roots)} exact NinjaStudy pages. Select a root_page ID: {roots}")
    return roots[0]


def resolve(api, root_page=None, roles=None):
    root = resolve_root(api, root_page)
    wanted = set(roles or (*MAIN, *RELATED))
    needed = wanted | {source for role, (source, _, _) in RELATED.items() if role in wanted}
    children = [b for b in pages(api, f"v1/blocks/{root}/children")
                if b["type"] == "child_database" and not (b.get("in_trash") or b.get("archived"))]
    local_dbs = {uid(b["id"]) for b in children}
    bindings = {}
    schemas = {}
    for role, name in {**MAIN, "projects": "프로젝트"}.items():
        if role not in needed:
            continue
        matches = [b["id"] for b in children if b["child_database"]["title"] == name]
        if len(matches) != 1:
            raise ValueError(f"Expected one {name} database under {root}, found {matches}")
        database = api("v1/databases/" + matches[0])
        sources = database["data_sources"]
        matches = [s["id"] for s in sources if s["name"] == name] if len(sources) != 1 else [sources[0]["id"]]
        if len(matches) != 1:
            raise ValueError(f"Cannot select {name} data source in {database['id']}")
        source = api("v1/data_sources/" + matches[0])
        if uid(source["parent"]["database_id"]) != uid(database["id"]):
            raise ValueError(f"{name} source belongs to a different database")
        bindings[role] = {"database_id": database["id"], "data_source_id": source["id"]}
        schemas[role] = source
    for role, (owner, name, expected_title) in RELATED.items():
        if role not in wanted:
            continue
        source = schemas[owner]
        if role == "originals":
            name = original_relation_name(source["properties"])
        relation = source["properties"][name]["relation"]
        target = api("v1/data_sources/" + relation["data_source_id"])
        db_id = uid(target["parent"]["database_id"])
        if db_id != uid(relation["database_id"]):
            raise ValueError(f"Wrong database for {name}")
        title = "".join(text["plain_text"] for text in target["title"])
        if target.get("in_trash") or target.get("archived") or title != expected_title:
            raise ValueError(f"{name} must target the active {expected_title} data source")
        if db_id not in local_dbs:
            parent = api("v1/databases/" + db_id)["parent"]
            if role not in ("authors", "scrap_originals") or parent["type"] != "workspace":
                raise ValueError(f"{name} targets a database outside the selected library")
        inverse_name = relation["dual_property"]["synced_property_name"]
        inverse = target["properties"][inverse_name]["relation"]
        if uid(inverse["data_source_id"]) != uid(source["id"]) or inverse["dual_property"]["synced_property_name"] != name:
            raise ValueError(f"{name} has no reciprocal relation to {owner}")
        bindings[role] = {"database_id": db_id, "data_source_id": target["id"]}
    if len({uid(binding["data_source_id"]) for binding in bindings.values()}) != len(bindings):
        raise ValueError("Two library roles resolve to the same data source")
    return {"root_page": root, "roles": bindings}


if __name__ == "__main__":
    from archive import api
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root-page", help="User-selected root page ID or URL")
    parser.add_argument("--include-projects", action="store_true", help="Resolve the full Notion installation")
    args = parser.parse_args()
    roles = (*MAIN, *RELATED, "projects") if args.include_projects else None
    print(json.dumps(resolve(api, args.root_page, roles), ensure_ascii=False, indent=2))
