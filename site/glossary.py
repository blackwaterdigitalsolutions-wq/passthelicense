"""Glossary pages built from the flashcard banks (issues #218, #467).

One page per exam family: Life and Health, Property and Casualty, and one securities glossary that
covers every securities exam (a card can belong to several). Every term is in the page's HTML, so the
page works without JavaScript and search engines can read it; site/src/glossary.js adds instant
search, the exam filter and the A-Z / By topic switch on top.

entries(cards)          -> terms sorted A-Z, each with a letter and a page anchor
letters_html(...)       -> the A-Z sections
topics_html(...)        -> the "browse by topic" table of contents
jump_html(...)          -> the letter links
structured_data(...)    -> DefinedTermSet markup
top_terms(...)          -> the terms used most in an exam's practice questions (glossary hub, issue #1075)
top_terms_html(...)     -> the hub's A-Z list of those terms
"""
import html
import json
import re

from flashcards import slug


def e(s):
    return html.escape(str(s), quote=True)


def _sort_key(term):
    return re.sub(r'[^a-z0-9]+', '', term.lower()) or term.lower()


def entries(cards):
    """Cards as glossary entries, sorted by term, with a letter group and a unique anchor per term."""
    out, used = [], set()
    for c in sorted(cards, key=lambda c: (_sort_key(c['term']), c['term'])):
        first = next((ch for ch in c['term'] if ch.isalnum()), '#')
        anchor, n = slug(c['term']) or 'term', 2
        base = anchor
        while anchor in used:
            anchor, n = f'{base}-{n}', n + 1
        used.add(anchor)
        out.append(dict(c, anchor=anchor, letter=first.upper() if first.isalpha() else '#'))
    return out


def _term_html(t, by_term, study_url, exam_names):
    """One term. `by_term` maps lower-case term -> entry for 'see also' links; `study_url(entry)` gives the flashcard link or ''."""
    exams = ' '.join(sorted(t['exams'])) if t.get('exams') else ''
    attrs = f' data-exams="{e(exams)}"' if exams else ''
    out = f'<div class="gl-term" id="{e(t["anchor"])}"{attrs}><dt><a class="gl-name" href="#{e(t["anchor"])}">{e(t["term"])}</a>'
    if t.get('exams') and exam_names:
        out += ' <span class="gl-tags">' + ''.join(f'<span>{e(exam_names[x])}</span>' for x in sorted(t['exams'], key=list(exam_names).index) if x in exam_names) + '</span>'
    out += f'</dt><dd><p>{e(t["definition"])}</p>'
    if t['aka']:
        out += f'<p class="gl-aka">Also called: {e("; ".join(t["aka"]))}</p>'
    rel = [by_term[r.lower()] for r in t['related'] if r.lower() in by_term and by_term[r.lower()]['anchor'] != t['anchor']]
    if rel:
        out += '<p class="gl-also">See also: ' + ', '.join(f'<a href="#{e(r["anchor"])}">{e(r["term"])}</a>' for r in rel) + '</p>'
    links = []
    su = study_url(t)
    if su:
        urls = f' data-study-exams="{e(json.dumps(su))}"' if isinstance(su, dict) else ''
        href = next(iter(su.values())) if urls else su
        links.append(f'<a class="gl-study" href="{e(href)}"{urls}>Study this card</a>')
    if t.get('src') and t.get('url'):
        links.append(f'<span class="gl-src">Source: <a href="{e(t["url"])}" target="_blank" rel="nofollow noopener">{e(t["src"])}</a></span>')
    elif t.get('src'):
        links.append(f'<span class="gl-src">Source: {e(t["src"])}</span>')
    if links:
        out += '<p class="gl-links">' + ' '.join(links) + '</p>'
    return out + '</dd></div>'


def letters_html(items, study_url, exam_names=None, ad_html=''):
    """A-Z sections. `ad_html` goes in once, after the middle section."""
    by_term = {t['term'].lower(): t for t in items}
    groups = {}
    for t in items:
        groups.setdefault(t['letter'], []).append(t)
    order = sorted(groups, key=lambda L: (L == '#', L))
    ad_after = max(len(order) // 2 - 1, 0)  # the middle section, or the only one
    out = ''
    for i, L in enumerate(order):
        out += (f'<section class="gl-letter" id="letter-{"num" if L == "#" else L.lower()}" data-letter="{e(L)}" aria-labelledby="h-{i}">'
                f'<h2 id="h-{i}">{e(L)}</h2><dl>' + ''.join(_term_html(t, by_term, study_url, exam_names) for t in groups[L]) + '</dl></section>')
        if i == ad_after and ad_html:
            out += ad_html
    return out


# Search box example: the first of these the glossary has (audit 2026-12-10: securities said "premium").
_EXAMPLES = ('beneficiary', 'escrow', 'easement', 'deductible', 'margin', 'mutual fund', 'right of way', 'blind spot', 'air brake',
             'jackknife', 'converter dolly', 'placard', 'cargo tank', 'kingpin', 'emergency exit', 'danger zone', 'premium')

def example_term(items):
    """A familiar term from this glossary: the first of _EXAMPLES that starts one of its terms, else a mid-length term."""
    names = sorted(t['term'] for t in items)
    for w in _EXAMPLES:
        hit = next((n for n in names if n.lower() == w or n.lower().startswith(w + ' ')), None)
        if hit:
            return w
    mid = [n for n in names if 6 <= len(n) <= 14 and n.isascii() and not n.isupper()]
    return (mid or names or ['a term'])[0].lower()

def tools_html(exams, items=()):
    """Search box, exam filter and A-Z / By topic tabs (issue #968). Built here, not by glossary.js, so the page
    does not jump when the script runs; the template shows it only when JavaScript is on."""
    out = ('<div class="gl-search"><label for="gl-q">Search terms and definitions</label>'
           f'<input id="gl-q" type="search" autocomplete="off" spellcheck="false" placeholder="Search, like {e(example_term(items))}"></div>')
    if len(exams) > 1:
        out += ('<fieldset class="gl-exams"><legend>Show terms for</legend><label class="gl-chip"><input type="radio" name="gl-exam" value="" checked>'
                '<span>All exams</span></label>' +
                ''.join(f'<label class="gl-chip"><input type="radio" name="gl-exam" value="{e(x["t"])}"><span>{e(x["n"])}</span></label>' for x in exams) +
                '</fieldset>')
    out += ('<div class="gl-tabs" role="tablist" aria-label="How to browse"><button type="button" role="tab" id="gl-tab-az" aria-controls="gl-az" aria-selected="true">A-Z</button>'
            '<button type="button" role="tab" id="gl-tab-topics" aria-controls="gl-topics" aria-selected="false" tabindex="-1">By topic</button></div>')
    return out


def jump_html(items):
    letters = sorted({t['letter'] for t in items}, key=lambda L: (L == '#', L))
    return ''.join(f'<a href="#letter-{"num" if L == "#" else L.lower()}" data-letter="{e(L)}">{e(L)}</a>' for L in letters)


def topics_html(groups, anchors):
    """groups: [{'label', 'exam' (tag or ''), 'topics': [{'name', 'ids': [card ids]}]}]; anchors: card id -> entry."""
    out = ''
    for g in groups:
        attr = f' data-exam="{e(g["exam"])}"' if g.get('exam') else ''
        out += f'<div class="gl-group"{attr}>' + (f'<h3>{e(g["label"])}</h3>' if g.get('label') else '')
        for t in g['topics']:
            terms = sorted((anchors[i] for i in t['ids'] if i in anchors), key=lambda x: (_sort_key(x['term']), x['term']))
            if not terms:
                continue
            out += (f'<div class="gl-topic"><h4>{e(t["name"])} <span class="muted">{len(terms)}</span></h4><ul class="gl-tl">' +
                    ''.join(f'<li><a href="#{e(x["anchor"])}">{e(x["term"])}</a></li>' for x in terms) + '</ul></div>')
        out += '</div>'
    return out


def structured_data(name, url, items, base_url):
    """DefinedTermSet with each term's name and link. Definitions are left out on purpose: they are already
    in the page text, and repeating them here would add about 45 KB to every glossary page."""
    return {'@context': 'https://schema.org', '@type': 'DefinedTermSet', 'name': name, 'url': url,
            'hasDefinedTerm': [{'@type': 'DefinedTerm', 'name': t['term'], 'url': f'{base_url}#{t["anchor"]}'} for t in items]}


def _variants(t):
    """Ways a term shows up in question text: the term without any parenthetical, the parenthetical
    (usually an acronym), and multi-word or acronym 'also called' names (a one-word alias like 'spread'
    matches too much unrelated text)."""
    term = t['term']
    out = [re.sub(r'\s*\([^)]*\)', '', term).strip()]
    out += [m.strip() for m in re.findall(r'\(([^)]*)\)', term) if m.strip().isupper()]
    out += [a for a in (t.get('aka') or []) if ' ' in a.strip() or a.strip().isupper()]
    return [v for v in dict.fromkeys(out) if len(v) >= 2]


_WORD = re.compile(r'[A-Za-z0-9]+')


def _grams(text, wanted):
    """The term keys from `wanted` (a set of n-gram keys, see _key) that appear in `text`. Only word runs that
    start with the first word of some key are built, so this is a set lookup per word, not a regex scan."""
    words = _WORD.findall(text)
    low = [w.lower() for w in words]
    firsts, lens = wanted['firsts'], wanted['lens']
    out = set()
    for i, w in enumerate(low):
        if w in firsts:
            for n in lens:
                if i + n <= len(words):
                    g = tuple(low[i:i + n])
                    if g in wanted['keys']:
                        out.add(g)
        if words[i] in firsts:
            for n in lens:
                if i + n <= len(words):
                    g = ('=',) + tuple(words[i:i + n])
                    if g in wanted['keys']:
                        out.add(g)
    return out


def _key(v):
    """A variant as the n-gram key _grams makes: acronyms keep their case, everything else is lower case."""
    words = _WORD.findall(v)
    return (('=',) + tuple(words)) if v.isupper() else tuple(w.lower() for w in words)


def top_terms(items, texts, n, max_share=0.2):
    """The n terms used in the most practice questions (`texts`, one string per question), most used first.
    Whole words, case-insensitive (acronyms match case, so 'IRA' does not count 'ira'). A term in more than
    `max_share` of the questions is background vocabulary ('insurance', 'insured') and is skipped, so the
    list favors terms a reader is likely to look up. Counting is one pass over the questions (word n-grams),
    so the build stays fast (issue #1088 review: tests rebuild the site many times)."""
    if not texts:
        return []
    keys = {t['anchor']: [k for k in (_key(v) for v in _variants(t)) if k and k != ('=',)] for t in items}
    allk = {k for ks in keys.values() for k in ks}
    wanted = {'keys': allk, 'firsts': {k[1] if k[0] == '=' else k[0] for k in allk},
              'lens': sorted({len(k) - (k[0] == '=') for k in allk})}
    df = {}
    for x in texts:
        for g in _grams(x, wanted):
            df[g] = df.get(g, 0) + 1
    cap = max_share * len(texts)
    scored = []
    for t in items:
        # A term with several names counts its most-used name (cheap, and close enough for a ranking).
        hits = max((df.get(k, 0) for k in keys[t['anchor']]), default=0)
        if 0 < hits <= cap:
            scored.append((hits, t))
    scored.sort(key=lambda x: (-x[0], _sort_key(x[1]['term'])))
    return [t for _, t in scored[:n]]


def top_terms_html(picks):
    """picks: [(entry, glossary label, page href)]. One A-Z list; a term in several glossaries is one line
    with a link per glossary."""
    merged = {}
    for t, label, href in picks:
        key = _sort_key(t['term'])
        row = merged.setdefault(key, {'term': t['term'], 'letter': t['letter'], 'links': []})
        if (label, href) not in [(a, b) for a, b, _ in row['links']]:
            row['links'].append((label, href, t['anchor']))
    rows = sorted(merged.values(), key=lambda r: (r['letter'] == '#', _sort_key(r['term']), r['term']))
    letters = []
    for r in rows:
        if not letters or letters[-1][0] != r['letter']:
            letters.append((r['letter'], []))
        letters[-1][1].append(r)
    out = '<div class="gl-top">'
    for L, rs in letters:
        out += f'<div class="gl-top-letter"><h3>{e(L)}</h3><ul>'
        for r in rs:
            first = r['links'][0]
            out += f'<li><a href="{e(first[1])}#{e(first[2])}">{e(r["term"])}</a>'
            out += ' <span class="gl-tags">' + ''.join(
                f'<a href="{e(h)}#{e(a)}">{e(lb)}</a>' for lb, h, a in r['links']) + '</span></li>'
        out += '</ul></div>'
    return out + '</div>'

