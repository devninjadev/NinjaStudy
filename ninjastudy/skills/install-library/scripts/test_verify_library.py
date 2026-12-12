import copy
import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from verify_library import SCHEMA, normalized_status, normalized_view, Comparison, compare_columns, direct_placement, verify


class ProjectInstallation(unittest.TestCase):
    def test_project_views_share_source(self):
        schema = json.loads(SCHEMA.read_text())
        views = [v for v in schema["views"] if v["source"] == "projects"]
        self.assertEqual([(v["host"], v["type"]) for v in views],
                         [("projects", "table"), ("projects", "timeline"),
                          ("projects", "calendar"), ("papers", "table")])
        self.assertEqual([v["configuration"]["date_property_name"] for v in views[1:3]], ["일정"] * 2)
        self.assertEqual({(r["property"], r["reciprocal"]) for r in schema["relations"]
                          if r["source"] == r["target"] == "projects"},
                         {("상위 EPIC", "하위 작업"), ("Blocked by", "Blocked")})

    def test_local_ids_override_display_names(self):
        fields = {"a?": "일정", "b": "상태"}
        view = {"configuration": {"group_by": {"property_id": "b"}},
                "quick_filters": {"b": {}}, "sorts": [{"property": "a%3F"}]}
        result = normalized_view(view, fields)
        self.assertEqual(result["configuration"]["group_by"], {"property_name": "상태"})
        self.assertEqual(result["quick_filters"], {"상태": {}})
        self.assertEqual(result["sorts"], [{"property": "일정"}])
        view = {"type": "timeline", "configuration": {"date_property_id": "b",
                "date_property_name": "일정", "preference": {"center_timestamp": 1, "zoom_level": "month"}}}
        config = normalized_view(view, fields)["configuration"]
        self.assertNotEqual(config["date_property_name"], "일정")
        self.assertEqual(config["preference"], {"zoom_level": "month"})

    def test_status_membership_uses_local_option_ids(self):
        status = {"options": [{"id": "x", "name": "중단됨", "color": "yellow"}],
                  "groups": [{"name": "In progress", "color": "blue", "option_ids": ["x"]}]}
        self.assertEqual(normalized_status(status)["groups"][0]["options"], ["중단됨"])
        status["groups"][0]["option_ids"] = ["unknown"]
        self.assertNotEqual(normalized_status(status)["groups"][0]["options"], ["중단됨"])


class TestViewReconciliation(unittest.TestCase):
    primary = {"property_name": "A", "width": 280, "visible": True}
    hidden = {"property_name": "B", "visible": False}

    def compare(self, expected, actual, *, allow_extras=False):
        comparison = Comparison(allow_extras)
        defaults = {}
        wanted = {"properties": expected}
        readback = {"properties": copy.deepcopy(actual)}
        compare_columns(comparison, "sample", wanted, readback, {"p1": "A", "p2": "B"}, defaults)
        comparison.check("configuration", wanted, readback)
        return comparison, defaults

    def test_implicit_hidden_suffix(self):
        result, defaults = self.compare([self.primary], [self.primary, self.hidden])
        self.assertFalse(result.differences)
        self.assertEqual(defaults, {"sample": ["B"]})

    def test_unexpected_visible_column_fails_strict_check(self):
        result, _ = self.compare([self.primary], [self.primary, {**self.hidden, "visible": True}])
        self.assertTrue(result.differences)

    def test_missing_configured_column_fails_even_when_extras_allowed(self):
        result, _ = self.compare([self.primary, self.hidden], [self.primary], allow_extras=True)
        self.assertTrue(result.differences)

    def test_explicit_hidden_column_width_is_not_an_implicit_default(self):
        result, _ = self.compare([self.primary], [self.primary, {**self.hidden, "width": 270}])
        self.assertTrue(result.differences)

    def test_unmapped_columns_always_reported(self):
        actual = [self.primary, {"property_name": "<unmapped property>", "visible": False}]
        strict, _ = self.compare([self.primary], actual)
        tolerant, defaults = self.compare([self.primary], actual, allow_extras=True)
        self.assertTrue(strict.differences)
        self.assertTrue(tolerant.extras)
        self.assertFalse(tolerant.differences)
        self.assertFalse(defaults)

    def test_visibility_change_fails_even_when_extras_allowed(self):
        actual = [self.primary, {**self.hidden, "visible": True}]
        result, _ = self.compare([self.primary, self.hidden], actual, allow_extras=True)
        self.assertTrue(result.differences)

    def test_configured_order_matters(self):
        result, _ = self.compare([self.primary, self.hidden], [self.hidden, self.primary], allow_extras=True)
        self.assertTrue(result.differences)


class TestDirectPlacement(unittest.TestCase):
    def place(self, parent, blocks):
        return direct_placement("root", "target", parent, blocks)

    def test_direct_child_must_belong_to_root(self):
        block = {"type": "child_database", "id": "target"}
        self.assertEqual(self.place({"page_id": "root"}, [block]), "child_database")
        self.assertEqual(self.place({"page_id": "other"}, [block]), "wrong_parent")

    def test_workspace_link_requires_matching_database_and_parent(self):
        link = {"type": "link_to_page", "link_to_page": {"type": "database_id", "database_id": "target"}}
        self.assertEqual(self.place({"type": "workspace"}, [link]), "workspace_database_link")
        self.assertEqual(self.place({"page_id": "other"}, [link]), "not_visible_at_root")
        unrelated = {**link, "link_to_page": {"type": "database_id", "database_id": "other"}}
        self.assertEqual(self.place({"type": "workspace"}, [unrelated]), "not_visible_at_root")

    def test_nested_or_archived_database_is_not_directly_visible(self):
        folder = {"type": "child_page", "id": "folder"}
        trash = {"type": "child_database", "id": "target", "in_trash": True}
        self.assertEqual(self.place({"page_id": "folder"}, [folder]), "not_visible_at_root")
        self.assertEqual(self.place({"page_id": "root"}, [trash]), "not_visible_at_root")


class TestFreshRootLayout(unittest.TestCase):
    root = "10000000-0000-4000-8000-000000000000"
    dbs = ["20000000-0000-4000-8000-000000000000", "30000000-0000-4000-8000-000000000000"]
    sources = ["40000000-0000-4000-8000-000000000000", "50000000-0000-4000-8000-000000000000"]

    def compare_root(self, children, *, fresh=True):
        root_title = [{"plain_text": "Library"}]
        blueprint = {
            "title": "", "source_title": "", "description": "", "source_description": "",
            "icon": None, "source_icon": None, "is_inline": False,
            "show_data_source_title": True, "properties": {},
        }
        roles = {"a": {"db": self.dbs[0], "source": self.sources[0]},
                 "b": {"db": self.dbs[1], "source": self.sources[1]}}
        schema = {"root_title": "Library", "root_icon": None,
                  "databases": dict.fromkeys(roles, blueprint), "relations": [], "views": []}
        responses = {
            "pages/" + self.root: {"properties": {"title": {"title": root_title}}, "icon": None, "in_trash": False},
            "blocks/" + self.root + "/children": {"results": children, "has_more": False},
            "views": {"results": [], "has_more": False},
        }
        metadata = {"title": [], "description": [], "icon": None, "in_trash": False}
        for database, source in zip(self.dbs, self.sources):
            responses["databases/" + database] = {
                **metadata, "parent": {"page_id": self.root}, "is_inline": False,
                "show_data_source_title": True, "data_sources": [{"id": source}],
            }
            responses["data_sources/" + source] = {
                **metadata, "parent": {"database_id": database}, "properties": {},
            }
            responses["data_sources/" + source + "/query"] = {"results": []}
        bindings = Mock()
        bindings.read_text.return_value = json.dumps({"roles": roles, "root_page": self.root})
        args = SimpleNamespace(bindings=bindings, root_page=None, root_title=None, root_icon=None,
                               empty=fresh, allow_extras=not fresh)
        schema_file = Mock()
        schema_file.read_text.return_value = json.dumps(schema)
        with patch("verify_library.SCHEMA", schema_file), patch(
            "verify_library.api", side_effect=lambda path, *_args, **_kw: responses[path],
        ):
            return verify(args)

    def test_fresh_root_detects_reordered_databases(self):
        children = [{"type": "child_database", "id": db} for db in reversed(self.dbs)]
        self.assertFalse(self.compare_root(children)["ok"])

    def test_fresh_root_detects_extra_structural_children(self):
        children = [{"type": "child_database", "id": db} for db in self.dbs]
        for kind in ("child_database", "child_page", "link_to_page"):
            with self.subTest(kind=kind):
                extra = {"type": kind, "id": "unexpected", "link_to_page": {}}
                self.assertFalse(self.compare_root([*children, extra])["ok"])
                self.assertTrue(self.compare_root([*children, extra], fresh=False)["ok"])

    def test_fresh_root_accepts_expected_db_order_with_trashed_blocks(self):
        children = [{"type": "child_database", "id": db} for db in self.dbs]
        children.insert(1, {"type": "child_page", "id": "trash", "in_trash": True})
        self.assertTrue(self.compare_root(children)["ok"])


if __name__ == "__main__":
    unittest.main()
