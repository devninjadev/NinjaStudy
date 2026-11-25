"""Offline regression checks: failed acquisition must never reach Notion."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import archive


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


if __name__ == "__main__":
    unittest.main()
