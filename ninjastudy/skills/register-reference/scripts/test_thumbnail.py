import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from thumbnail import prepare


class Thumbnail(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / 'sample.png'
        Image.new('RGB', (801, 901)).save(self.src)

    def test_routes(self):
        for provider in ('gpt', 'gemini', 'public-domain'):
            dest = self.root / provider
            opts = dict(rights='PD', page='https://example.org/item',
                        evidence='Public Domain') if provider == 'public-domain' else {}
            prepare(self.src, dest, provider, 'moon', y=1, **opts)
            with Image.open(dest / 'thumbnail.jpg') as im:
                self.assertEqual(im.size, (800, 450))
            self.assertEqual(json.loads((dest / 'receipt.json').read_text())['box'][1], 451)
            with self.assertRaises(FileExistsError):
                prepare(self.src, dest, provider, 'moon', **opts)

    def test_jpeg_orientation_and_metadata(self):
        src = self.root / 'photo.jpg'
        exif = Image.Exif()
        exif[274] = 6
        exif[315] = 'private'
        Image.new('RGB', (600, 800)).save(src, exif=exif)
        dest = self.root / 'photo'
        receipt = prepare(src, dest, 'public-domain', 'moon', 'PD',
                          'https://example.org/item', 'Public Domain')
        self.assertEqual(receipt['original'], [800, 600])
        with Image.open(dest / 'thumbnail.jpg') as im:
            self.assertEqual(im.size, (800, 450))
            self.assertFalse(im.getexif())

    def test_inset(self):
        dest = self.root / 'trimmed'
        for inset in ((-1, 0, 0, 0), (790, 0, 30, 0)):
            with self.assertRaises(ValueError):
                prepare(self.src, dest, 'gemini', 'moon', inset=inset)
        receipt = prepare(self.src, dest, 'gemini', 'moon', x=1, y=0,
                          inset=(16, 5, 17, 0))
        self.assertEqual(receipt['box'], (16, 5, 784, 437))

    def test_animation(self):
        frame = Image.new('RGB', (80, 80))
        frame.save(self.src, save_all=True,
                   append_images=[Image.new('RGB', frame.size, 'red')])
        with self.assertRaises(ValueError):
            prepare(self.src, self.root / 'anim', 'gemini', 'moon')

    def test_reject(self):
        dest = self.root / 'out'
        for rights, page, evidence in [('CC-BY', 'https://example.org', 'credit'),
                                       ('PD', 'file:///x', 'PD'),
                                       ('CC0', 'https://example.org', '')]:
            with self.assertRaises(ValueError):
                prepare(self.src, dest, 'public-domain', 'moon', rights, page, evidence)
        with self.assertRaises(ValueError):
            prepare(self.src, dest, 'gemini', 'moon', x=float('nan'))
        self.assertFalse(dest.exists())
