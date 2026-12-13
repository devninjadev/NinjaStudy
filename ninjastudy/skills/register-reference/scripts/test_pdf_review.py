"""Offline PDF review checks."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pdf_extract as pdf


class ReviewTests(unittest.TestCase):
    def test_math_and_private_planes(self):
        self.assertEqual(pdf.glyph_issues("≲ ≳ ∑ α ±"), {})
        self.assertEqual(pdf.glyph_issues("\ue000\U000f0000\U00100000��"),
                         {"U+E000": 1, "U+F0000": 1, "U+100000": 1, "U+FFFD": 2})

    @patch.object(pdf.subprocess, "run")
    def test_review(self, run):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "fixture.pdf"
            source.write_bytes(b"fixture")
            transcript = root / "pages.json"
            options = {}

            def extract():
                return pdf.extract_native_gpt(source, root, options, pdf.identity(source, options), 1)

            run.return_value.stdout = ("embedded text " * 10 + "\uf088").encode()
            with self.assertRaises(RuntimeError):
                extract()
            draft = json.loads(next(root.glob("native-review-*")).read_text())
            self.assertEqual(draft["pending_visual_pages"], [1])
            self.assertEqual(draft["pages"][0]["glyph_issues"], {"U+F088": 1})
            options["gpt_transcript"] = str(transcript)
            page = dict(page=1, reviewed=True, text="�")

            def save(value):
                transcript.write_text(json.dumps(dict(source_sha256=value, pages=[page])))

            save("wrong")
            with self.assertRaises(ValueError):
                extract()
            save(pdf.sha(source))
            with self.assertRaises(RuntimeError):
                extract()
            page["text"] = "embedded text " * 10 + "≲"
            save(pdf.sha(source))
            row = extract()["pages"][0]
            self.assertEqual(row["text"], page["text"])
            self.assertTrue(row["native_reference_text"].endswith("\uf088"))
