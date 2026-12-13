"""Embedded PDF text first; reviewed GPT visual transcripts for selected pages."""
from collections import Counter
import unicodedata
import hashlib
import json
import platform
import subprocess
from pathlib import Path

VERSION = "native-gpt-2026-12-13-v2"

def glyph_issues(text):
    """Font-specific codes need visual review, never a global substitution."""
    return dict(Counter(f'U+{ord(c):04X}' for c in text
                        if c == '�' or unicodedata.category(c) == 'Co'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def identity(pdf, options):
    fallback = options.get('pdf_expert_pdf')
    engine = options.get('extraction_engine', 'native_gpt')
    if engine not in {'native_gpt', 'apple_documents', 'pdf_expert'}:
        raise ValueError('Unknown extraction_engine')
    if engine == 'pdf_expert' and not fallback:
        raise ValueError('PDF Expert fallback requires pdf_expert_pdf')
    return dict(version=VERSION, source_sha256=sha(pdf), engine=engine,
                fallback_sha256=sha(fallback) if fallback else None,
                fallback_pages=options.get('pdf_expert_ocr_pages', []),
                gpt_transcript_sha256=sha(options['gpt_transcript']) if options.get('gpt_transcript') else None)


def extract_native_gpt(pdf, run, options, provenance, count):
    """Consume agent-reviewed visual transcription; never call an OCR service or UI."""
    overrides = {}
    if options.get('gpt_transcript'):
        document = json.loads(Path(options['gpt_transcript']).read_text(encoding='utf-8'))
        if document.get('source_sha256') != provenance['source_sha256']:
            raise ValueError('GPT transcript source_sha256 does not match original PDF')
        if not isinstance(document.get('pages'), list):
            raise ValueError('GPT transcript requires pages array')
        for entry in document['pages']:
            number = entry.get('page')
            if type(number) is not int or not 1 <= number <= count or number in overrides:
                raise ValueError('GPT transcript pages must be unique valid 1-based integers')
            if entry.get('reviewed') is not True or not isinstance(entry.get('text'), str):
                raise ValueError('Every GPT page requires text and reviewed: true after visual comparison')
            if not entry['text'].strip() and entry.get('blank') is not True:
                raise ValueError('Empty GPT text requires a visually confirmed blank: true')
            overrides[number] = entry
    rows, sparse, pending = [], [], []
    for number in range(1, count + 1):
        row = dict(page=number, text='', engine='pdftotext UTF-8', ocr_performed=False)
        try:
            proc = subprocess.run(['pdftotext', '-enc', 'UTF-8', '-f', str(number), '-l', str(number), str(pdf), '-'],
                                  check=True, capture_output=True, timeout=120)
            row['text'] = proc.stdout.decode('utf-8').replace('\f', '').strip()
        except (OSError, subprocess.SubprocessError, UnicodeError) as error:
            row['native_reference_error'] = str(error)
        if number in overrides:
            entry = overrides[number]
            row.update(native_reference_text=row['text'], text=entry['text'],
                       engine='Reviewed visual transcription', ocr_performed=True,
                       reviewed=True, blank=entry.get('blank', False))
        if len(row['text'].strip()) < 30:
            sparse.append(number)
        issues = glyph_issues(row['text'])
        if issues:
            row['glyph_issues'] = issues
        if issues or (number not in overrides and not row['text'].strip()):
            pending.append(number)
        rows.append(row)
    if provenance != identity(pdf, options):
        raise RuntimeError('Source or GPT transcript changed during extraction')
    result = dict(pages=rows, sparse_pages=sparse, ocr_pages=sorted(overrides),
                  extraction_identity=provenance, extraction_engine='native_gpt',
                  extraction_reviewed=False, fallback_reason=None)
    if pending:
        run.mkdir(parents=True, exist_ok=True)
        draft = run / ('native-review-' + provenance['source_sha256'][:16] + '.json')
        draft.write_text(json.dumps(dict(**result, pending_visual_pages=pending), ensure_ascii=False, indent=2), encoding='utf-8')
        raise RuntimeError(f'Pages {pending} contain unresolved glyphs or lack text. Inspect rendered pages, '
                           f'save a reviewed gpt_transcript bound to source_sha256, then prepare in a new run directory. '
                           f'Draft: {draft}. No automatic PDF Expert or Apple OCR fallback.')
    return result

def extract(pdf, run, options=None):
    from pypdf import PdfReader
    options = options or {}
    pdf, run = Path(pdf), Path(run)
    provenance = identity(pdf, options)
    count = len(PdfReader(pdf).pages)
    if provenance['engine'] == 'native_gpt':
        return extract_native_gpt(pdf, run, options, provenance, count)
    fallback = provenance['engine'] == 'pdf_expert'
    source = Path(options['pdf_expert_pdf']) if fallback else pdf
    if fallback:
        if not options.get('pdf_expert_reviewed') or not options.get('pdf_expert_reason'):
            raise ValueError('Review PDF Expert output and supply pdf_expert_reviewed and pdf_expert_reason')
        if source.resolve() == pdf.resolve() or len(PdfReader(source).pages) != count:
            raise ValueError('PDF Expert must use a separate copy with matching page count/order')
        pages = options.get('pdf_expert_ocr_pages')
        if not isinstance(pages, list) or not pages or any(type(p) is not int or not 1 <= p <= count for p in pages):
            raise ValueError('Record actual PDF Expert OCR page numbers in pdf_expert_ocr_pages')
    else:
        if platform.system() != 'Darwin' or int(platform.mac_ver()[0].split('.')[0]) < 26:
            raise RuntimeError('Apple document recognition requires macOS 26+. Use native_gpt and reviewed GPT visual transcripts.')
        swift = Path(__file__).with_name('apple_document_ocr.swift')
        build = run / 'apple-build'
        build.mkdir(parents=True, exist_ok=True)
        binary = build / ('apple-document-ocr-' + sha(swift)[:16])
        if not binary.exists():
            subprocess.run(['xcrun', 'swiftc', '-parse-as-library', '-O', '-module-cache-path', str(build/'module-cache'), str(swift), '-o', str(binary)], check=True, timeout=180)
    work = run / ('ocr-' + provenance['source_sha256'][:16])
    work.mkdir(parents=True, exist_ok=True)
    rows, sparse = [], []
    for number in range(1, count + 1):
        if fallback:
            proc = subprocess.run(['pdftotext', '-enc', 'UTF-8', '-f', str(number), '-l', str(number), str(source), '-'], check=True, capture_output=True, timeout=120)
            row = dict(page=number, text=proc.stdout.decode('utf-8').replace('\f', '').strip(),
                       engine='PDF Expert copy / pdftotext UTF-8', ocr_performed=number in pages)
        else:
            output = work / f'page-{number:05d}.json'
            try:
                subprocess.run([str(binary), str(pdf), str(number), str(output), 'documents'], check=True, timeout=120)
            except (OSError, subprocess.SubprocessError) as error:
                raise RuntimeError(f'Apple recognition failed on page {number}. Check local Vision permissions; otherwise use native_gpt with reviewed GPT visual transcripts. No silent engine substitution.') from error
            row = json.loads(output.read_text(encoding='utf-8'))
            try:
                proc = subprocess.run(['pdftotext', '-enc', 'UTF-8', '-f', str(number), '-l', str(number), str(pdf), '-'], check=True, capture_output=True, timeout=120)
                row['native_reference_text'] = proc.stdout.decode('utf-8').replace('\f', '').strip()
            except (OSError, subprocess.SubprocessError, UnicodeError) as error:
                row['native_reference_error'] = str(error)
        if len(row['text'].strip()) < 30:
            sparse.append(number)
        issues = glyph_issues(row['text'])
        if issues:
            raise ValueError(f'Page {number} has unresolved glyphs {issues}. Use native_gpt with reviewed gpt_transcript.')
        rows.append(row)
    if provenance != identity(pdf, options):
        raise RuntimeError('Source changed during extraction')
    return dict(pages=rows, sparse_pages=sparse, ocr_pages=sorted(set(pages)) if fallback else list(range(1, count+1)),
                extraction_identity=provenance, extraction_engine=provenance['engine'],
                fallback_reason=options.get('pdf_expert_reason') if fallback else None,
                extraction_reviewed=bool(options.get('pdf_expert_reviewed')) if fallback else False)
