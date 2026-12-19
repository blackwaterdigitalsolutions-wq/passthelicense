"""Guide file format (issues #201 and #206), shared by build.py (web pages) and
scripts/guide_pdf.py (downloadable PDFs) so both always show the same words.

A guide is one plain-text file in content/guides/<slug>.txt:

    title: Page title | Pass the License
    h1: Heading shown on the page
    mark: Words in the h1 to color yellow (optional)
    stage: Getting started | Studying | Exam week | After the exam
    step: 1-4, the spot on the exam timeline strip (optional)
    order: sort order on the guides index (optional)
    updated: 2026-10-22
    summary: one line for cards and the index
    description: meta description
    quick: the quick answer, 2-3 sentences
    cover: thumbnail picture from guide_thumbs, e.g. photo for the author photo (optional)
    track: insurance | securities | real-estate | general (optional; see track_for, issue #1064)
    fields: securities, insurance (optional: extra field pages that list this guide, issue #1153)
    pdf: provided (optional: the printable PDF is a finished file Trevor supplied, not made by scripts/guide_pdf.py)
    short: short title for the PDF footer (optional)
    next: slug of the next guide (optional)
    related: slug, slug (optional)
    ---
    article

Article syntax: "## " and "### " headings, "- " lists, "1. " steps, "- [ ] " checklist,
"> " note, **bold**, [text](/page or https://...). Blocks:

    ::: rail quick|box|navy|quote|plain | Optional heading
    ...                      floats into the side column (inline on phones)
    :::
    ::: wide printme         full-width box (used for the printable checklist)
    :::
    ::: table                a data table in the article column (put the <table> in @@html ... @@)
    :::
    @@html ... @@            raw HTML inside a block (small tables, the time-split bar)

In a quote block, a line starting with "-- " is the attribution. "[TREVOR: ...]" lines
are placeholders for Trevor's edits; a live guide may not contain any.
"""
import html, re, datetime

STAGES = ['Getting started', 'Studying', 'Exam week', 'After the exam']
TRACKS = {'insurance': 'Insurance', 'securities': 'Securities', 'real-estate': 'Real estate',
          'healthcare': 'Healthcare', 'transportation': 'Transportation', 'mortgage': 'Mortgage'}  # last three: #1749  # 'general' shows under every track


def track_for(g):
    """Which exam family a guide belongs to, for the guides hub toggle (issue #1064). A 'track:' line wins; otherwise
    it comes from the slug, so existing guides (and their PDFs, which hash the file) need no edit. New guides should
    put the family in the slug (insurance, securities, real-estate, sie-, series-) or set 'track:'."""
    t = (g.get('track') or '').strip().lower()
    if t:
        if t not in TRACKS and t != 'general':
            raise SystemExit(f"Guide {g.get('slug', '?')}: track must be one of {sorted(TRACKS) + ['general']}")
        return t
    slug = g.get('slug', '')
    if g.get('group') == 'state' or 'insurance' in slug or slug in ('life-health-vs-property-casualty',):
        return 'insurance'
    if 'securit' in slug or slug.startswith(('sie-', 'series-')):
        return 'securities'
    if 'real-estate' in slug:
        return 'real-estate'
    return 'general'
def credential_key(g):
    """Issue #1130: which of Trevor's credential lines a guide shows (a key in author.json 'credentials'), or None
    for name only. State guides cover insurance and securities, so they get 'both'; real estate and general guides
    get none."""
    if g.get('group') == 'state':
        return 'both'
    t = track_for(g)
    return t if t in ('insurance', 'securities') else None


def author_for(author, key):
    """Byline pieces for one page: line and html are '' when key is None; bio is the field's sentence plus 'why'."""
    c = author['credentials'].get(key) if key else None
    if key and not c:
        raise SystemExit(f"author.json has no credential line '{key}'")
    return {'name': author['name'], 'headshot': author.get('headshot'), 'line': c['line'] if c else '', 'html': c['html'] if c else '',
            'bio': ((c['bio'] + ' ') if c else '') + author['why']}


TIMELINE = ['The week before', 'Exam day', 'If you failed', 'Second try']
REQUIRED = ('title', 'stage', 'updated', 'summary', 'description', 'quick')


def e(s):
    return html.escape(str(s), quote=True)


def slugify(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower().replace('&', 'and')).strip('-')


def parse(path, name):
    """Header fields and article text of one guide file."""
    with open(path, encoding='utf-8', newline='') as fh:
        text = fh.read()
    head, sep, body = text.partition('\n---\n')
    if not sep:
        raise SystemExit(f'Guide {name}: missing the --- line between header and article')
    meta = {}
    for line in head.split('\n'):
        if line.strip():
            k, _, v = line.partition(':')
            meta[k.strip()] = v.strip()
    for k in REQUIRED:
        if not meta.get(k):
            raise SystemExit(f'Guide {name}: missing "{k}"')
    if meta['stage'] not in STAGES:
        raise SystemExit(f'Guide {name}: stage must be one of {STAGES}')
    if meta.get('step') and meta['step'] not in ('1', '2', '3', '4'):
        raise SystemExit(f'Guide {name}: step must be 1 to 4')
    bad = sorted({c for c in text if ord(c) > 127})
    if bad:
        raise SystemExit(f'Guide {name}: non-ASCII characters {bad}')
    return dict(meta, body=body.strip('\n'),
                h1=meta.get('h1') or meta['title'].split(' | ')[0],
                date=datetime.date.fromisoformat(meta['updated']),
                related=[r.strip() for r in meta.get('related', '').split(',') if r.strip()],
                has_placeholders='[TREVOR:' in body)


def h1_html(g):
    h = e(g['h1'])
    if g.get('mark') and e(g['mark']) in h:
        h = h.replace(e(g['mark']), f'<span class="mk">{e(g["mark"])}</span>', 1)
    return h


def timeline_html(g):
    if not g.get('step'):
        return ''
    step = int(g['step'])
    steps = ''.join(f'<li class="step{" on" if i == step else ""}"' + (' aria-current="step"' if i == step else '') +
                    f'><i aria-hidden="true"></i>{e(s)}</li>' for i, s in enumerate(TIMELINE, 1))
    return f'<div class="timeline"><span class="lab">Exam timeline</span><ol>{steps}</ol></div>'


def inline(s, link):
    """**bold** and [text](url); link(url) returns the href to use, or None to show the text unlinked."""
    s = e(s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    def a(m):
        url = html.unescape(m.group(2))
        href, external = link(url)
        if href is None:  # the target page is not published in this build: keep the words, drop the link
            return m.group(1)
        extra = ' target="_blank" rel="nofollow noopener"' if external else ''
        return f'<a href="{e(href)}"{extra}>{m.group(1)}</a>'
    return re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', a, s)


def blocks(src, link, toc=None, lede=False, show_placeholders=True, h2_hook=None):
    out = []
    for blk in re.split(r'\n\s*\n', src.strip()):
        lines = [l.rstrip() for l in blk.strip().split('\n')]
        if not lines or not lines[0]:
            continue
        while lines and lines[0].startswith('#'):
            l = lines.pop(0)
            if l.startswith('### '):
                out.append(f'<h3>{inline(l[4:], link)}</h3>')
            elif l.startswith('## '):
                hid = slugify(l[3:])
                if toc is not None:
                    toc.append((hid, l[3:].strip()))
                if h2_hook:
                    out.append(h2_hook())
                out.append(f'<h2 id="{hid}">{inline(l[3:], link)}</h2>')
        if not lines:
            continue
        if all(l.startswith('- [ ] ') for l in lines):
            out.append('<ul class="check">' + ''.join(f'<li>{inline(l[6:], link)}</li>' for l in lines) + '</ul>')
        elif all(l.startswith('- ') for l in lines):
            out.append('<ul>' + ''.join(f'<li>{inline(l[2:], link)}</li>' for l in lines) + '</ul>')
        elif all(re.match(r'\d+\. ', l) for l in lines):
            out.append('<ol>' + ''.join(f'<li>{inline(re.sub(r"^[0-9]+[.] ", "", l), link)}</li>' for l in lines) + '</ol>')
        elif all(l.startswith('>') for l in lines):
            out.append('<div class="note"><p>' + inline(' '.join(l.lstrip('> ') for l in lines), link) + '</p></div>')
        elif lines[0].startswith('[TREVOR:'):
            if show_placeholders:
                t = ' '.join(lines)[8:].rstrip(']').strip()
                out.append(f'<p class="trevor"><b>TREVOR:</b> {e(t)}</p>')
        else:
            first = lede and not any(o.startswith('<p') for o in out)
            out.append(('<p class="lede">' if first else '<p>') + inline(' '.join(lines), link) + '</p>')
    return '\n'.join(out)


def _raw_or_blocks(inner, link, **kw):
    parts = re.split(r'^@@html\n(.*?)^@@\s*$', inner, flags=re.M | re.S)
    return ''.join(p if i % 2 else blocks(p, link, **kw) for i, p in enumerate(parts))


BLOCK = re.compile(r'^::: ?(\w+)([^\n]*)\n(.*?)^:::\s*$', re.M | re.S)


def article(g, link, toc=None, show_placeholders=True, h2_hook=None):
    """The article body as HTML. Rail blocks become <aside class="rail ...">."""
    src, out, pos, lede = g['body'], [], 0, True
    kw = dict(show_placeholders=show_placeholders)
    for m in BLOCK.finditer(src):
        before = src[pos:m.start()]
        out.append(blocks(before, link, toc=toc, lede=lede, h2_hook=h2_hook, **kw))
        if before.strip():
            lede = False
        kind, arg, inner = m.group(1), m.group(2).strip(), m.group(3)
        if kind == 'rail':
            variant, _, head = arg.partition('|')
            variant = variant.strip() or 'plain'
            if variant not in ('quick', 'box', 'navy', 'quote', 'plain'):
                raise SystemExit(f"Guide {g.get('slug')}: unknown rail type '{variant}'")
            h = f'<p class="rh">{e(head.strip())}</p>' if head.strip() else ''
            if variant == 'quote':
                lines = inner.strip().split('\n')
                body = ' '.join(l for l in lines if not l.startswith('-- '))
                by = [l[3:] for l in lines if l.startswith('-- ')]
                content = f'<p>{inline(body, link)}</p>' + (f'<span class="by">{e(by[0])}</span>' if by else '')
            else:
                content = _raw_or_blocks(inner, link, **kw)
            if head.strip():  # a named rail is a labeled landmark; an unnamed one is plain content
                out.append(f'<aside class="rail {variant}" aria-label="{e(head.strip())}">{h}{content}</aside>')
            else:
                out.append(f'<div class="rail {variant}">{h}{content}</div>')
        elif kind == 'table':  # a data table in the article column (issue #1153), raw HTML inside @@html
            out.append(f'<div class="g-table">{_raw_or_blocks(inner, link, **kw)}</div>')
        elif kind == 'wide':
            # headings inside a wide block still go in the table of contents
            out.append(f'<div class="wide {e(arg)}">{_raw_or_blocks(inner, link, toc=toc, **kw)}</div>')
        else:
            raise SystemExit(f"Guide {g.get('slug')}: unknown block '::: {kind}'")
        pos = m.end()
    out.append(blocks(src[pos:], link, toc=toc, lede=lede, h2_hook=h2_hook, **kw))
    return '\n'.join(o for o in out if o)


def word_count(g):
    return len(re.sub(r':::.*|@@.*|<[^>]+>|\[TREVOR:[^\]]*\]', ' ', g['body']).split())
