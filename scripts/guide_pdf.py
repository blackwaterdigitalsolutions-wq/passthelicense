#!/usr/bin/env python3
"""Make the downloadable PDF for each guide (issue #206).

Reads site/content/guides/<slug>.txt (same file as the web page), lays it out with
site/print/guide_print.css, and prints it with headless Chromium through Playwright to
site/src/guides/<slug>.pdf. A <slug>.pdf.src file records what the PDF was made from;
build.py leaves the Download button off (or fails, once the guides are live) when a
PDF is out of date. PDFs carry no ads.

Run after a guide's text is final:
  python3 scripts/guide_pdf.py                 every guide (samples starting with "_" are skipped)
  python3 scripts/guide_pdf.py <slug> [...]    just these
  python3 scripts/guide_pdf.py --draft <slug>  preview with a "Draft for review" tag and
                                               [TREVOR] boxes, written to site/print/out/
Needs Node and Playwright: npm install --no-save playwright@1.62.1 (set PTL_CHROMIUM to use
an existing Chromium binary).
"""
import hashlib, html, json, os, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
sys.path.insert(0, SITE)
import guide_format as gf  # noqa: E402

GUIDES = os.path.join(SITE, 'content', 'guides')
OUT = os.path.join(SITE, 'src', 'guides')
DRAFT_OUT = os.path.join(SITE, 'print', 'out')
SITE_URL = 'https://passthelicense.com'


def source_hash(path):  # keep in step with guide_source_hash() in build.py
    h = hashlib.sha256()
    for f in (path, os.path.join(GUIDES, 'author.json')):
        with open(f, 'rb') as fh:
            h.update(fh.read())
    return h.hexdigest()


def link(url):
    """Links in a PDF are absolute so they work once the file is saved."""
    return (SITE_URL + url if url.startswith('/') else url), not url.startswith('/')


def page_html(g, author, draft):
    e = gf.e
    css = open(os.path.join(SITE, 'print', 'guide_print.css'), encoding='utf-8').read()
    css = css.replace('{FONTS}', 'file://' + os.path.join(SITE, 'src', 'fonts'))
    logo = 'file://' + os.path.join(ROOT, 'brand', 'pass-the-license', 'ptl-logo-horizontal-for-dark-bg.svg')
    bw = 'file://' + os.path.join(SITE, 'src', 'blackwater-logo.webp')
    initials = ''.join(w[0] for w in author['name'].replace('.', '').split() if len(w) > 1)[:2]
    shot = os.path.join(SITE, 'src', 'img', author.get('headshot', ''))
    avatar = (f'<img class="avatar" src="file://{shot}" alt="{e(author["name"])}">' if author.get('headshot') and os.path.isfile(shot)
              else f'<span class="avatar">{initials}</span>')
    mins = max(1, round(gf.word_count(g) / 220))
    tag = '<span class="tag">Draft for review</span>' if draft else ''
    body = gf.article(g, link, show_placeholders=draft)
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{e(g["h1"])} | Pass the License</title>
<style>{css}</style></head><body>
<header class="mast">
  <div class="mast-top"><img src="{logo}" alt="Pass the License">{tag}</div>
  <h1>{gf.h1_html(g)}</h1>
  {gf.timeline_html(g)}
</header>
<div class="byline">{avatar}
  <span class="who">By <b>{e(author["name"])}</b>{"<br>" + author["html"] if author["html"] else ""}</span>
  <span class="meta">Updated {g["date"].strftime("%B")} {g["date"].year}<br>{mins} min read</span></div>
<main class="body">
<aside class="rail quick"><p class="rh">Quick answer</p><p>{gf.inline(g["quick"], link)}</p></aside>
{body}
<div class="author">{avatar}<div><p class="lbl">About the author</p><p class="nm">{e(author["name"])}</p><p>{e(author["bio"])}</p></div></div>
<div class="foot"><p class="disc">This guide is general information to help you prepare. It is not legal advice. Exam rules, ID requirements and retake policies are set by each state and its testing vendor and can change; your state's candidate handbook is the final word. Pass the License is not affiliated with Pearson VUE, PSI, Prometric or any state insurance department.</p>
<div class="bw"><span>A site by</span><img src="{bw}" alt="Blackwater Digital Solutions"></div></div>
</main></body></html>'''


PRINT_JS = r'''
const {chromium} = require('playwright');
const jobs = JSON.parse(process.argv[2]);
(async () => {
  const opts = {args: ['--no-sandbox']};
  if (process.env.PTL_CHROMIUM) opts.executablePath = process.env.PTL_CHROMIUM;
  const b = await chromium.launch(opts);
  const page = await b.newPage();
  for (const j of jobs) {
    await page.goto('file://' + j.html);
    await page.evaluate(() => document.fonts.ready);
    await page.pdf({path: j.pdf, format: 'Letter', printBackground: true, preferCSSPageSize: true,
      displayHeaderFooter: true, headerTemplate: '<span></span>',
      footerTemplate: `<div style="width:100%;margin:0 .6in;display:flex;justify-content:space-between;font-family:Helvetica,Arial,sans-serif;font-size:7px;color:#525b78;border-top:.5px solid #d9deea;padding-top:5px">
        <span><b style="color:#1d2b6b">Pass the License</b> &nbsp;|&nbsp; ${j.short}</span>
        <span>passthelicense.com &nbsp;|&nbsp; Page <span class="pageNumber"></span> of <span class="totalPages"></span></span></div>`});
  }
  await b.close();
})().catch(err => { console.error(err); process.exit(1); });
'''


def main(argv):
    draft = '--draft' in argv
    slugs = [a for a in argv if not a.startswith('--')]
    author = json.load(open(os.path.join(GUIDES, 'author.json'), encoding='utf-8'))
    names = slugs or sorted(f[:-4] for f in os.listdir(GUIDES) if f.endswith('.txt') and not f.startswith('_'))
    out_dir = DRAFT_OUT if draft else OUT
    os.makedirs(out_dir, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix='guide-pdf-')
    jobs = []
    for name in names:
        path = os.path.join(GUIDES, name + '.txt')
        g = gf.parse(path, name)
        g['slug'] = name.lstrip('_')
        if g.get('pdf') == 'provided':  # Trevor's finished PDF (issue #1153): never overwrite it
            print(f'{name}: provided PDF, skipped')
            continue
        if g['has_placeholders'] and not draft:
            raise SystemExit(f'{name}: still has [TREVOR: ...] placeholders; use --draft for a preview')
        doc = page_html(g, gf.author_for(author, gf.credential_key(g)), draft)  # only the guide's own field (#1130)
        bad = sorted({c for c in doc if ord(c) > 127})
        if bad:
            raise SystemExit(f'{name}: non-ASCII characters {bad}')
        h = os.path.join(tmp, g['slug'] + '.html')
        open(h, 'w', encoding='ascii').write(doc)
        short = html.escape(g.get('short') or g['h1'])
        jobs.append({'html': h, 'pdf': os.path.join(out_dir, g['slug'] + '.pdf'), 'short': short, 'src': path})
    js = os.path.join(tmp, 'print.cjs')
    open(js, 'w').write(PRINT_JS)
    env = dict(os.environ, NODE_PATH=os.pathsep.join(filter(None, [os.environ.get('NODE_PATH'), os.path.join(ROOT, 'node_modules')])))
    subprocess.run(['node', js, json.dumps(jobs)], check=True, env=env)
    for j in jobs:
        pages = len(re.findall(rb'/Type\s*/Page[^s]', open(j['pdf'], 'rb').read()))
        if not draft:
            open(j['pdf'] + '.src', 'w').write(source_hash(j['src']) + '\n')
        print(f"{os.path.relpath(j['pdf'], ROOT)}: {pages} page{'s' if pages != 1 else ''}" + ('  (over the 3-page limit)' if pages > 3 else ''))
        if pages > 3 and not draft:
            raise SystemExit('Guides are 3 pages max: shorten the text or move a list into a rail box')


if __name__ == '__main__':
    main(sys.argv[1:])
