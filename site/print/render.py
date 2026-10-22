#!/usr/bin/env python3
"""Turn a guide file (header lines, ---, article) into a print-ready HTML page.

Article syntax: ## / ### headings, - and 1. lists, - [ ] checklist, > note, **bold**,
[text](url), [TREVOR: ...] placeholders. Blocks:
  ::: rail <quick|box|navy|quote|plain> [| Heading]   ... :::   floats into the side rail
  ::: wide [printme]                                  ... :::   spans main column and rail
  ::: html                                            ... :::   raw HTML (inside a rail block)
  ::: pagebreak :::
In a quote block, a line starting with "-- " is the attribution.
"""
import html, re, sys, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = ['The week before', 'Exam day', 'If you failed', 'Second try']
AUTHOR = {'name': 'Trevor Phillips',
          'cred': 'Licensed life, health, property and casualty insurance producer',
          'bio': 'Trevor holds life, health, property and casualty producer licenses and passed each of his licensing exams on the first try. '
                 'He started Pass the License to give people the free, well-explained practice questions he had trouble finding when he studied.'}

def e(s): return html.escape(s, quote=True)

def inline(s):
    s = e(s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>', s)
    return s

def blocks_html(src, lede=False):
    out = []
    for blk in re.split(r'\n\s*\n', src.strip()):
        lines = [l.rstrip() for l in blk.strip().split('\n')]
        if not lines or not lines[0]: continue
        while lines and lines[0].startswith('#'):
            l = lines.pop(0)
            if l.startswith('### '): out.append(f'<h3>{inline(l[4:])}</h3>')
            elif l.startswith('## '): out.append(f'<h2>{inline(l[3:])}</h2>')
        if not lines: continue
        if all(l.startswith('- [ ] ') for l in lines):
            out.append('<ul class="check">' + ''.join(f'<li>{inline(l[6:])}</li>' for l in lines) + '</ul>')
        elif all(l.startswith('- ') for l in lines):
            out.append('<ul>' + ''.join(f'<li>{inline(l[2:])}</li>' for l in lines) + '</ul>')
        elif all(re.match(r'\d+\. ', l) for l in lines):
            out.append('<ol>' + ''.join(f'<li>{inline(re.sub(r"^[0-9]+[.] ", "", l))}</li>' for l in lines) + '</ol>')
        elif all(l.startswith('>') for l in lines):
            out.append('<div class="note">' + inline(' '.join(l.lstrip('> ') for l in lines)) + '</div>')
        elif lines[0].startswith('[TREVOR:'):
            t = ' '.join(lines)[8:].rstrip(']').strip()
            out.append(f'<span class="trevor"><b>TREVOR:</b> {e(t)}</span>')
        else:
            cls = ' class="lede"' if lede and not any(o.startswith('<p') for o in out) else ''
            out.append(f'<p{cls}>' + inline(' '.join(lines)) + '</p>')
    return '\n'.join(out)

def render_body(src):
    out, pos = [], 0
    pat = re.compile(r'^::: ?(\w+)([^\n]*)\n(.*?)^:::\s*$', re.M | re.S)
    first = True
    for m in pat.finditer(src):
        out.append(blocks_html(src[pos:m.start()], lede=first)); first = False if src[pos:m.start()].strip() else first
        kind, arg, inner = m.group(1), m.group(2).strip(), m.group(3)
        if kind == 'rail':
            variant, _, head = arg.partition('|')
            variant = variant.strip() or 'plain'
            h = f'<p class="rh">{e(head.strip())}</p>' if head.strip() else ''
            if variant == 'quote':
                body_lines = [l for l in inner.strip().split('\n') if not l.startswith('-- ')]
                by = [l[3:] for l in inner.strip().split('\n') if l.startswith('-- ')]
                content = f'<p>{inline(" ".join(body_lines))}</p>' + (f'<span class="by">{e(by[0])}</span>' if by else '')
            else:
                content = rail_inner(inner)
            out.append(f'<aside class="rail {variant}">{h}{content}</aside>')
        elif kind == 'wide':
            out.append(f'<div class="wide {e(arg)}">{rail_inner(inner)}</div>')
        elif kind == 'pagebreak':
            out.append('<div class="pagebreak"></div>')
        pos = m.end()
    out.append(blocks_html(src[pos:], lede=first))
    return '\n'.join(out)

def rail_inner(inner):
    # ::: html sub-blocks are raw; everything else is article syntax
    parts = re.split(r'^@@html\n(.*?)^@@\s*$', inner, flags=re.M | re.S)
    out = []
    for i, p in enumerate(parts):
        out.append(p if i % 2 else blocks_html(p))
    return ''.join(out)

def render(path):
    raw = open(path, encoding='utf-8').read()
    head, _, body = raw.partition('\n---\n')
    meta = {}
    for l in head.strip().split('\n'):
        k, _, v = l.partition(':'); meta[k.strip()] = v.strip()
    words = len(re.sub(r':::.*|@@.*|<[^>]+>', ' ', body).split())
    mins = max(1, round(words / 220))
    h1 = e(meta['h1'])
    if meta.get('mark'):
        h1 = h1.replace(e(meta['mark']), f'<span class="mk">{e(meta["mark"])}</span>', 1)
    step = int(meta['step'])
    tl = ''.join(f'<span class="step{" on" if i == step else ""}"><i></i>{s}</span>' for i, s in enumerate(STEPS, 1))
    quick = f'<aside class="rail quick"><p class="rh">Quick answer</p><p>{inline(meta["quick"])}</p></aside>'
    logo = 'logo-dark-bg.svg'
    tag = meta.get('tag', 'Draft for review')
    doc = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{e(meta["h1"])} | Pass the License</title>
<link rel="stylesheet" href="guide.css"></head><body>
<header class="mast">
  <div class="mast-top"><img src="{logo}" alt="Pass the License">{f'<span class="tag">{e(tag)}</span>' if tag else ''}</div>
  <p class="kicker">Exam guide {step} of 4 &nbsp;|&nbsp; {e(STEPS[step-1])}</p>
  <h1>{h1}</h1>
  <p class="deck">{inline(meta["deck"])}</p>
  <div class="timeline"><span class="lab">Exam timeline</span>{tl}</div>
</header>
<div class="byline"><span class="avatar">TP</span>
  <span class="who">By <b>{AUTHOR["name"]}</b><br>{AUTHOR["cred"]}</span>
  <span class="meta">Updated {e(meta["updated"])}<br>{mins} min read</span></div>
<main class="body">
{quick}
{render_body(body)}
<div class="author"><span class="avatar">TP</span><div><p class="nm">About the author: {AUTHOR["name"]}</p><p>{AUTHOR["bio"]}</p></div>
<div class="site"><b>passthelicense.com</b>Free practice tests for<br>every state</div></div>
<p class="disc">This guide is general information to help you prepare. It is not legal advice. Exam rules, ID requirements and retake policies are set by each state and its testing vendor and can change; your state's candidate handbook is the final word. Pass the License is not affiliated with Pearson VUE, PSI, Prometric or any state insurance department.</p>
</main></body></html>'''
    bad = sorted({c for c in doc if ord(c) > 127})
    if bad: raise SystemExit(f'{path}: non-ASCII characters {bad}')
    return doc, meta

if __name__ == '__main__':
    out = {}
    for p in sys.argv[1:]:
        doc, meta = render(p)
        slug = os.path.basename(p)[:-4]
        open(os.path.join(HERE, slug + '.html'), 'w').write(doc)
        out[slug] = meta.get('short', meta['h1'])
    json.dump(out, open(os.path.join(HERE, 'out', 'index.json'), 'w'))
    print('rendered', list(out))
