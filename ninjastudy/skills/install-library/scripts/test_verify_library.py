import copy
import unittest

from verify_library import Comparison, compare_columns, direct_placement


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


if __name__ == "__main__":
    unittest.main()
