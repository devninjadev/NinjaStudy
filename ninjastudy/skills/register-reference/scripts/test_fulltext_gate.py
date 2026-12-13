"""Offline regression checks: failed acquisition must never reach Notion."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import UUID

import archive
import library


class FullTextGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.run = Path(self.temp.name)
        self.pdf = self.run / "source.pdf"
        self.pdf.write_bytes(b"offline fixture: not used for PDF extraction")
        self.item = {
            "key": "work", "title": "Test work", "authors": ["Author"],
            "year": 2026, "korean_title": "검증 문헌", "venue": "Venue",
            "url": "https://example.org/work", "doi": "", "summary": "Summary",
            "claims": "Claims", "importance": "Importance", "keywords": "Key",
            "apa": "APA", "mla": "MLA", "notes": "Notes", "coverage": "full",
            "evidence": "Agent inspected the complete intended edition.",
            "confidence": 1.0, "pdf": str(self.pdf),
        }
        self.manifest = {"reviewed": True, "main_source": "main-fixture",
                         "raw_source": "raw-fixture", "items": [self.item]}

    def plan(self):
        return {
            "manifest_hash": archive.digest(archive.encoded(self.manifest)),
            "extraction_version": archive.EXTRACTION_VERSION,
            "items": [{"key": "work", "sha256": archive.digest(self.pdf.read_bytes()),
                       "parts": [[archive.block("Complete prepared source text")]]}],
        }

    def reject_before_api(self, plan):
        with patch.object(archive, "api") as api:
            with self.assertRaises(ValueError):
                archive.publish(self.manifest, plan, self.run)
            api.assert_not_called()
        self.assertFalse((self.run / "receipt.json").exists())

    def test_glyphs_and_changed_transcript_block_publication(self):
        plan = self.plan()
        plan["items"][0]["parts"] = [[archive.block("bad �")]]
        self.reject_before_api(plan)
        transcript = self.run / "review.json"
        transcript.write_text("original")
        self.item["gpt_transcript"] = str(transcript)
        plan = self.plan()
        plan["items"][0]["extraction_identity"] = archive.extraction_identity(self.pdf, self.item)
        transcript.write_text("changed")
        self.reject_before_api(plan)

    def test_incomplete_sources_block_new_and_reused_entries(self):
        for coverage in ("missing", "excerpt"):
            for existing in (None, "existing-main-id"):
                with self.subTest(coverage=coverage, existing=existing):
                    self.item["coverage"] = coverage
                    self.item["existing_main_id"] = existing
                    with self.assertRaisesRegex(ValueError, "전문 미확보로 등록 실패"):
                        archive.validate(self.manifest)
                    self.reject_before_api(self.plan())

    def test_missing_or_empty_pdf_blocks_declared_full_text(self):
        for source in (None, str(self.run / "absent.pdf"), str(self.run / "empty.pdf")):
            with self.subTest(source=source):
                (self.run / "empty.pdf").touch()
                self.item["pdf"] = source
                with self.assertRaisesRegex(ValueError, "전문 미확보로 등록 실패"):
                    archive.validate(self.manifest)

    def test_complete_editions_remain_eligible(self):
        for coverage in ("full", "alternate_edition"):
            with self.subTest(coverage=coverage):
                self.item["coverage"] = coverage
                archive.validate(self.manifest)

    def test_cached_incomplete_plan_is_rejected_without_modification(self):
        self.item["coverage"] = "missing"
        path = self.run / "plan.json"
        path.write_text(json.dumps(self.plan()))
        before = path.read_bytes()
        with patch.object(archive, "extract") as extract:
            with self.assertRaisesRegex(ValueError, "전문 미확보로 등록 실패"):
                archive.prepare(self.manifest, self.run)
            extract.assert_not_called()
        self.assertEqual(path.read_bytes(), before)

    def test_mixed_manifest_stops_before_extracting_any_item(self):
        failed = copy.deepcopy(self.item)
        failed.update(key="failed-work", coverage="excerpt")
        self.manifest["items"].append(failed)
        with patch.object(archive, "extract") as extract:
            with self.assertRaisesRegex(ValueError, "전문 미확보로 등록 실패"):
                archive.prepare(self.manifest, self.run)
            extract.assert_not_called()
        self.reject_before_api({})

    def test_stale_manifest_or_extraction_plan_cannot_publish(self):
        for field in ("manifest_hash", "extraction_version"):
            with self.subTest(field=field):
                plan = self.plan()
                plan[field] = "stale"
                self.reject_before_api(plan)

    def test_missing_extra_or_reordered_plan_item_cannot_publish(self):
        for entries in ([], [{"key": "wrong"}], [self.plan()["items"][0]] * 2):
            with self.subTest(entries=entries):
                plan = self.plan()
                plan["items"] = entries
                self.reject_before_api(plan)

    def test_empty_prepared_text_cannot_publish(self):
        for parts in ([], [[]]):
            with self.subTest(parts=parts):
                plan = self.plan()
                plan["items"][0]["parts"] = parts
                self.reject_before_api(plan)

    def test_changed_pdf_is_rejected_before_any_api_call(self):
        plan = self.plan()
        self.pdf.write_bytes(b"changed source")
        self.reject_before_api(plan)

    def test_complete_plan_passes_gate_without_real_notion_access(self):
        class GatePassed(Exception):
            pass
        with patch.object(archive, "api", side_effect=GatePassed) as api:
            with self.assertRaises(GatePassed):
                archive.publish(self.manifest, self.plan(), self.run)
            api.assert_called_once()

    def test_selected_root_requires_an_author_destination_before_notion_access(self):
        self.manifest["root_page"] = str(UUID(int=1))
        self.reject_before_api(self.plan())

    def test_complete_source_can_prepare_and_reuse_its_plan(self):
        extracted = {
            "pages": [{"page": 1, "text": "Complete source text"}],
            "sparse_pages": [], "ocr_pages": [], "extraction_engine": "native_gpt",
            "extraction_identity": archive.extraction_identity(self.pdf, self.item),
        }
        with patch.object(archive, "extract", return_value=extracted) as extract:
            first = archive.prepare(self.manifest, self.run)
            second = archive.prepare(self.manifest, self.run)
            extract.assert_called_once()
        self.assertEqual(first["items"], second["items"])
        self.assertTrue(first["items"][0]["parts"][0])


class LegacyOriginalRetirementTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.receipt = Path(temp.name) / "receipt.json"
        (self.main_id, self.active_id, self.legacy_id, self.main_source,
         self.raw_source, self.other_work) = (str(UUID(int=n)) for n in range(1, 7))
        self.state = {"work:raw:1": self.active_id, "work:raw:2": self.legacy_id}

    def test_retry_keeps_paginated_links_after_legacy_page_is_already_trashed(self):
        relation = library.LEGACY_ORIGINAL_RELATION
        linked = [self.active_id, self.legacy_id] + [str(UUID(int=n)) for n in range(7, 32)]
        in_trash = False
        trash_writes = 0
        cleanup_attempts = 0

        def notion(path, method="GET", body=None):
            nonlocal in_trash, trash_writes, cleanup_attempts
            if path == f"v1/pages/{self.legacy_id}":
                if method == "PATCH":
                    self.assertEqual(body, {"in_trash": True})
                    self.assertFalse(in_trash)
                    in_trash = True
                    trash_writes += 1
                return {"id": self.legacy_id, "in_trash": in_trash,
                        "parent": {"data_source_id": self.raw_source}, "properties": {
                            "📗 메인 페이지": {"relation": [] if in_trash else [{"id": self.main_id}]}}}
            if path == f"v1/pages/{self.main_id}":
                if method == "PATCH":
                    cleanup_attempts += 1
                    if cleanup_attempts == 1:
                        raise RuntimeError("Transient main-page update error")
                    linked[:] = [entry["id"] for entry in body["properties"][relation]["relation"]]
                return {"id": self.main_id, "parent": {"data_source_id": self.main_source},
                        "properties": {relation: {
                            "id": "originals", "relation": [{"id": i} for i in linked[:25]], "has_more": True}}}
            base = f"v1/pages/{self.main_id}/properties/originals?page_size=100"
            if path == base:
                return {"results": [{"relation": {"id": i}} for i in linked[:25]],
                        "has_more": True, "next_cursor": "remaining"}
            if path == base + "&start_cursor=remaining":
                return {"results": [{"relation": {"id": i}} for i in linked[25:]], "has_more": False}
            self.fail(f"Unexpected API call: {method} {path}")

        expected = [page_id for page_id in linked if page_id != self.legacy_id]
        args = (self.state, "work", self.main_id, self.main_source, self.raw_source,
                [self.active_id], self.receipt)
        with patch.object(archive, "api", side_effect=notion) as api:
            with self.assertRaisesRegex(RuntimeError, "Transient"):
                archive.retire_surplus_originals(*args)
            self.assertNotIn("work:retired_source_pages", self.state)
            archive.retire_surplus_originals(*args)
            count = api.call_count
            archive.retire_surplus_originals(*args)
            self.assertEqual(api.call_count, count)
        self.assertEqual(trash_writes, 1)
        self.assertEqual(linked, expected)
        self.assertEqual(json.loads(self.receipt.read_text())["work:retired_source_pages"], [self.legacy_id])

    def test_refuses_to_trash_an_original_linked_to_another_work(self):
        legacy = {"id": self.legacy_id, "parent": {"data_source_id": self.raw_source},
                  "properties": {"📗 메인 페이지": {"relation": [{"id": self.other_work}]}}}
        with patch.object(archive, "api", return_value=legacy) as api:
            with self.assertRaisesRegex(ValueError, "does not belong to this work"):
                archive.retire_surplus_originals(self.state, "work", self.main_id, self.main_source,
                                                 self.raw_source, [self.active_id], self.receipt)
            api.assert_called_once_with(f"v1/pages/{self.legacy_id}")

    def test_checks_relation_write_capacity_before_trashing_any_page(self):
        legacy = {"id": self.legacy_id, "parent": {"data_source_id": self.raw_source},
                  "properties": {"📗 메인 페이지": {"relation": [{"id": self.main_id}]}}}
        relation_name = library.ORIGINAL_RELATION
        links = [self.legacy_id] + [str(UUID(int=n)) for n in range(10, 111)]
        main = {"id": self.main_id, "parent": {"data_source_id": self.main_source},
                "properties": {relation_name: {"id": "originals", "has_more": True}}}
        first = {"results": [{"relation": {"id": item}} for item in links[:100]],
                 "has_more": True, "next_cursor": "remaining"}
        last = {"results": [{"relation": {"id": item}} for item in links[100:]], "has_more": False}
        with patch.object(archive, "api", side_effect=[legacy, main, first, last]) as api:
            with self.assertRaisesRegex(ValueError, "Too many linked originals"):
                archive.retire_surplus_originals(self.state, "work", self.main_id, self.main_source,
                                                 self.raw_source, [self.active_id], self.receipt)
            self.assertTrue(all(len(call.args) == 1 for call in api.call_args_list))
        self.assertFalse(self.receipt.exists())


if __name__ == "__main__":
    unittest.main()
