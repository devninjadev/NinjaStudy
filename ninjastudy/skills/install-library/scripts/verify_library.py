"""Read an installed library's Notion metadata and compare it to the bundled specification."""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote
from uuid import UUID


SCHEMA = Path(__file__).resolve().parents[1] / "references/schema.json"


def api(path, *inputs, query=None):
    command = ["ntn", "api", "v1/" + path, "--notion-version", "2026-12-01", *inputs]
    if query is not None:
        command.extend(["-X", "POST", "-d", json.dumps(query)])
    result = subprocess.run(command, text=True, capture_output=True, check=False)
    if result.returncode:
        raise RuntimeError(f"{path}: {result.stderr.strip()}")
    return json.loads(result.stdout)


def pages(path, *inputs):
    args = list(inputs)
    while True:
        batch = api(path, *args)
        yield from batch["results"]
        if not batch["has_more"]:
            return
        args = [*inputs, "start_cursor==" + batch["next_cursor"]]


def rich_text(value):
    return "".join(part["plain_text"] for part in value)


def emoji(icon):
    return None if icon is None else icon.get("emoji", icon["type"])


def prop_id(value):
    return unquote(value)


def normalized_view(view, fields):
    configuration = dict(view["configuration"])
    if configuration.get("properties") is not None:
        columns = []
        for item in configuration["properties"]:
            column = dict(item)
            ident = column.pop("property_id")
            column.pop("property_name", None)
            column["property_name"] = fields.get(prop_id(ident), "<unmapped property>")
            columns.append(column)
        configuration["properties"] = columns
    subtasks = configuration.get("subtasks")
    if subtasks and "toggle_column_id" in subtasks:
        subtasks = dict(subtasks)
        subtasks["toggle_column_name"] = fields.get(prop_id(subtasks.pop("toggle_column_id")), "<unmapped property>")
        configuration["subtasks"] = subtasks
    if "date_property_id" in configuration:
        ident = configuration.pop("date_property_id")
        configuration["date_property_name"] = fields.get(prop_id(ident), "<unmapped property>")
    if "group_by" in configuration and isinstance(configuration["group_by"], dict):
        group = dict(configuration["group_by"])
        if "property_id" in group:
            group["property_name"] = fields.get(prop_id(group.pop("property_id")), "<unmapped property>")
        configuration["group_by"] = group
    if view.get("type") == "timeline" and configuration.get("preference"):
        configuration["preference"] = {k: v for k, v in configuration["preference"].items()
                                       if k != "center_timestamp"}
    sorts = []
    for item in view.get("sorts") or []:
        sort = dict(item)
        if "property" in sort:
            sort["property"] = fields.get(prop_id(sort["property"]), "<unmapped property>")
        sorts.append(sort)
    return {
        "configuration": configuration,
        "filter": view.get("filter"),
        "quick_filters": {fields.get(prop_id(k), "<unmapped property>"): v
                          for k, v in (view.get("quick_filters") or {}).items()} or None,
        "sorts": sorts or None,
    }


def normalized_status(status):
    names = {option["id"]: option["name"] for option in status["options"]}
    return {
        "default_option": status.get("default_option"),
        "options": [{"name": o["name"], "color": o["color"]} for o in status["options"]],
        "groups": [{"name": g["name"], "color": g["color"],
                    "options": [names.get(i, "<unmapped option>") for i in g["option_ids"]]}
                   for g in status["groups"]],
    }


class Comparison:
    def __init__(self, allow_extras):
        self.allow_extras = allow_extras
        self.differences = []
        self.extras = []

    def check(self, path, expected, actual):
        if expected != actual:
            self.differences.append({"path": path, "expected": expected, "actual": actual})

    def extra(self, path, values):
        if values:
            entry = {"path": path, "extra": list(values)}
            self.extras.append(entry)
            if not self.allow_extras:
                self.differences.append(entry)


def compare_columns(check, label, expected, actual, fields, implicit_columns):
    expected_columns = expected.get("properties", [])
    column_names = {column["property_name"] for column in expected_columns}
    columns = actual.get("properties")
    if columns is not None:
        extra_columns = [column for column in columns if column["property_name"] not in column_names]
        # Notion appends otherwise unspecified source properties as hidden columns after PATCH.
        defaults = []
        while columns and columns[-1] in extra_columns:
            last = columns[-1]
            if last["property_name"] not in fields.values() or set(last) != {"property_name", "visible"} or last["visible"] is not False:
                break
            defaults.append(columns.pop()["property_name"])
        if defaults:
            implicit_columns[label] = list(reversed(defaults))
        extras = [column for column in columns if column["property_name"] not in column_names]
        if extras:
            check.extra(label + ".columns", extras)
            actual["properties"] = [
                column for column in columns if column["property_name"] in column_names
            ]


def direct_placement(root_id, database_id, parent, root_blocks):
    for block in root_blocks:
        if block.get("in_trash") or block.get("archived"):
            continue
        if block["type"] == "child_database" and block["id"] == database_id:
            return "child_database" if parent.get("page_id") == root_id else "wrong_parent"
        if block["type"] == "link_to_page" and block["link_to_page"].get("database_id") == database_id:
            if parent.get("type") == "workspace":
                return "workspace_database_link"
    return "not_visible_at_root"


def verify(args):
    schema = json.loads(SCHEMA.read_text())
    config = json.loads(args.bindings.read_text())
    roles = config.get("roles", config)
    root = str(UUID(args.root_page or config["root_page"]))
    if args.root_page and "root_page" in config and root != str(UUID(config["root_page"])):
        raise ValueError("The bindings belong to a different root page")
    check = Comparison(args.allow_extras)
    role_ids = {k: (str(UUID(v.get("database_id") or v["db"])),
                    str(UUID(v.get("data_source_id") or v["source"]))) for k, v in roles.items()}
    if set(role_ids) != set(schema["databases"]) or any(len(set(ids)) != len(role_ids) for ids in zip(*role_ids.values())):
        raise ValueError("Expected distinct database and data source bindings, one per role")
    page = api("pages/" + root)
    check.check("root.title", args.root_title or schema["root_title"], rich_text(page["properties"]["title"]["title"]))
    check.check("root.icon", args.root_icon if args.root_icon is not None else schema["root_icon"], emoji(page["icon"]))
    check.check("root.in_trash", False, page["in_trash"])
    root_blocks = list(pages("blocks/" + root + "/children"))
    if args.empty:
        expected_children = [("child_database", role_ids[role][0]) for role in schema["databases"]]
        actual_children = [
            (b["type"], b["id"]) for b in root_blocks
            if b["type"] in {"child_database", "child_page", "link_to_page"}
            and not (b.get("in_trash") or b.get("archived"))
        ]
        check.check("root.child_order", expected_children, actual_children)
    placement = {}
    implicit_columns = {}
    fields_by_role = {}
    endpoints = {k: {} for k in roles}
    for edge in schema["relations"]:
        a, b = edge["source"], edge["target"]
        endpoints[a][edge["property"]] = (b, edge["reciprocal"])
        endpoints[b][edge["reciprocal"]] = (a, edge["property"])

    for role, blueprint in schema["databases"].items():
        db_id, source_id = role_ids[role]
        database = api("databases/" + db_id)
        source = api("data_sources/" + source_id)
        pairs = {
            "title": (blueprint["title"], rich_text(database["title"])),
            "source_title": (blueprint["source_title"], rich_text(source["title"])),
            "description": (blueprint["description"], rich_text(database["description"])),
            "source_description": (blueprint["source_description"], rich_text(source["description"])),
            "icon": (blueprint["icon"], emoji(database["icon"])),
            "source_icon": (blueprint["source_icon"], emoji(source["icon"])),
            "is_inline": (blueprint["is_inline"], database["is_inline"]),
            "show_data_source_title": (blueprint["show_data_source_title"], database["show_data_source_title"]),
            "source_parent": (db_id, source["parent"].get("database_id")),
            "source_listed": (True, source_id in {v["id"] for v in database["data_sources"]}),
            "in_trash": (False, database["in_trash"] or source["in_trash"]),
        }
        placement[role] = direct_placement(root, db_id, database["parent"], root_blocks)
        acceptable = {"child_database"}
        if not args.empty and role in {"authors", "scrap_originals"}:
            acceptable.add("workspace_database_link")
        if placement[role] not in acceptable:
            check.check(role + ".location", sorted(acceptable), placement[role])
        for key, (expected, actual) in pairs.items():
            check.check(role + "." + key, expected, actual)
        check.extra(role + ".sources", [v["id"] for v in database["data_sources"] if v["id"] != source_id])
        fields = source["properties"]
        fields_by_role[role] = fields
        expected_names = set(blueprint["properties"]) | set(endpoints[role])
        check.extra(role + ".properties", sorted(fields.keys() - expected_names))
        for name, spec in blueprint["properties"].items():
            field = fields.get(name, {})
            kind = spec["type"]
            prefix = f"{role}.{name}"
            check.check(prefix + ".type", kind, field.get("type"))
            check.check(prefix + ".description", spec.get("description") or "", field.get("description") or "")
            if field.get("type") != kind:
                continue
            actual = dict(field[kind])
            if kind in ("select", "multi_select"):
                actual["options"] = [{key: option[key] for key in ("name", "color")} for option in actual["options"]]
            elif kind == "status":
                actual = normalized_status(actual)
            elif kind == "rollup":
                actual = {k: v for k, v in actual.items() if not k.endswith("_id")}
            check.check(prefix, spec[kind], actual)
        if args.empty:
            sample = api("data_sources/" + source_id + "/query", "filter_properties==title", query={"page_size": 1})
            check.check(role + ".empty", True, not sample["results"])

    for role, pairs in endpoints.items():
        for name, (other, reciprocal) in pairs.items():
            edge = fields_by_role[role].get(name, {}).get("relation", {})
            target = fields_by_role[other].get(reciprocal, {})
            inverse = edge.get("dual_property", {})
            check.check(f"{role}.{name}.relation",
                        [*role_ids[other], "dual_property", reciprocal, prop_id(target.get("id", "")), None],
                        [edge.get("database_id"), edge.get("data_source_id"), edge.get("type"),
                         inverse.get("synced_property_name"), prop_id(inverse.get("synced_property_id", "")), edge.get("limit")])

    for host, (database_id, _) in role_ids.items():
        expected = [v for v in schema["views"] if v["host"] == host]
        live = [api("views/" + item["id"]) for item in pages("views", "database_id==" + database_id)]
        def identity(view):
            return view["name"], view["type"], view["data_source_id"]
        wanted = [(v["name"], v["type"], role_ids[v["source"]][1]) for v in expected]
        seen = [identity(v) for v in live]
        check.check(host + ".view_order", wanted, [v for v in seen if v in wanted])
        check.extra(host + ".views", [v for v in seen if v not in wanted])
        for spec, key in zip(expected, wanted):
            if key not in seen:
                continue
            view = live[seen.index(key)]
            label = host + ".views." + spec["name"]
            check.check(label + ".parent", database_id, view["parent"].get("database_id"))
            fields = {prop_id(p["id"]): name for name, p in fields_by_role[spec["source"]].items()}
            presentation = normalized_view(view, fields)
            compare_columns(check, label, spec["configuration"], presentation["configuration"], fields, implicit_columns)
            for prop in presentation:
                check.check(label + "." + prop, spec[prop], presentation[prop])
    return {"ok": not check.differences, "root_page": root, "databases_checked": len(role_ids),
            "views_expected": len(schema["views"]), "empty_checked": args.empty, "placement": placement,
            "differences": check.differences, "extras": check.extras, "implicit_hidden_columns": implicit_columns}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bindings", required=True, type=Path, help="JSON output of the library resolver")
    parser.add_argument("--root-page", help="Selected root ID (defaults to root_page in resolver output)")
    parser.add_argument("--root-title", help="Expected display title, defaults to the blueprint")
    parser.add_argument("--root-icon", help="Expected page emoji, defaults to the blueprint")
    parser.add_argument("--empty", action="store_true", help="Check that all sources contain zero active rows")
    parser.add_argument("--allow-extras", action="store_true", help="Report additional properties, sources, views and view columns without failing")
    args = parser.parse_args()
    try:
        report = verify(args)
    except (KeyError, RuntimeError, ValueError, OSError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
