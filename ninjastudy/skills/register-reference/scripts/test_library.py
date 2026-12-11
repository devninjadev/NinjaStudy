"""Read-only routing and ownership checks for separate NinjaStudy installations."""
import unittest
from uuid import UUID
from unittest.mock import Mock, patch

import scrap

import library


def item(n):
    return str(UUID(int=n))


def page(n, title):
    return {"id": item(n), "object": "page",
            "properties": {"Name": {"type": "title", "title": [{"plain_text": title}]}}}


def results(rows, cursor=None):
    return {"results": rows, "has_more": cursor is not None, "next_cursor": cursor}


class LibraryTests(unittest.TestCase):
    def test_duplicate_roots_on_separate_pages_need_selection(self):
        first = results([page(1, "NinjaStudy")], cursor="again")
        last = results([page(2, "NinjaStudy")])
        api = Mock(side_effect=[first, last])
        with self.assertRaisesRegex(ValueError, "Found 2"):
            library.resolve_root(api)
        self.assertEqual(api.call_args.args[2]["start_cursor"], "again")

    def test_root_search_excludes_name_substrings_and_data_sources(self):
        api = Mock(return_value=results([page(1, "My NinjaStudy"), {"object": "data_source"},
                                        page(3, "NinjaStudy")]))
        self.assertEqual(library.resolve_root(api), item(3))

    def test_selected_slug_url_is_scoped_to_page_even_when_title_is_custom(self):
        api = Mock(return_value=page(8, "PirateStudy"))
        url = "https://app.notion.com/p/my-space/PirateStudy-" + item(8).replace("-", "") + "?v=other"
        self.assertEqual(library.resolve_root(api, url), item(8))
        api.assert_called_once_with("v1/pages/" + item(8))

    def test_resolves_originals_through_either_forward_relation_with_exact_inverse(self):
        root, papers, originals, paper_source, original_source = (item(n) for n in range(1, 6))
        blocks = [{"type": "child_database", "id": papers, "child_database": {"title": "논문 자료실"}},
                  {"type": "child_database", "id": originals, "child_database": {"title": "레퍼런스 원문"}}]
        for name in (library.ORIGINAL_RELATION, library.LEGACY_ORIGINAL_RELATION):
            with self.subTest(name=name):
                paper = {
                    "id": paper_source,
                    "parent": {"database_id": papers},
                    "properties": {name: {"relation": {
                        "database_id": originals, "data_source_id": original_source,
                        "dual_property": {"synced_property_name": "📗 메인 페이지"},
                    }}},
                }
                original = {
                    "id": original_source,
                    "parent": {"database_id": originals},
                    "title": [{"plain_text": "레퍼런스 원문"}],
                    "properties": {"📗 메인 페이지": {"relation": {
                        "data_source_id": paper_source, "dual_property": {"synced_property_name": name},
                    }}},
                }
                read = Mock(side_effect=[page(1, "NinjaStudy"), results(blocks),
                            {"id": papers, "data_sources": [{"id": paper_source}]}, paper, original])
                self.assertEqual(library.resolve(read, root, roles=("originals",))["roles"]["originals"],
                                 {"database_id": originals, "data_source_id": original_source})

    def test_does_not_choose_between_two_original_relations(self):
        with self.assertRaisesRegex(ValueError, "Expected one forward relation"):
            library.original_relation_name({library.ORIGINAL_RELATION: {}, library.LEGACY_ORIGINAL_RELATION: {}})

    def resolve_scrap_pair(self, target_parent, linked=False, inverse_target=None, raw_title="스크랩 원문"):
        db, raw_db, source, raw = (item(n) for n in range(10, 14))
        def single_source(target, inverse_name, key):
            return {"id": key, "parent": {"database_id": db if key == source else raw_db},
                    "title": [{"plain_text": "스크랩 자료실" if key == source else raw_title}],
                    "properties": {("스크랩 원문" if key == source else "스크랩 항목"):
                    {"relation": {"data_source_id": target, "database_id": raw_db if key == source else db,
                                  "dual_property": {"synced_property_name": inverse_name}}}}}
        children = [{"type": "child_database", "id": db, "child_database": {"title": "스크랩 자료실"}}]
        if target_parent == {"type": "page_id", "page_id": item(1)}:
            children.append({"type": "child_database", "id": raw_db, "child_database": {"title": "스크랩 원문"}})
        if linked:
            children.append({"type": "link_to_page", "id": item(99),
                             "link_to_page": {"type": "database_id", "database_id": raw_db}})
        api = Mock(side_effect=[page(1, "PirateStudy"), results(children),
            {"id": db, "data_sources": [{"id": source, "name": "스크랩 자료실"}]},
            single_source(raw, "스크랩 항목", source), single_source(inverse_target or source, "스크랩 원문", raw),
            {"parent": target_parent}])
        return library.resolve(api, item(1), ("scraps", "scrap_originals"))["roles"]

    def test_discovers_existing_workspace_level_scrap_originals_by_reciprocal_relation(self):
        roles = self.resolve_scrap_pair({"type": "workspace", "workspace": True})
        self.assertEqual(roles["scrap_originals"], {"database_id": item(11), "data_source_id": item(13)})

    def test_direct_scrap_originals_in_selected_root(self):
        roles = self.resolve_scrap_pair({"type": "page_id", "page_id": item(1)})
        self.assertEqual(roles["scrap_originals"]["data_source_id"], item(13))

    def test_linked_external_scrap_originals_still_require_reciprocal_relation(self):
        workspace = {"type": "workspace", "workspace": True}
        with self.assertRaisesRegex(ValueError, "no reciprocal relation"):
            self.resolve_scrap_pair(workspace, linked=True, inverse_target=item(41))
        roles = self.resolve_scrap_pair(workspace, linked=True)
        self.assertEqual(roles["scrap_originals"]["data_source_id"], item(13))

    def test_scrap_manifest_pinned_to_another_library_is_rejected_before_writes(self):
        bindings = {"roles": {"scraps": {"data_source_id": item(11)},
                              "scrap_originals": {"data_source_id": item(13)}}}
        with patch.object(library, "resolve", return_value=bindings), patch.object(scrap.archive, "api") as api:
            with self.assertRaisesRegex(ValueError, "does not match the selected"):
                scrap.schema({"root_page": item(2), "scrap_source": item(55)})
            api.assert_not_called()

    def test_foreign_root_source_is_rejected_even_when_relation_exists(self):
        with self.assertRaisesRegex(ValueError, "outside the selected library"):
            self.resolve_scrap_pair({"type": "page_id", "page_id": item(200)})

    def test_reciprocal_relation_does_not_turn_wrong_database_into_raw_role(self):
        with self.assertRaisesRegex(ValueError, "must target the active"):
            self.resolve_scrap_pair({"type": "page_id", "page_id": item(1)}, raw_title="논문 읽기 노트")


if __name__ == "__main__":
    unittest.main()
