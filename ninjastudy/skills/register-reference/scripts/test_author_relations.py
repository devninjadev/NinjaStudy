"""Author identity and relation pagination for the academic importer."""
import unittest
from unittest.mock import patch
import archive


class AuthorRelationTests(unittest.TestCase):
    directory = ("directory", "title")

    @patch("archive.api")
    def test_exact_existing_author_reused(self, api):
        api.return_value = {"results": [{"id": "a"}]}
        self.assertEqual(archive.resolve_author(self.directory, "Ada"), "a")
        api.assert_called_once_with("v1/data_sources/directory/query", "POST", {
            "filter": {"property": "title", "title": {"equals": "Ada"}}, "page_size": 2})

    @patch("archive.api")
    def test_new_author_created_in_related_directory(self, api):
        api.side_effect = [{"results": []}, {"id": "b"}]
        self.assertEqual(archive.resolve_author(self.directory, "Ada"), "b")
        self.assertEqual(api.call_args.args[2]["parent"], {"data_source_id": "directory"})

    @patch("archive.api")
    def test_ambiguous_name_blocks_write(self, api):
        api.return_value = {"results": [{"id": "a"}, {"id": "b"}]}
        with self.assertRaises(ValueError):
            archive.resolve_author(self.directory, "Ada")
        self.assertEqual(api.call_count, 1)

    @patch("archive.api")
    def test_paginated_author_relation(self, api):
        api.side_effect = [
            {"results": [{"relation": {"id": "a"}}], "has_more": True, "next_cursor": "next"},
            {"results": [{"relation": {"id": "b"}}], "has_more": False}]
        page = {"id": "work", "properties": {"저자": {"id": "prop", "relation": [], "has_more": True}}}
        self.assertEqual(archive.linked_author_ids(page), ["a", "b"])
        self.assertIn("start_cursor=next", api.call_args.args[0])
