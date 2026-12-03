"""Render the per-page share images into site/src/og/ (issues #306, #472, #1074).

Dev-time only: needs Playwright (Chromium) and Pillow, which the Cloudflare build does not have, so the
images are committed and build.py just copies them. Run after `python3 site/build.py` whenever a state
page, guide, flashcard or glossary page is added or retitled:

    python3 site/build.py && python3 scripts/make_og_images.py [--only CODE ...] [--force]

What it makes:
  site/src/og/<name>.png       1200x630 share image (og:image / twitter:image) for
                               insurance state pages, real estate state pages, guides, flashcards, glossary
  site/src/og/pin/<name>.png   1000x1500 (2:3) Pinterest image for state pages and guides
  docs/pinterest/pins.csv      Pinterest bulk-upload sheet: one row per pin image, linked to its page

Only images whose content changed (or that are missing) are rendered: site/src/og/manifest.json
records a hash of each filled-in template. --force renders everything.
The images carry no question counts or credentials on purpose, so they never go stale when waves add
questions or the byline changes. Each file is a palette PNG kept under its size limit.
"""
import argparse, csv, glob, hashlib, html, io, json, os, re, sys, time
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST, OUT = os.path.join(ROOT, 'site', 'dist'), os.path.join(ROOT, 'site', 'src', 'og')
PIN_OUT = os.path.join(OUT, 'pin')
MANIFEST = os.path.join(OUT, 'manifest.json')
PINS_CSV = os.path.join(ROOT, 'docs', 'pinterest', 'pins.csv')
FONTS = os.path.join(ROOT, 'site', 'src', 'fonts')
BRAND = os.path.join(ROOT, 'brand', 'pass-the-license')
AUTHOR = json.load(open(os.path.join(ROOT, 'site', 'content', 'guides', 'author.json'), encoding='utf-8'))
HEADSHOT = os.path.join(ROOT, 'site', 'src', 'img', AUTHOR.get('headshot', ''))
SITE = 'https://passthelicense.com'
T = {k: open(os.path.join(BRAND, f'og-{k}.html'), encoding='ascii').read() for k in ('state', 'study', 'guide', 'pin')}
EXAMS = {'life-health': 'Life and Health', 'property-casualty': 'Property and Casualty'}
WIDE, TALL = (1200, 630), (1000, 1500)
LIMIT = {WIDE: 60 * 1024, TALL: 120 * 1024}
SKIP_GUIDES = {'index', 'sample'}


def read(f):
    return open(f, encoding='ascii').read()


def meta(h, name):
    m = re.search(rf'<meta (?:name|property)="{name}" content="([^"]*)"', h)
    return html.unescape(m.group(1)) if m else ''


def canonical(h):
    m = re.search(r'<link rel="canonical" href="([^"]+)"', h)
    return m.group(1) if m else ''


def text(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s)).strip()


def fill(tpl, **kw):
    for k, v in kw.items(): tpl = tpl.replace('{' + k + '}', str(v))
    return tpl


def photo(px):
    if AUTHOR.get('headshot') and os.path.isfile(HEADSHOT):
        return f'<img src="file://{HEADSHOT}" alt="" width="{px}" height="{px}">'
    return ''


def seal(code):
    return f'<div class="code">{code}</div>'


def pin_size(title):
    n = len(text(title))
    return 112 if n <= 22 else 96 if n <= 40 else 84 if n <= 60 else 72


def state_items(only):
    """Insurance (issue #306) and real estate (issue #1074) state practice pages."""
    for f in sorted(glob.glob(os.path.join(DIST, 'states', '*.html'))):
        h = read(f)
        m_code, m_exam = re.search(r'data-state="([A-Z]{2})"', h), re.search(r'data-exam="([a-z-]+)"', h)
        m_name = re.search(r'<h1>(.*?) (?:life and health|property and casualty) practice exam</h1>', h)
        if not (m_code and m_exam and m_name): continue
        code, exam, state = m_code.group(1), EXAMS.get(m_exam.group(1), m_exam.group(1)), html.unescape(m_name.group(1))
        if only and code not in only: continue
        sub = f'Free questions with {html.escape(state)} insurance law mixed in, every answer explained.'
        yield dict(name=os.path.basename(f)[:-5], page=h, code=code, label=exam, state=state, sub=sub)
    for f in sorted(glob.glob(os.path.join(DIST, 'real-estate', '*.html'))):
        h = read(f)
        m_code = re.search(r'data-exam="real-estate-([a-z]{2})"', h)
        m_h1 = re.search(r'<h1>(.*?)</h1>', h)
        if not (m_code and m_h1): continue
        code = m_code.group(1).upper()
        if only and code not in only: continue
        stem = os.path.basename(f)[:-5]
        state = ' '.join(w if w == 'of' else w.capitalize() for w in stem.split('-'))
        h1 = text(m_h1.group(1))
        lic = h1[len(state):].strip()
        lic = re.sub(r'\s*practice exam$', '', lic).strip().lower() or 'salesperson'
        sub = f'Free {html.escape(lic)} exam questions with {html.escape(state)} real estate law mixed in, every answer explained.'
        yield dict(name='real-estate-' + stem, page=h, code=code, label='Real Estate', state=state, sub=sub)


def guide_items():
    for f in sorted(glob.glob(os.path.join(DIST, 'guides', '*.html'))):
        slug = os.path.basename(f)[:-5]
        if slug in SKIP_GUIDES: continue
        h = read(f)
        if 'name="robots" content="noindex' in h: continue
        m = re.search(r'<h1>(.*?)</h1>', h)
        if not m: continue
        k = re.search(r'<p class="kicker">([^<]*)', h)
        yield dict(name='guides-' + slug, page=h, title=text(m.group(1)), label=html.unescape(k.group(1)).strip() if k else 'Guide')


def study_items():
    """Flashcard and glossary pages (issue #472)."""
    for f in sorted(glob.glob(os.path.join(DIST, 'flashcards', '*.html')) + glob.glob(os.path.join(DIST, 'glossary', '*.html'))):
        h = read(f)
        m = re.search(r'<h1>(.*?)</h1>', h)
        if not m: continue
        kind = os.path.basename(os.path.dirname(f))
        yield dict(name=f'{kind}-{os.path.basename(f)[:-5]}', title=text(m.group(1)), kind=kind)


def jobs(args):
    """Yields (out path, size, html doc, csv row or None)."""
    only = set(c.upper() for c in args.only)
    if not args.study_only:
        for s in state_items(only):
            st = html.escape(s['state'])
            size = 84 if len(s['state']) <= 12 else 72 if len(s['state']) <= 16 else 64
            yield (os.path.join(OUT, s['name'] + '.png'), WIDE,
                   fill(T['state'], state=st, exam=s['label'], code=s['code'], h1_size=size, sub=s['sub']), None)
            title = f'{st}<br>practice exam'
            yield (os.path.join(PIN_OUT, s['name'] + '.png'), TALL,
                   fill(T['pin'], label=s['label'], title=title, h1_size=112 if len(s['state']) <= 14 else 96,
                        sub=s['sub'], extra=seal(s['code']), foot='Free practice exam'), s)
        if not only:
            for g in guide_items():
                t = html.escape(g['title'])
                n = len(g['title'])
                yield (os.path.join(OUT, g['name'] + '.png'), WIDE,
                       fill(T['guide'], label=html.escape(g['label']), title=t, h1_size=80 if n <= 40 else 70 if n <= 56 else 64,
                            photo=photo(72), author=html.escape(AUTHOR['name'])), None)
                desc = meta(g['page'], 'description')
                yield (os.path.join(PIN_OUT, g['name'] + '.png'), TALL,
                       fill(T['pin'], label=html.escape(g['label']), title=t, h1_size=pin_size(g['title']),
                            sub=html.escape(desc if len(desc) <= 150 else desc[:150].rsplit(' ', 1)[0] + '...'),
                            extra=f'<div class="author">{photo(96)}<span>By <b>{html.escape(AUTHOR["name"])}</b></span></div>',
                            foot='Free guide'), g)
    if not only:
        for s in study_items():
            fc = s['kind'] == 'flashcards'
            n = len(s['title'])
            sub = ('Free plain-English flashcards, with every term explained.' if fc
                   else 'Plain-English definitions, A to Z, each with a flashcard.')
            yield (os.path.join(OUT, s['name'] + '.png'), WIDE,
                   fill(T['study'], title=html.escape(s['title']), sub=sub, exam='Flashcards' if fc else 'Glossary',
                        code='FC' if fc else 'A-Z', h1_size=84 if n <= 22 else 72 if n <= 30 else 60), None)


def small_png(png_bytes, limit):
    img = Image.open(io.BytesIO(png_bytes)).convert('RGB')
    for colors in (64, 48, 32, 24, 16):
        buf = io.BytesIO()
        img.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(buf, 'PNG', optimize=True)
        if buf.tell() <= limit: return buf.getvalue()
    raise SystemExit(f'could not get an image under {limit // 1024} KB')


def write_pins(rows):
    os.makedirs(os.path.dirname(PINS_CSV), exist_ok=True)
    with open(PINS_CSV, 'w', newline='', encoding='ascii') as fh:
        w = csv.writer(fh)
        w.writerow(['Title', 'Media URL', 'Pinterest board', 'Thumbnail', 'Description', 'Link', 'Publish date', 'Keywords'])
        for path, item in rows:
            h = item['page']
            title = meta(h, 'og:title') or text(re.search(r'<title>(.*?)</title>', h).group(1))
            title = re.sub(r'\s*\|\s*Pass the License$', '', title)[:100]
            rel = os.path.relpath(path, OUT).replace(os.sep, '/')
            w.writerow([title, f'{SITE}/assets/og/{rel}', '', '', meta(h, 'description')[:500], canonical(h), '', ''])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', nargs='*', default=[], help='state codes: only these state pages')
    ap.add_argument('--study-only', action='store_true', help='only flashcard and glossary images')
    ap.add_argument('--force', action='store_true', help='render every image, changed or not')
    args = ap.parse_args()
    todo = list(jobs(args))
    if not todo: sys.exit('No pages found. Run python3 site/build.py first.')
    os.makedirs(PIN_OUT, exist_ok=True)
    man = json.load(open(MANIFEST)) if os.path.isfile(MANIFEST) else {}
    t0, made = time.time(), 0
    tmp = os.path.join(FONTS, '_og_render.html')  # next to the fonts so url(lexend-400.woff2) resolves
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pages = {sz: b.new_page(viewport={'width': sz[0], 'height': sz[1]}) for sz in (WIDE, TALL)}
        for path, sz, doc, _ in todo:
            key = os.path.relpath(path, OUT).replace(os.sep, '/')
            digest = hashlib.sha256(re.sub(r'<!--.*?-->', '', doc, flags=re.S).encode()).hexdigest()[:16]
            if not args.force and man.get(key) == digest and os.path.isfile(path): continue
            open(tmp, 'w', encoding='ascii').write(doc)
            try:
                pg = pages[sz]
                pg.goto('file://' + tmp); pg.evaluate('document.fonts.ready')
                pg.wait_for_load_state('load')
                data = small_png(pg.screenshot(clip={'x': 0, 'y': 0, 'width': sz[0], 'height': sz[1]}), LIMIT[sz])
            finally:
                os.remove(tmp)
            open(path, 'wb').write(data)
            man[key] = digest
            made += 1
        b.close()
    if not args.only and not args.study_only:
        keep = {os.path.relpath(p, OUT).replace(os.sep, '/') for p, *_ in todo}
        man = {k: v for k, v in man.items() if k in keep}
        write_pins([(p, item) for p, _, _, item in todo if item])
    json.dump(dict(sorted(man.items())), open(MANIFEST, 'w'), indent=0)
    sizes = [os.path.getsize(p) for p, *_ in todo]
    print(f'{len(todo)} images checked, {made} rendered in {time.time() - t0:.1f}s, largest {max(sizes) // 1024} KB')


if __name__ == '__main__':
    main()
