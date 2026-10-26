"""Render the per-state share images (issue #306) into site/src/og/<state page name>.png.

Dev-time only: needs Playwright (Chromium) and Pillow, which the Cloudflare build does not have, so the
images are committed and build.py just copies them. Run after `python3 site/build.py`, whenever a state
page is added or renamed:

    python3 site/build.py && python3 scripts/make_og_images.py [--only CODE ...]

The images carry no question counts on purpose, so they never go stale when waves add questions.
Each file is a 1200x630 palette PNG kept under 60 KB.
"""
import argparse, glob, html, io, os, re, sys, time
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST, OUT = os.path.join(ROOT, 'site', 'dist'), os.path.join(ROOT, 'site', 'src', 'og')
FONTS = os.path.join(ROOT, 'site', 'src', 'fonts')
TEMPLATE = open(os.path.join(ROOT, 'brand', 'pass-the-license', 'og-state.html'), encoding='ascii').read()
TEMPLATE_STUDY = open(os.path.join(ROOT, 'brand', 'pass-the-license', 'og-study.html'), encoding='ascii').read()
EXAMS = {'life-health': 'Life and Health', 'property-casualty': 'Property and Casualty'}
LIMIT = 60 * 1024

def pages():
    for f in sorted(glob.glob(os.path.join(DIST, 'states', '*.html'))):
        h = open(f, encoding='ascii').read()
        m_code, m_exam = re.search(r'data-state="([A-Z]{2})"', h), re.search(r'data-exam="([a-z-]+)"', h)
        m_name = re.search(r'<h1>(.*?) (?:life and health|property and casualty) practice exam</h1>', h)
        if m_code and m_exam and m_name:
            yield os.path.basename(f)[:-5], m_code.group(1), EXAMS.get(m_exam.group(1), m_exam.group(1)), html.unescape(m_name.group(1))

def study_pages():
    """Flashcard and glossary pages (issue #472): yields (image name, code, label, title) for the same template."""
    for f in sorted(glob.glob(os.path.join(DIST, 'flashcards', '*.html')) + glob.glob(os.path.join(DIST, 'glossary', '*.html'))):
        h = open(f, encoding='ascii').read()
        m = re.search(r'<h1>(.*?)</h1>', h)
        if not m: continue
        kind = os.path.basename(os.path.dirname(f))
        stem = os.path.basename(f)[:-5]
        title = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip()
        yield f'{kind}-{stem}', 'FC' if kind == 'flashcards' else 'A-Z', 'Flashcards' if kind == 'flashcards' else 'Glossary', title

def small_png(png_bytes):
    img = Image.open(io.BytesIO(png_bytes)).convert('RGB')
    for colors in (64, 48, 32, 24, 16):
        buf = io.BytesIO()
        img.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(buf, 'PNG', optimize=True)
        if buf.tell() <= LIMIT: return buf.getvalue()
    raise SystemExit('could not get an image under 60 KB')

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--only', nargs='*', default=[]); ap.add_argument('--study-only', action='store_true', help='only flashcard and glossary images')
    args = ap.parse_args()
    only = set(c.upper() for c in args.only)
    todo = [] if args.study_only else [p for p in pages() if not only or p[1] in only]
    study = [] if only else list(study_pages())
    if not todo and not study: sys.exit('No state pages found. Run python3 site/build.py first.')
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(viewport={'width': 1200, 'height': 630})
        for name, code, exam, state in todo:
            size = 84 if len(state) <= 12 else 72 if len(state) <= 16 else 64
            doc = (TEMPLATE.replace('{state}', html.escape(state)).replace('{exam}', html.escape(exam))
                   .replace('{code}', code).replace('{h1_size}', str(size)))
            tmp = os.path.join(FONTS, '_og_render.html')  # next to the fonts so url(lexend-400.woff2) resolves
            open(tmp, 'w', encoding='ascii').write(doc)
            try:
                pg.goto('file://' + tmp); pg.evaluate('document.fonts.ready')
                data = small_png(pg.screenshot(clip={'x': 0, 'y': 0, 'width': 1200, 'height': 630}))
            finally:
                os.remove(tmp)
            open(os.path.join(OUT, name + '.png'), 'wb').write(data)
        for name, code, label, title in study:
            size = 84 if len(title) <= 22 else 72 if len(title) <= 30 else 60
            sub = ('Free plain-English flashcards, with every term explained.' if label == 'Flashcards'
                   else 'Plain-English definitions, A to Z, each with a flashcard.')
            doc = (TEMPLATE_STUDY.replace('{title}', html.escape(title)).replace('{sub}', sub).replace('{exam}', label)
                   .replace('{code}', code).replace('{h1_size}', str(size)))
            tmp = os.path.join(FONTS, '_og_render.html')
            open(tmp, 'w', encoding='ascii').write(doc)
            try:
                pg.goto('file://' + tmp); pg.evaluate('document.fonts.ready')
                data = small_png(pg.screenshot(clip={'x': 0, 'y': 0, 'width': 1200, 'height': 630}))
            finally:
                os.remove(tmp)
            open(os.path.join(OUT, name + '.png'), 'wb').write(data)
        b.close()
    todo = todo + [(n,) for n, *_ in study]
    sizes = [os.path.getsize(os.path.join(OUT, p[0] + '.png')) for p in todo]
    print(f'{len(todo)} images in {time.time() - t0:.1f}s, largest {max(sizes) // 1024} KB')

if __name__ == '__main__':
    main()
