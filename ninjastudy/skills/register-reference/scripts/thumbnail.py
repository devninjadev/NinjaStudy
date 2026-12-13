"""Normalize a reviewed local image. No downloads or publication."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from urllib.parse import urlsplit

from PIL import Image, ImageOps


def prepare(source, dest, provider, topic, rights=None, page=None, evidence=None,
            x=0.5, y=0.5, inset=(0, 0, 0, 0)):
    if provider not in ('gpt', 'gemini', 'public-domain') or not topic.strip():
        raise ValueError('Provide a supported provider and topic')
    if not (0 <= x <= 1 and 0 <= y <= 1):
        raise ValueError('Crop alignment must be in [0,1]')
    if provider == 'public-domain':
        url = urlsplit(page or '')
        if (rights not in ('PD', 'CC0') or not (evidence or '').strip()
                or url.scheme != 'https' or not url.hostname or url.username is not None):
            raise ValueError('Require individual HTTPS record, PD/CC0 and reviewed evidence')
    elif any(v is not None for v in (rights, page, evidence)):
        raise ValueError('Do not label generated images as public domain')
    if not source.is_file() or source.stat().st_size > 32_000_000:
        raise ValueError('Expected a local file up to 32 MB')
    with source.open('rb') as stream:
        data = stream.read(32_000_001)
    if len(data) > 32_000_000:
        raise ValueError('File grew beyond 32 MB')
    with Image.open(io.BytesIO(data), formats=['JPEG', 'PNG', 'WEBP']) as raw:
        if raw.width * raw.height > 40_000_000 or getattr(raw, 'n_frames', 1) != 1:
            raise ValueError('Expected one still image up to 40 MP')
        image = ImageOps.exif_transpose(raw)
        w, h = image.size
        if len(inset) != 4 or any(type(i) is not int or i < 0 for i in inset):
            raise ValueError('Insets must be four nonnegative pixel counts')
        lpad, tpad, rpad, bpad = inset
        width, height = w - lpad - rpad, h - tpad - bpad
        unit = min(width // 16, height // 9)
        if unit < 1:
            raise ValueError('Image too small')
        left = lpad + round((width - unit * 16) * x)
        top = tpad + round((height - unit * 9) * y)
        box = (left, top, left + unit * 16, top + unit * 9)
        crop = image.crop(box).convert('RGBA')
        result = Image.new('RGB', crop.size, 'white')
        result.paste(crop, mask=crop.getchannel('A'))
    dest.mkdir(mode=0o700)
    output = dest / 'thumbnail.jpg'
    result.save(output, quality=94)
    receipt = dict(provider=provider, topic=topic, rights=rights, page=page,
                   evidence=evidence, original=[w, h], inset=inset, box=box, size=result.size,
                   source_sha256=hashlib.sha256(data).hexdigest(),
                   sha256=hashlib.sha256(output.read_bytes()).hexdigest())
    (dest / 'receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2),
                                       encoding='utf-8')
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('dest', type=Path, help='new directory')
    parser.add_argument('provider', choices=['gpt', 'gemini', 'public-domain'])
    parser.add_argument('--topic', required=True)
    for field in ('rights', 'page', 'evidence'):
        parser.add_argument('--' + field)
    parser.add_argument('--inset', type=int, nargs=4, default=(0, 0, 0, 0),
                        metavar=('LEFT', 'TOP', 'RIGHT', 'BOTTOM'))
    for axis in ('x', 'y'):
        parser.add_argument('--' + axis, type=float, default=0.5)
    print(json.dumps(prepare(**vars(parser.parse_args())), ensure_ascii=False))
