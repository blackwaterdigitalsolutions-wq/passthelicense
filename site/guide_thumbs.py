"""Thumbnail art for the Guides section (issue #477).

Each guide gets a small illustration on the guides index and on the next and
related cards. They are inline SVG drawn here, so there are no image files to
load or keep in step, they stay sharp at any size, and they use the same navy
and yellow as the rest of the site. The art is decoration only: aria-hidden,
no text inside, and the card's own title carries the meaning.

kind_for(guide) picks the picture from the guide's timeline step (the same
1-4 as the timeline strip in the masthead), then falls back to its stage, so a
new guide gets a sensible thumbnail without any extra setup.
"""

import math

NAVY, NAVY_2, YELLOW, INK, PAPER, PALE, MID = '#1d2b6b', '#2a3c8f', '#ffe14d', '#141b3d', '#ffffff', '#d9deea', '#8e9acb'

KINDS = {}


def _dots():
    """Dotted corner, like the masthead on the article pages."""
    return ''.join(f'<circle cx="{268 + c * 14}" cy="{16 + r * 14}" r="2.2" fill="#fff" opacity=".2"/>'
                   for r in range(4) for c in range(4))


def _frame(art, fit):
    return (f'<svg class="gthumb" viewBox="0 0 320 180" preserveAspectRatio="xMidYMid {fit}" aria-hidden="true" focusable="false">'
            f'<rect width="320" height="180" fill="{NAVY}"/>'
            f'<circle cx="40" cy="170" r="92" fill="{NAVY_2}" opacity=".55"/>'
            f'{_dots()}{art}</svg>')


def _kind(fn):
    KINDS[fn.__name__.lstrip('_')] = fn
    return fn


@_kind
def _calendar():
    """Week before: a calendar with the days ticking off."""
    cells = ''
    for r in range(3):
        for c in range(5):
            i = r * 5 + c
            x, y = 118 + c * 21, 92 + r * 20
            if i < 9:
                cells += f'<circle cx="{x}" cy="{y}" r="7" fill="{NAVY}"/><path d="M{x-3.4} {y}l2.4 2.6 4.6-5" fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>'
            elif i == 9:
                cells += f'<circle cx="{x}" cy="{y}" r="7.5" fill="{YELLOW}" stroke="{INK}" stroke-width="2"/>'
            else:
                cells += f'<circle cx="{x}" cy="{y}" r="6.5" fill="{PALE}"/>'
    return (f'<g transform="rotate(-4 160 92)"><rect x="92" y="32" width="136" height="124" rx="12" fill="{PAPER}"/>'
            f'<path d="M92 44a12 12 0 0 1 12-12h112a12 12 0 0 1 12 12v22H92z" fill="{YELLOW}"/>'
            f'<rect x="124" y="24" width="9" height="20" rx="4.5" fill="{INK}"/><rect x="187" y="24" width="9" height="20" rx="4.5" fill="{INK}"/>'
            f'<rect x="112" y="46" width="52" height="7" rx="3.5" fill="{INK}" opacity=".85"/>{cells}</g>'
            f'<circle cx="232" cy="142" r="22" fill="{YELLOW}" stroke="{INK}" stroke-width="2.5"/>'
            f'<path d="M222 142l7 7.5 13-15" fill="none" stroke="{INK}" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>')


@_kind
def _examday():
    """Exam day: the clock and the photo ID you bring."""
    ticks = ''
    for i in range(12):
        a = i * math.pi / 6
        ticks += (f'<path d="M{104 + 38 * math.sin(a):.1f} {96 - 38 * math.cos(a):.1f}L{104 + 33 * math.sin(a):.1f} {96 - 33 * math.cos(a):.1f}" '
                  f'stroke="{INK}" stroke-width="2.4" stroke-linecap="round"/>')
    return (f'<circle cx="104" cy="96" r="46" fill="{PAPER}" stroke="{YELLOW}" stroke-width="5"/>{ticks}'
            f'<path d="M104 96V68" stroke="{INK}" stroke-width="4.5" stroke-linecap="round"/><path d="M104 96l20 12" stroke="{INK}" stroke-width="4.5" stroke-linecap="round"/>'
            f'<circle cx="104" cy="96" r="5" fill="{YELLOW}" stroke="{INK}" stroke-width="2"/>'
            f'<g transform="rotate(6 220 100)"><rect x="168" y="62" width="104" height="72" rx="9" fill="{PAPER}"/>'
            f'<path d="M168 71a9 9 0 0 1 9-9h86a9 9 0 0 1 9 9v10H168z" fill="{YELLOW}"/>'
            f'<circle cx="193" cy="105" r="9" fill="{NAVY}"/><path d="M178 128a15 13 0 0 1 30 0z" fill="{NAVY}"/>'
            f'<rect x="220" y="94" width="38" height="6" rx="3" fill="{PALE}"/><rect x="220" y="107" width="30" height="6" rx="3" fill="{PALE}"/><rect x="220" y="120" width="34" height="6" rx="3" fill="{PALE}"/></g>')


@_kind
def _report():
    """If you failed: a score report with the weak spot circled."""
    bars = [(68, 82, NAVY), (88, 58, NAVY), (108, 34, YELLOW), (128, 70, NAVY)]
    rows = ''.join(f'<rect x="116" y="{y}" width="{w}" height="11" rx="5.5" fill="{c}"' + (f' stroke="{INK}" stroke-width="2"' if c == YELLOW else '') + '/>' for y, w, c in bars)
    return (f'<g transform="rotate(-3 160 92)"><rect x="96" y="26" width="128" height="134" rx="10" fill="{PAPER}"/>'
            f'<rect x="114" y="42" width="56" height="8" rx="4" fill="{INK}" opacity=".85"/><rect x="114" y="55" width="36" height="5" rx="2.5" fill="{PALE}"/>{rows}'
            f'<path d="M184 62v76" stroke="{INK}" stroke-width="2" stroke-dasharray="4 4"/></g>'
            f'<circle cx="226" cy="124" r="26" fill="none" stroke="{YELLOW}" stroke-width="6"/>'
            f'<path d="M245 143l22 22" stroke="{YELLOW}" stroke-width="9" stroke-linecap="round"/>')


@_kind
def _retry():
    """Second try: coming back around, this time with a check mark."""
    return (f'<path d="M222 70A58 58 0 1 0 214 132" fill="none" stroke="{YELLOW}" stroke-width="11" stroke-linecap="round"/>'
            f'<path d="M232 44l-2 38-34-14z" fill="{YELLOW}" stroke="{YELLOW}" stroke-width="3" stroke-linejoin="round" transform="rotate(8 220 66)"/>'
            f'<circle cx="160" cy="98" r="34" fill="{PAPER}"/>'
            f'<path d="M144 99l11 12 22-25" fill="none" stroke="{NAVY}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>')


@_kind
def _rules():
    """Retake rules by state: a table with a pin on your state."""
    rows = ''.join(f'<rect x="108" y="{y}" width="{w}" height="9" rx="4.5" fill="{PALE}"/><rect x="190" y="{y}" width="{w2}" height="9" rx="4.5" fill="{PALE}"/>'
                   for y, w, w2 in [(78, 52, 40), (98, 44, 52), (118, 56, 34), (138, 48, 46)])
    return (f'<rect x="92" y="28" width="136" height="132" rx="10" fill="{PAPER}"/>'
            f'<path d="M92 38a10 10 0 0 1 10-10h116a10 10 0 0 1 10 10v24H92z" fill="{YELLOW}"/>'
            f'<rect x="108" y="40" width="62" height="8" rx="4" fill="{INK}" opacity=".85"/>{rows}'
            f'<path d="M232 60c-17 0-30 13-30 29 0 22 30 50 30 50s30-28 30-50c0-16-13-29-30-29z" fill="{YELLOW}" stroke="{INK}" stroke-width="3"/>'
            f'<circle cx="232" cy="89" r="10" fill="{NAVY}"/>')


@_kind
def _practice():
    """Practice test: answer bubbles with one filled in."""
    qs = ''
    for i, y in enumerate((50, 90, 130)):
        qs += f'<rect x="98" y="{y - 4}" width="{64 - i * 8}" height="8" rx="4" fill="{PALE}"/>'
        for j in range(3):
            x = 188 + j * 22
            if j == (1, 0, 2)[i]:
                qs += f'<circle cx="{x}" cy="{y}" r="8" fill="{YELLOW}" stroke="{INK}" stroke-width="2.4"/>'
            else:
                qs += f'<circle cx="{x}" cy="{y}" r="7.5" fill="none" stroke="{MID}" stroke-width="2.2"/>'
    return f'<rect x="80" y="22" width="168" height="136" rx="12" fill="{PAPER}"/>{qs}'


@_kind
def _book():
    """Fallback for guides with no step: an open book."""
    return (f'<path d="M160 52c-18-12-46-14-70-8v94c24-6 52-4 70 8 18-12 46-14 70-8V44c-24-6-52-4-70 8z" fill="{PAPER}"/>'
            f'<path d="M160 52v94" stroke="{NAVY}" stroke-width="3"/>'
            + ''.join(f'<rect x="{104 + dx}" y="{72 + i * 16}" width="{40 - i * 4}" height="6" rx="3" fill="{PALE}"/>' for dx in (0, 80) for i in range(4)) +
            f'<path d="M214 146l0-34 11 8 11-8v34z" fill="{YELLOW}" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>')


@_kind
def _compare():
    """Which exam do you need: two exam cards side by side, arrows between them, the chosen one ticked (#1417)."""
    def card(x, chosen):
        lines = ''.join(f'<rect x="{x + 16}" y="{y}" width="{w}" height="7" rx="3.5" fill="{PALE}"/>'
                        for y, w in [(78, 54), (94, 44), (110, 50), (126, 36)])
        head = f'<path d="M{x} 46a10 10 0 0 1 10-10h66a10 10 0 0 1 10 10v16h-86z" fill="{YELLOW if chosen else MID}"/>'
        return (f'<rect x="{x}" y="36" width="86" height="112" rx="10" fill="{PAPER}"/>{head}'
                f'<rect x="{x + 16}" y="47" width="36" height="7" rx="3.5" fill="{INK}" opacity=".8"/>{lines}')
    arrows = (f'<path d="M150 80h20m-6-6 6 6-6 6" fill="none" stroke="{YELLOW}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>'
              f'<path d="M170 104h-20m6-6-6 6 6 6" fill="none" stroke="{YELLOW}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>')
    tick = (f'<circle cx="246" cy="146" r="17" fill="{YELLOW}" stroke="{INK}" stroke-width="2.5"/>'
            f'<path d="M238 146l5.5 6 10.5-12" fill="none" stroke="{INK}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>')
    return card(58, False) + card(176, True) + arrows + tick


@_kind
def _steps():
    """Step by step: a checklist with the first steps ticked (#1417)."""
    rows = ''
    for i, y in enumerate((52, 84, 116, 148)):
        done = i < 2
        box = (f'<rect x="{104}" y="{y - 11}" width="22" height="22" rx="6" fill="{YELLOW if done else PAPER}" stroke="{INK if done else MID}" stroke-width="2.4"/>')
        mark = (f'<path d="M109 {y}l4 4.5 8-9" fill="none" stroke="{INK}" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>' if done else '')
        rows += box + mark + f'<rect x="138" y="{y - 4}" width="{(78, 62, 70, 52)[i]}" height="8" rx="4" fill="{PALE}"/>'
    return f'<rect x="84" y="22" width="152" height="148" rx="12" fill="{PAPER}"/>{rows}'


STEP_KIND = {1: 'calendar', 2: 'examday', 3: 'report', 4: 'retry'}
STAGE_KIND = {'Getting started': 'book', 'Studying': 'book', 'Exam week': 'calendar', 'After the exam': 'retry'}


_PHOTO_N = [0]


@_kind
def _photo():
    """Author photo cover (cover: photo in the guide header), for guides told from Trevor's own
    experience. The headshot sits in a yellow ring, with the site's check badge. It is the same
    file the byline uses, loaded from /assets/, so it needs no extra image."""
    _PHOTO_N[0] += 1
    cid = f'gthumb-photo-{_PHOTO_N[0]}'
    return (f'<defs><clipPath id="{cid}"><circle cx="160" cy="90" r="60"/></clipPath></defs>'
            f'<circle cx="160" cy="90" r="67" fill="{YELLOW}"/>'
            f'<circle cx="160" cy="90" r="61" fill="{PAPER}"/>'
            f'<image href="/assets/trevor-headshot.webp" x="100" y="30" width="120" height="120" '
            f'preserveAspectRatio="xMidYMid slice" clip-path="url(#{cid})"/>'
            f'<circle cx="212" cy="138" r="18" fill="{YELLOW}" stroke="{INK}" stroke-width="2.5"/>'
            f'<path d="M204 138l5.5 6 10.5-12" fill="none" stroke="{INK}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>')


def kind_for(g):
    """Picture for a parsed guide (see guide_format.parse). A "cover:" header line naming a
    kind (for example cover: photo) wins over the step and stage defaults."""
    if g.get('cover') in KINDS:
        return g['cover']
    step = g.get('step')
    if step and int(step) in STEP_KIND:
        return STEP_KIND[int(step)]
    return STAGE_KIND.get(g.get('stage'), 'book')


def thumb(kind, fit='slice'):
    """Inline SVG for a kind: calendar, examday, report, retry, rules, practice, book, compare, steps or photo.
    fit='slice' fills the box (cards on the index); fit='meet' shows the whole picture
    in a small or narrow box (next and related cards)."""
    return _frame(KINDS[kind](), fit)
