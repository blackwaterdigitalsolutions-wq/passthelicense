#!/usr/bin/env python3
"""Make the downloadable PDF of each public cheat sheet and topic sheet (issue #1750).

Builds the site, serves site/dist locally, and prints each sheet listed in the sitemap with headless
Chromium (Playwright), using the sheet's own one-page print layout, to site/src/sheet-pdfs/<slug>.pdf.
A small "A site by Blackwater Digital Solutions" logo is added to the PDF's footer. Each PDF gets a
<slug>.pdf.src file with sheet_pdf.source_hash() of the sheet it printed; build.py only offers a PDF
while that still matches. Each main sheet also gets a 1000x1500 Pinterest image, <slug>-pin.jpg,
and docs/pinterest/sheet-pins.csv lists them for Pinterest's bulk upload.

Hidden sheets (exams not live yet) are not in the sitemap, so they are never printed.

  python3 scripts/sheet_pdf.py               every public sheet
  python3 scripts/sheet_pdf.py sie nmls-...  just these
  python3 scripts/sheet_pdf.py --check       list sheets with no PDF or an out-of-date one (exit 1 if any)
  python3 scripts/sheet_pdf.py --prune       also delete PDFs of sheets that are no longer public

Needs Node and Playwright (set PTL_CHROMIUM to use an existing Chromium binary).
"""
import base64, csv, html, json, os, re, socket, subprocess, sys, tempfile, threading
import functools, http.server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
DIST = os.path.join(SITE, 'dist')
OUT = os.path.join(SITE, 'src', 'sheet-pdfs')
PINS_CSV = os.path.join(ROOT, 'docs', 'pinterest', 'sheet-pins.csv')
SITE_URL = 'https://passthelicense.com'
sys.path.insert(0, SITE)
import sheet_pdf  # noqa: E402


def public_sheets():
    """Slugs of the cheat sheets in the sitemap (live sheets only), with whether each is a main sheet."""
    sm = open(os.path.join(DIST, 'sitemap.xml'), encoding='utf-8').read()
    out = []
    for slug in sorted(set(re.findall(r'<loc>[^<]*/cheat-sheets/([a-z0-9-]+)(?:\.html)?</loc>', sm))):
        if slug == 'index': continue
        doc = open(os.path.join(DIST, 'cheat-sheets', slug + '.html'), encoding='utf-8').read()
        if not sheet_pdf.article(doc): continue
        out.append({'slug': slug, 'main': 'class="cs-title">Cheat sheet</p>' in doc, 'html': doc})
    return out


def meta(doc, name):
    m = re.search(r'<meta (?:name|property)="' + re.escape(name) + r'" content="([^"]*)"', doc)
    return html.unescape(m.group(1)) if m else ''


PRINT_JS = r'''
const {chromium} = require('playwright');
const [base, jobsFile] = process.argv.slice(2);
const jobs = JSON.parse(require('fs').readFileSync(jobsFile, 'utf8'));
(async () => {
  const opts = {args: ['--no-sandbox']};
  if (process.env.PTL_CHROMIUM) opts.executablePath = process.env.PTL_CHROMIUM;
  const b = await chromium.launch(opts);
  const page = await b.newPage({viewport: {width: 1100, height: 1400}});
  for (const j of jobs) {
    await page.goto(base + '/cheat-sheets/' + j.slug + '.html', {waitUntil: 'networkidle'});
    await page.evaluate(() => document.fonts.ready);
    await page.emulateMedia({media: 'print'});
    // PDF only: a small Blackwater logo at the end of the footer, as on the guide PDFs.
    await page.evaluate(src => {
      const f = document.querySelector('article.cs .cs-foot');
      const w = document.createElement('span');
      w.className = 'cs-bw';
      w.style.cssText = 'display:flex;align-items:center;gap:4px;flex:none;margin-left:8px;font-size:6.5pt;color:#525b78;white-space:nowrap';
      w.textContent = 'A site by';
      const i = document.createElement('img');
      i.src = src; i.alt = 'Blackwater Digital Solutions'; i.style.cssText = 'height:16px;width:auto;display:block';
      w.appendChild(i); f.appendChild(w);
    }, j.bw);
    await page.evaluate(() => Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; }))));
    await page.pdf({path: j.pdf, format: 'Letter', printBackground: true, preferCSSPageSize: true});
    if (j.pin) {
      // Pin image: the printed sheet under a title band, 1000x1500.
      // Lay the page out at Letter width (8.5in at 96px) so the shot matches the printed page.
      await page.setViewportSize({width: 816, height: 1056});
      await page.evaluate(() => document.fonts.ready);
      const shot = await page.locator('article.cs').screenshot({type: 'png', scale: 'device'});
      await page.setViewportSize({width: 1100, height: 1400});
      const p2 = await b.newPage({viewport: {width: 1000, height: 1500}});
      await p2.goto(base + '/robots.txt');  // same origin as the fonts, so they load without CORS
      await p2.setContent(j.pinHtml.replace('@@SHOT@@', 'data:image/png;base64,' + shot.toString('base64')), {waitUntil: 'load'});
      await p2.evaluate(() => Promise.all([document.fonts.load('800 96px H'), document.fonts.load('400 28px B'), document.fonts.load('700 28px B')]));
      await p2.screenshot({path: j.pin, type: 'jpeg', quality: 86});
      await p2.close();
    }
    await page.emulateMedia({media: 'screen'});
  }
  await b.close();
})().catch(err => { console.error(err); process.exit(1); });
'''

PIN_HTML = '''<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{font-family:H;font-weight:800;src:url(@@FONTS@@/bricolage-grotesque-800.woff2)}
@font-face{font-family:B;font-weight:400;src:url(@@FONTS@@/lexend-400.woff2)}
@font-face{font-family:B;font-weight:700;src:url(@@FONTS@@/lexend-700.woff2)}
html,body{margin:0;width:1000px;height:1500px;overflow:hidden;background:#1d2b6b}
.band{height:300px;box-sizing:border-box;padding:48px 56px 0;color:#fff;font-family:B,sans-serif}
.k{margin:0;font-size:30px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:#ffe14d}
h1{margin:10px 0 0;font-family:H,sans-serif;font-size:@@SIZE@@px;line-height:1.02;font-weight:800}
.s{margin:14px 0 0;font-size:28px;color:#dfe4f5}
.sheet{position:absolute;left:50px;top:300px;width:900px;height:1150px;overflow:hidden;border-radius:10px 10px 0 0;background:#fff;
  box-shadow:0 0 0 6px #ffe14d}
.sheet img{width:100%;display:block}
.fade{position:absolute;left:50px;width:900px;top:1290px;height:160px;background:linear-gradient(rgba(29,43,107,0),#1d2b6b)}
.url{position:absolute;left:0;right:0;bottom:30px;text-align:center;font-family:B,sans-serif;font-size:30px;color:#fff}
.url b{color:#ffe14d}
</style></head><body>
<div class="band"><p class="k">Free printable PDF</p><h1>@@TITLE@@</h1><p class="s">@@SUB@@</p></div>
<div class="sheet"><img src="@@SHOT@@" alt=""></div><div class="fade"></div>
<p class="url"><b>passthelicense.com</b>/cheat-sheets/@@SLUG@@</p>
</body></html>'''


def pin_html(s, fonts):
    name = re.search(r'<p class="cs-kicker">([^<]*)</p>', s['html']).group(1)
    title = name + ' cheat sheet'
    count = re.search(r'<p class="cs-sub"><span>([^<]*)</span>', s['html']).group(1)
    size = 96 if len(title) <= 22 else 80 if len(title) <= 30 else 64
    return (PIN_HTML.replace('@@FONTS@@', fonts).replace('@@TITLE@@', title).replace('@@SIZE@@', str(size))
            .replace('@@SUB@@', html.escape(html.unescape(count)[:1].upper() + html.unescape(count)[1:]) + ' on one page')
            .replace('@@SLUG@@', s['slug']))


def serve(root):
    port = socket.socket(); port.bind(('127.0.0.1', 0)); p = port.getsockname()[1]; port.close()
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)
    http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', p), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f'http://127.0.0.1:{p}'


def stale(sheets):
    bad = []
    for s in sheets:
        pdf = os.path.join(OUT, s['slug'] + '.pdf')
        try: made = open(pdf + '.src').read().strip()
        except OSError: made = ''
        if not os.path.exists(pdf) or made != sheet_pdf.source_hash(s['html']): bad.append(s['slug'])
    return bad


def main(argv):
    check, prune = '--check' in argv, '--prune' in argv
    want = [a for a in argv if not a.startswith('--')]
    subprocess.run([sys.executable, 'build.py'], cwd=SITE, check=True, stdout=subprocess.DEVNULL)
    sheets = public_sheets()
    if check:
        bad = stale(sheets)
        print('\n'.join(bad) if bad else f'All {len(sheets)} public cheat sheet PDFs are current.')
        return 1 if bad else 0
    unknown = sorted(set(want) - {s['slug'] for s in sheets})
    if unknown: raise SystemExit(f'Not a public cheat sheet: {unknown}')
    todo = [s for s in sheets if not want or s['slug'] in want]
    os.makedirs(OUT, exist_ok=True)
    bw = 'data:image/webp;base64,' + base64.b64encode(open(os.path.join(SITE, 'src', 'blackwater-logo.webp'), 'rb').read()).decode()
    srv, base = serve(DIST)
    fonts = base + '/assets/fonts'
    jobs = [{'slug': s['slug'], 'pdf': os.path.join(OUT, s['slug'] + '.pdf'), 'bw': bw,
             'pin': os.path.join(OUT, s['slug'] + '-pin.jpg') if s['main'] else '',
             'pinHtml': pin_html(s, fonts) if s['main'] else ''} for s in todo]
    tmp = tempfile.mkdtemp(prefix='sheet-pdf-')
    js, jf = os.path.join(tmp, 'print.cjs'), os.path.join(tmp, 'jobs.json')
    open(js, 'w').write(PRINT_JS)
    json.dump(jobs, open(jf, 'w'))
    env = dict(os.environ, NODE_PATH=os.pathsep.join(filter(None, [os.environ.get('NODE_PATH'), os.path.join(ROOT, 'node_modules')])))
    try:
        subprocess.run(['node', js, base, jf], check=True, env=env)
    finally:
        srv.shutdown()
    over = []
    for s, j in zip(todo, jobs):
        pages = len(re.findall(rb'/Type\s*/Page(?![a-zA-Z])', open(j['pdf'], 'rb').read()))
        if pages != 1: over.append(f"{s['slug']} ({pages} pages)")
        open(j['pdf'] + '.src', 'w').write(sheet_pdf.source_hash(s['html']) + '\n')
    if over: raise SystemExit('Cheat sheet PDFs must be one page: ' + ', '.join(over))
    if prune:
        live = {s['slug'] for s in sheets}
        for f in sorted(os.listdir(OUT)):
            slug = re.sub(r'(-pin\.jpg|\.pdf\.src|\.pdf)$', '', f)
            if slug not in live:
                os.remove(os.path.join(OUT, f)); print('removed', f)
    # Pinterest bulk-upload sheet for the main sheets' pins (same columns as docs/pinterest/pins.csv).
    rows = [s for s in sheets if s['main'] and os.path.exists(os.path.join(OUT, s['slug'] + '-pin.jpg'))]
    with open(PINS_CSV, 'w', newline='', encoding='ascii') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(['Title', 'Media URL', 'Pinterest board', 'Thumbnail', 'Description', 'Link', 'Publish date', 'Keywords'])
        for s in rows:
            t = re.sub(r'\s*\|.*$', '', meta(s['html'], 'og:title'))
            w.writerow([t, f"{SITE_URL}/assets/sheets/{s['slug']}-pin.jpg", '', '', meta(s['html'], 'description'),
                        f"{SITE_URL}/cheat-sheets/{s['slug']}", '', ''])
    print(f'{len(todo)} cheat sheet PDFs written ({sum(1 for j in jobs if j["pin"])} pin images); {len(rows)} pins in {os.path.relpath(PINS_CSV, ROOT)}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
