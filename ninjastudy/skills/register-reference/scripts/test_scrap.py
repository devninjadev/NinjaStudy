"""Offline regression checks for preservation and paired-source receipts."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import archive
import scrap


RAW_SOURCE = "44444444-4444-4444-8444-444444444444"


class PairedScrapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source.txt"
        self.text = ("[00:01] 원문 그대로 🧚\n" * 160) + "[25:57] 끝"
        self.source.write_text(self.text, encoding="utf-8")
        self.item = dict(key="example", title="사례", url="https://example.org/post",
                         source_type="유튜브", publisher="YouTube", authors=[],
                         summary="요약", notes="읽기 메모", limitations="자동 자막; 영상 미대조",
                         evidence="검토한 트랙", accessed_at="2026-10-06T22:00:00+09:00",
                         coverage="full", source_text=str(self.source), confidence=.9,
                         duplicate_reviewed=True, content_kind="transcript",
                         transcript_evidence="ko; automatic; complete track")
        self.manifest = dict(mode="scrap", reviewed=True, items=[self.item])

    def test_unicode_caption_preserved_in_raw_only(self):
        plan = scrap.prepare(self.manifest, self.root / "run")
        item = plan["items"][0]
        main_text = "".join(archive.canonical(b)[1] for b in item["blocks"])
        self.assertNotIn("[00:01]", main_text)
        raw = item["raw_blocks"]
        marker = next(n for n, b in enumerate(raw) if archive.canonical(b) == ("heading_2", "수집한 원문"))
        self.assertEqual("".join(archive.canonical(b)[1] for b in raw[marker+1:]), self.text)
        self.assertEqual(item["source_sha256"], archive.digest(self.source.read_bytes()))

    def test_missing_source_creates_no_empty_raw(self):
        i = dict(self.item, coverage="missing")
        i.pop("source_text")
        plan = scrap.prepare(dict(self.manifest, items=[i]), self.root / "run")
        self.assertEqual(plan["items"][0]["raw_blocks"], [])
        record = {}
        with patch.object(archive, "api") as api:
            scrap.publish_raw(i, plan["items"][0], record, {}, self.root / "receipt.json", RAW_SOURCE)
        api.assert_not_called()
        self.assertFalse(record["raw_written"])

    def test_source_change_stops_before_remote_writes(self):
        plan = scrap.prepare(self.manifest, self.root / "run")
        self.source.write_text("변경된 다른 원문", encoding="utf-8")
        with patch.object(archive, "api") as api, self.assertRaisesRegex(ValueError, "changed after preparation"):
            scrap.publish(self.manifest, plan, self.root / "run")
        api.assert_not_called()

    def test_publish_requires_reviewed_destination_before_remote_access(self):
        plan = scrap.prepare(self.manifest, self.root / "run")
        with patch.object(archive, "api") as api:
            with self.assertRaisesRegex(ValueError, "missing scrap_source"):
                scrap.publish(self.manifest, plan, self.root / "run")
            api.assert_not_called()

    def test_check_rejects_reviewed_raw_reuse_from_another_library(self):
        self.item["existing_raw_id"] = "11111111-1111-4111-8111-111111111111"
        roles = {"scraps": {"data_source_id": "22222222-2222-4222-8222-222222222222"},
                 "scrap_originals": {"data_source_id": RAW_SOURCE}}
        page = {"parent": {"data_source_id": "33333333-3333-4333-8333-333333333333"}}
        with patch.object(scrap, "schema", return_value=roles), patch.object(scrap, "candidates", return_value=[]):
            with patch.object(archive, "api", return_value=page) as api:
                with self.assertRaisesRegex(ValueError, "belongs to another data source"):
                    scrap.check(self.manifest)
                api.assert_called_once_with("v1/pages/" + self.item["existing_raw_id"])

    def test_relation_backfill_preserves_other_links_and_notes(self):
        main_id = "11111111-1111-4111-8111-111111111111"
        raw_id = "22222222-2222-4222-8222-222222222222"
        other_id = "33333333-3333-4333-8333-333333333333"
        main = {"id": main_id, "properties": {"스크랩 원문": {"relation": [{"id": other_id}]}}}
        raw = {"id": raw_id, "url": "https://www.notion.so/" + raw_id,
               "parent": {"data_source_id": RAW_SOURCE},
               "properties": {"출처 URL": {"url": self.item["url"]},
                              "스크랩 항목": {"relation": []},
                              "확보 범위": {"select": {"name": "자막 전문"}},
                              "원문 파일": {"files": [{"name": self.source.name, "type": "file", "file": {"url": "https://example.org/capture.txt"}}]}}}
        mutations = []
        def fake_api(path, method="GET", body=None, file=None):
            if method == "PATCH":
                mutations.append(copy.deepcopy(body))
                main["properties"]["스크랩 원문"].update(body["properties"]["스크랩 원문"])
                raw["properties"]["스크랩 항목"]["relation"] = [{"id": main_id}]
            return copy.deepcopy(raw if path.endswith(raw_id) else main)
        record = {"page_id": main_id, "raw_id": raw_id}
        plan = scrap.prepare(self.manifest, self.root / "run")["items"][0]
        with patch.object(archive, "api", side_effect=fake_api), patch.object(archive, "append_verified") as append:
            scrap.publish_raw(self.item, plan, record, {}, self.root / "receipt.json", RAW_SOURCE)
        self.assertEqual(mutations, [{"properties": {"스크랩 원문": {"relation": [{"id": other_id}, {"id": raw_id}]}}}])
        append.assert_called_once_with(raw_id, plan["raw_blocks"])
        self.assertTrue(record["relation_verified"])
        self.assertTrue(record["raw_file_verified"])

    def test_uncertain_upload_is_not_repeated(self):
        record = {"page_id": "11111111-1111-4111-8111-111111111111", "raw_file": "pending"}
        with patch.object(scrap, "candidates", return_value=[]), patch.object(archive, "api") as api:
            with self.assertRaisesRegex(RuntimeError, "Uncertain raw"):
                scrap.publish_raw(self.item, {}, record, {}, self.root / "receipt.json", RAW_SOURCE)
        api.assert_not_called()


if __name__ == "__main__":
    unittest.main()
