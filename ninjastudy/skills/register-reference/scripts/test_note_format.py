import unittest
import archive


class NoteFormat(unittest.TestCase):
    def test_note_and_source(self):
        line = "  - **저자**: *arXiv*, `H*` [논문](https://example.org/p) φ(T*) ℓ*"
        item, step = archive.note_blocks(line + "\n    1. **Sandbox**")
        kind, text, ranges = archive.canonical(item)
        self.assertEqual(kind, "bulleted_list_item")
        self.assertEqual(text, "저자: arXiv, H* 논문 φ(T*) ℓ*")
        self.assertEqual([text[a:b] for a,b,_,_ in ranges], ["저자", "arXiv", "H*", "논문"])
        self.assertEqual(ranges[-1][-1], "https://example.org/p")
        self.assertEqual(step["type"], "numbered_list_item")
        self.assertEqual(archive.canonical(archive.block(line)), ("paragraph", line))

    def test_numbers_and_particles(self):
        notes = archive.note_blocks("2026. 연구 결과\n4. 결론\n1. *arXiv*에\n2. 등록")
        self.assertEqual([archive.canonical(b)[1] for b in notes],
                         ["2026. 연구 결과", "4. 결론", "arXiv에", "등록"])
        self.assertEqual([b["type"] for b in notes[2:]], ["numbered_list_item"] * 2)

    def test_readback(self):
        note = archive.note_blocks("**" + "한" * 1900 + "**")[0]
        spans = note["paragraph"]["rich_text"]
        self.assertEqual(len(archive.formatted_ranges(spans)), 1)
        self.assertNotEqual(archive.canonical(note), archive.canonical(archive.block("한" * 1900)))
