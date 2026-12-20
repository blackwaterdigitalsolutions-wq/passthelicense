"""Cheat sheet PDFs and pin images (issue #1750): the committed files and the hash that says whether a PDF
still matches its sheet. scripts/test_cheat_topics.py checks the build side (a stale PDF is not offered)."""
import os, re, struct, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'site'))
import sheet_pdf  # noqa: E402

DIR = ROOT / 'site' / 'src' / 'sheet-pdfs'
SHEET = ('<p>x</p><article class="cs" aria-label="A cheat sheet"><img src="/assets/logo-dark.svg?v=0123abcd">'
         '<dl><dt>Term</dt><dd>Definition</dd></dl></article><div class="ad-slot"></div>')


def jpeg_size(path):
    data = Path(path).read_bytes()
    i = 2
    while i < len(data):
        if data[i] != 0xFF: i += 1; continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack('>HH', data[i + 5:i + 9])
            return w, h
        i += 2 + struct.unpack('>H', data[i + 2:i + 4])[0]
    return None


class Hash(unittest.TestCase):
    def test_article_only(self):
        self.assertTrue(sheet_pdf.article(SHEET).startswith('<article class="cs"'))
        self.assertTrue(sheet_pdf.article(SHEET).endswith('</article>'))
        self.assertEqual(sheet_pdf.source_hash(SHEET), sheet_pdf.source_hash(SHEET.replace('<p>x</p>', '<p>Download PDF</p>')))

    def test_version_tags_ignored(self):
        self.assertEqual(sheet_pdf.source_hash(SHEET), sheet_pdf.source_hash(SHEET.replace('?v=0123abcd', '?v=ffff9999')))

    def test_content_changes_hash(self):
        self.assertNotEqual(sheet_pdf.source_hash(SHEET), sheet_pdf.source_hash(SHEET.replace('Definition', 'Definition.')))
        self.assertEqual(sheet_pdf.source_hash('<p>no sheet</p>'), '')
        self.assertRegex(sheet_pdf.source_hash(SHEET), r'^[0-9a-f]{64}$')


class Files(unittest.TestCase):
    def test_pdfs(self):
        pdfs = sorted(DIR.glob('*.pdf'))
        self.assertTrue(pdfs, 'no cheat sheet PDFs committed')
        for p in pdfs:
            self.assertRegex(p.with_name(p.name + '.src').read_text().strip(), r'^[0-9a-f]{64}$', p.name)
            data = p.read_bytes()
            self.assertTrue(data.startswith(b'%PDF-'), p.name)
            self.assertEqual(len(re.findall(rb'/Type\s*/Page(?![a-zA-Z])', data)), 1, p.name + ' is not one page')
            self.assertLess(len(data), 400_000, p.name)

    def test_no_strays(self):
        for f in DIR.iterdir():
            m = re.fullmatch(r'([a-z0-9-]+?)(-pin\.jpg|\.pdf\.src|\.pdf)', f.name)
            self.assertTrue(m, 'unexpected file ' + f.name)
            self.assertTrue((DIR / (m.group(1) + '.pdf')).exists(), f.name + ' has no PDF')

    def test_pins(self):
        pins = sorted(DIR.glob('*-pin.jpg'))
        self.assertTrue(pins)
        for p in pins:
            self.assertEqual(jpeg_size(p), (1000, 1500), p.name)
            self.assertLess(p.stat().st_size, 500_000, p.name)

    def test_total_size(self):
        self.assertLess(sum(f.stat().st_size for f in DIR.iterdir()), 25_000_000, 'sheet PDFs and pins over 25 MB')

    def test_pins_csv(self):
        rows = (ROOT / 'docs' / 'pinterest' / 'sheet-pins.csv').read_text(encoding='ascii').splitlines()
        self.assertEqual(rows[0], 'Title,Media URL,Pinterest board,Thumbnail,Description,Link,Publish date,Keywords')
        self.assertEqual(len(rows) - 1, len(list(DIR.glob('*-pin.jpg'))))


if __name__ == '__main__':
    unittest.main()
