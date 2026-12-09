"""Charts and tables for topic cheat sheets (issues #1009, #1014).

Every figure is drawn at build time as inline SVG or an HTML table, from numbers in content/cheat_topics.json
or numbers computed here (option payoffs, bond prices, coinsurance), so the printed page and the screen page
match and nothing loads at run time. Each figure lists the flashcards (and, for a worked example, the published
question) it illustrates; build.py checks those IDs. Colors come from CSS classes (site.css, .cs-fig), so the
figures follow the site theme on screen and print in the sheet's navy and yellow.
"""
import re
from html import escape as _e

W, H = 300, 168            # SVG viewBox for charts
PAD_L, PAD_R, PAD_T, PAD_B = 34, 10, 10, 26


def money(v, cents=False):
    """$1,234 or -$1,234 (or with cents)."""
    s = f'{abs(v):,.2f}' if cents else f'{abs(round(v)):,}'
    return ('-$' if v < 0 else '$') + s


def pct(v, places=2):
    t = f'{v:.{places}f}'
    if '.' in t: t = t.rstrip('0').rstrip('.')
    return t + '%'


# ---------------------------------------------------------------- option payoffs
POSITIONS = {
    'long-call':    ('Long call', 'Buy a call'),
    'long-put':     ('Long put', 'Buy a put'),
    'short-call':   ('Short call', 'Write an uncovered call'),
    'short-put':    ('Short put', 'Write a put'),
    'covered-call': ('Covered call', 'Own 100 shares, write a call'),
}


def payoff_per_share(position, s, k, p, cost=None):
    """Profit or loss per share at expiration for stock price s."""
    if position == 'long-call': return max(0.0, s - k) - p
    if position == 'long-put': return max(0.0, k - s) - p
    if position == 'short-call': return p - max(0.0, s - k)
    if position == 'short-put': return p - max(0.0, k - s)
    if position == 'covered-call': return (s - cost) + p - max(0.0, s - k)
    raise ValueError(position)


def payoff_facts(position, k, p, cost=None, shares=100):
    """Breakeven, max gain and max loss for one contract of `shares` shares, as display strings."""
    if position == 'long-call':
        return k + p, 'Unlimited', money(p * shares)
    if position == 'long-put':
        return k - p, money((k - p) * shares) + ' (stock to $0)', money(p * shares)
    if position == 'short-call':
        return k + p, money(p * shares), 'Unlimited'
    if position == 'short-put':
        return k - p, money(p * shares), money((k - p) * shares) + ' (stock to $0)'
    if position == 'covered-call':
        return cost - p, money((k - cost + p) * shares), money((cost - p) * shares) + ' (stock to $0)'
    raise ValueError(position)


def _sx(v, lo, hi): return PAD_L + (v - lo) / (hi - lo) * (W - PAD_L - PAD_R)
def _sy(v, lo, hi): return PAD_T + (hi - v) / (hi - lo) * (H - PAD_T - PAD_B)


def payoff_svg(v, shares=100):
    pos, k, p, cost = v['position'], float(v['strike']), float(v['premium']), v.get('cost')
    cost = float(cost) if cost is not None else None
    span = max(10.0, round(3.5 * p))
    xs = [k - span + i * (2 * span) / 60 for i in range(61)]
    ys = [payoff_per_share(pos, x, k, p, cost) * shares for x in xs]
    lo, hi = min(ys + [0.0]), max(ys + [0.0])
    room = (hi - lo) * 0.18 or 100
    lo, hi = lo - room, hi + room
    x0, x1 = xs[0], xs[-1]
    be, gain, loss = payoff_facts(pos, k, p, cost, shares)
    pts = ' '.join(f'{_sx(x, x0, x1):.1f},{_sy(y, lo, hi):.1f}' for x, y in zip(xs, ys))
    zero = _sy(0, lo, hi)
    # label the breakeven on the side of the dot the line is not on
    rising = payoff_per_share(pos, be + 0.5, k, p, cost) > payoff_per_share(pos, be - 0.5, k, p, cost)
    # profit (above zero) and loss (below zero) areas clipped from one polygon each
    poly = f'{_sx(x0, x0, x1):.1f},{zero:.1f} ' + pts + f' {_sx(x1, x0, x1):.1f},{zero:.1f}'
    gid = f"pf-{pos}-{int(k)}-{int(p * 100)}"
    out = [f'<svg class="cs-chart" viewBox="0 0 {W} {H}" role="img" aria-labelledby="{gid}-t">',
           f'<title id="{gid}-t">{_e(POSITIONS[pos][0])}: profit or loss at expiration for one contract, strike {money(k)}, premium {money(p, True)}'
           f'{", stock bought at " + money(cost) if cost is not None else ""}. Breakeven {money(be, True)}, maximum gain {gain}, maximum loss {loss}.</title>',
           f'<clipPath id="{gid}-up"><rect x="0" y="0" width="{W}" height="{zero:.1f}"/></clipPath>',
           f'<clipPath id="{gid}-dn"><rect x="0" y="{zero:.1f}" width="{W}" height="{H - zero:.1f}"/></clipPath>',
           f'<polygon class="fig-gain" points="{poly}" clip-path="url(#{gid}-up)"/>',
           f'<polygon class="fig-loss" points="{poly}" clip-path="url(#{gid}-dn)"/>',
           f'<line class="fig-axis" x1="{PAD_L}" y1="{zero:.1f}" x2="{W - PAD_R}" y2="{zero:.1f}"/>',
           f'<line class="fig-grid" x1="{_sx(k, x0, x1):.1f}" y1="{PAD_T}" x2="{_sx(k, x0, x1):.1f}" y2="{H - PAD_B}"/>',
           f'<polyline class="fig-line" points="{pts}"/>',
           f'<circle class="fig-dot" cx="{_sx(be, x0, x1):.1f}" cy="{zero:.1f}" r="3.2"/>',
           f'<text class="fig-lab fig-halo" x="{_sx(be, x0, x1) + (-6 if rising else 6):.1f}" y="{zero - 6:.1f}" '
           f'text-anchor="{"end" if rising else "start"}">BE {money(be, True)}</text>',
           f'<text class="fig-tick" x="{_sx(k, x0, x1):.1f}" y="{H - PAD_B + 11}" text-anchor="middle">Strike {money(k)}</text>',
           f'<text class="fig-tick" x="{PAD_L}" y="{H - PAD_B + 11}">{money(x0)}</text>',
           f'<text class="fig-tick" x="{W - PAD_R}" y="{H - PAD_B + 11}" text-anchor="end">{money(x1)}</text>',
           f'<text class="fig-tick" x="{(PAD_L + W - PAD_R) / 2:.1f}" y="{H - 3}" text-anchor="middle">Stock price at expiration</text>',
           f'<text class="fig-tick" x="{PAD_L - 4}" y="{zero + 3:.1f}" text-anchor="end">$0</text>',
           f'<text class="fig-tick fig-up" x="{PAD_L - 4}" y="{PAD_T + 8}" text-anchor="end">Gain</text>',
           f'<text class="fig-tick fig-dn" x="{PAD_L - 4}" y="{H - PAD_B - 2}" text-anchor="end">Loss</text>',
           '</svg>']
    facts = [('Breakeven', money(be, True)), ('Max gain', gain), ('Max loss', loss)]
    cap = f"{POSITIONS[pos][1]}: strike {money(k)}, premium {money(p, True)}" + (f", shares bought at {money(cost)}" if cost is not None else '')
    return ''.join(out), cap, facts


# ---------------------------------------------------------------- bond price and yield
def bond_price(coupon_pct, years, ytm_pct, face=1000.0):
    """Price of a semiannual-coupon bond."""
    c, n, r = face * coupon_pct / 100 / 2, int(years * 2), ytm_pct / 100 / 2
    if r == 0: return c * n + face
    return c * (1 - (1 + r) ** -n) / r + face * (1 + r) ** -n


def price_yield_svg(v):
    cpn, yrs = float(v['coupon']), float(v['years'])
    ys = [float(v['yield_from']) + i * (float(v['yield_to']) - float(v['yield_from'])) / 40 for i in range(41)]
    ps = [bond_price(cpn, yrs, y) for y in ys]
    lo, hi = min(ps) * 0.95, max(ps) * 1.03
    x0, x1 = ys[0], ys[-1]
    pts = ' '.join(f'{_sx(y, x0, x1):.1f},{_sy(p, lo, hi):.1f}' for y, p in zip(ys, ps))
    par_y = _sy(1000, lo, hi)
    marks = [(y, bond_price(cpn, yrs, y)) for y in v['marks']]
    out = [f'<svg class="cs-chart" viewBox="0 0 {W} {H}" role="img" aria-labelledby="py-t">',
           f'<title id="py-t">Price of a {pct(cpn)} coupon, {int(yrs)}-year bond as market yields change: ' +
           ', '.join(f'{money(p)} at {pct(y)}' for y, p in marks) + '.</title>',
           f'<line class="fig-grid" x1="{PAD_L}" y1="{par_y:.1f}" x2="{W - PAD_R}" y2="{par_y:.1f}"/>',
           f'<polyline class="fig-line" points="{pts}"/>']
    for y, p in marks:
        cx, cy = _sx(y, x0, x1), _sy(p, lo, hi)
        lab = 'Premium' if p > 1000.5 else 'Discount' if p < 999.5 else 'Par'
        out += [f'<circle class="fig-dot" cx="{cx:.1f}" cy="{cy:.1f}" r="3.2"/>',
                f'<text class="fig-lab" x="{cx + (6 if p >= 999.5 else -6):.1f}" y="{cy + (-6 if p >= 999.5 else 12):.1f}" '
                f'text-anchor="{"start" if p >= 999.5 else "end"}">{lab} {money(p)}</text>']
    out += [f'<text class="fig-tick" x="{PAD_L}" y="{H - PAD_B + 11}">{pct(x0)}</text>',
            f'<text class="fig-tick" x="{W - PAD_R}" y="{H - PAD_B + 11}" text-anchor="end">{pct(x1)}</text>',
            f'<text class="fig-tick" x="{(PAD_L + W - PAD_R) / 2:.1f}" y="{H - 3}" text-anchor="middle">Market interest rate (yield)</text>',
            f'<text class="fig-tick" x="{PAD_L - 4}" y="{PAD_T + 8}" text-anchor="end">Price</text>',
            f'<line class="fig-axis" x1="{PAD_L}" y1="{H - PAD_B}" x2="{W - PAD_R}" y2="{H - PAD_B}"/>',
            '</svg>']
    cap = f"{pct(cpn)} coupon, {int(yrs)} years to maturity, semiannual interest"
    facts = [(f'At {pct(y)}', money(p)) for y, p in marks]
    return ''.join(out), cap, facts


# ---------------------------------------------------------------- horizontal bars
def bars_svg(v, items):
    """items: [(label, value, value text, kind)] with kind '', 'gain' or 'loss'. Values share one scale."""
    vmax = max(x[1] for x in items) or 1
    row, top = 26, 6
    h = top + row * len(items) + 4
    lab_w = float(v.get('label_width', 92))
    span = W - lab_w - max(66, 8 + 5.6 * max(len(x[2]) for x in items))  # leave room for the longest value text
    out = [f'<svg class="cs-chart cs-bars" viewBox="0 0 {W} {h}" role="img" aria-label="{_e(v["title"])}: ' +
           _e('; '.join(f'{x[0]} {x[2]}' for x in items)) + '">']
    for i, (lab, val, txt, kind) in enumerate(items):
        y = top + i * row
        bw = max(1.5, span * val / vmax)
        out += [f'<text class="fig-tick fig-bl" x="{lab_w - 6}" y="{y + 14}" text-anchor="end">{_e(lab)}</text>',
                f'<rect class="fig-bar{" fig-" + kind if kind else ""}" x="{lab_w}" y="{y + 3}" width="{bw:.1f}" height="16" rx="2"/>',
                f'<text class="fig-lab" x="{lab_w + bw + 5:.1f}" y="{y + 15}">{_e(txt)}</text>']
    out.append('</svg>')
    return ''.join(out)


def current_yield_svg(v):
    cpn, face = float(v['coupon']), 1000.0
    items = []
    for price in v['prices']:
        cy = face * cpn / 100 / price * 100
        items.append((f'Price {money(price)}', cy, pct(cy), 'nav'))
    facts = [('Annual interest', money(face * cpn / 100)), ('Formula', 'Interest / price')]
    return bars_svg(v, items), f"{pct(cpn)} coupon on a $1,000 bond pays {money(face * cpn / 100)} a year", facts


def coinsurance_svg(v):
    value, req, carried, loss = float(v['value']), float(v['required_pct']), float(v['carried']), float(v['loss'])
    need = value * req / 100
    paid = min(loss, carried / need * loss)
    items = [('Required limit', need, money(need), ''), ('Limit carried', carried, money(carried), 'loss'),
             ('Covered loss', loss, money(loss), ''), ('Insurer pays', paid, money(paid), 'gain'),
             ('Insured bears', loss - paid, money(loss - paid), 'loss')]
    facts = [('Required', f'{pct(req, 0)} x {money(value)} = {money(need)}'),
             ('Payment', f'{money(carried)} / {money(need)} x {money(loss)} = {money(paid)}')]
    return bars_svg(v, items), f"Building worth {money(value)}, {pct(req, 0)} coinsurance, no deductible", facts


def share_of_svg(v):
    """Coverage set as a percent of another, such as Coverage C at 50% of Coverage A."""
    base = float(v['base'])
    items = [(v['base_label'], base, money(base), '')] + \
            [(lab, base * float(p) / 100, f'{money(base * float(p) / 100)} ({pct(float(p), 0)})', 'gain') for lab, p in v['parts']]
    return bars_svg(v, items), v.get('caption', ''), []


# ---------------------------------------------------------------- number lines and timelines
def moneyness_svg(v):
    k = float(v['strike'])
    lo, hi = k - 10, k + 10
    y = 72
    sx = lambda s: PAD_L - 20 + (s - lo) / (hi - lo) * (W - PAD_L - PAD_R + 20)
    out = [f'<svg class="cs-chart" viewBox="0 0 {W} 136" role="img" aria-labelledby="mn-t">',
           f'<title id="mn-t">With a {money(k)} strike: a call is in the money when the stock is above {money(k)} and out of the money below it; '
           f'a put is in the money below {money(k)} and out of the money above it; at {money(k)} both are at the money.</title>',
           f'<rect class="fig-gain" x="{sx(k):.1f}" y="{y - 50}" width="{sx(hi) - sx(k):.1f}" height="18" rx="2"/>',
           f'<text class="fig-lab" x="{(sx(k) + sx(hi)) / 2:.1f}" y="{y - 37}" text-anchor="middle">Call in the money</text>',
           f'<text class="fig-tick" x="{(sx(lo) + sx(k)) / 2:.1f}" y="{y - 37}" text-anchor="middle">Call out of the money</text>',
           f'<rect class="fig-gain" x="{sx(lo):.1f}" y="{y + 22}" width="{sx(k) - sx(lo):.1f}" height="18" rx="2"/>',
           f'<text class="fig-lab" x="{(sx(lo) + sx(k)) / 2:.1f}" y="{y + 35}" text-anchor="middle">Put in the money</text>',
           f'<text class="fig-tick" x="{(sx(k) + sx(hi)) / 2:.1f}" y="{y + 35}" text-anchor="middle">Put out of the money</text>',
           f'<line class="fig-line" x1="{sx(lo):.1f}" y1="{y}" x2="{sx(hi):.1f}" y2="{y}"/>',
           f'<circle class="fig-dot" cx="{sx(k):.1f}" cy="{y}" r="4"/>',
           f'<text class="fig-lab fig-halo" x="{sx(k):.1f}" y="{y - 10}" text-anchor="middle">At the money {money(k)}</text>',
           f'<text class="fig-tick" x="{sx(lo):.1f}" y="{y + 12}">Stock lower</text>',
           f'<text class="fig-tick" x="{sx(hi):.1f}" y="{y + 12}" text-anchor="end">Stock higher</text>',
           f'<text class="fig-tick" x="{sx(k):.1f}" y="{y + 56}" text-anchor="middle">Strike {money(k)}</text>',
           '</svg>']
    return ''.join(out), v.get('caption', ''), []


def steps_svg(v):
    """A left-to-right timeline of labeled points, with one shaded span (such as accrued interest)."""
    pts = v['points']               # [[label, position 0..1], ...]
    a, b = v['shade']               # indexes of the shaded span
    y = 58
    sx = lambda t: 18 + t * (W - 36)
    out = [f'<svg class="cs-chart" viewBox="0 0 {W} 108" role="img" aria-label="{_e(v["title"])}: ' +
           _e(', then '.join(p[0] for p in pts)) + f'. Shaded: {_e(v["shade_label"])}.">',
           f'<rect class="fig-gain" x="{sx(pts[a][1]):.1f}" y="{y - 9}" width="{sx(pts[b][1]) - sx(pts[a][1]):.1f}" height="18" rx="2"/>',
           f'<text class="fig-lab" x="{(sx(pts[a][1]) + sx(pts[b][1])) / 2:.1f}" y="{y - 14}" text-anchor="middle">{_e(v["shade_label"])}</text>',
           f'<line class="fig-line" x1="{sx(0):.1f}" y1="{y}" x2="{sx(1):.1f}" y2="{y}"/>']
    for i, (lab, t) in enumerate(pts):
        anchor = 'start' if t < 0.08 else 'end' if t > 0.92 else 'middle'
        out += [f'<circle class="fig-dot" cx="{sx(t):.1f}" cy="{y}" r="4"/>',
                f'<text class="fig-tick" x="{sx(t):.1f}" y="{y + 24 + (12 if i % 2 else 0)}" text-anchor="{anchor}">{_e(lab)}</text>']
    out.append('</svg>')
    return ''.join(out), v.get('caption', ''), []


def scale_svg(v):
    """A two-band scale split at a threshold, such as investment grade versus high yield."""
    bands = v['bands']              # [[label, sub], [label, sub]]
    out = [f'<svg class="cs-chart" viewBox="0 0 {W} 96" role="img" aria-label="{_e(v["title"])}: ' +
           _e('; '.join(f'{x[0]}: {x[1]}' for x in bands)) + '">']
    half = (W - 20) / 2
    for i, (lab, sub) in enumerate(bands):
        x = 10 + i * half
        out += [f'<rect class="{"fig-gain" if i == 0 else "fig-loss"}" x="{x + (2 if i else 0):.1f}" y="22" width="{half - 2:.1f}" height="44" rx="3"/>',
                f'<text class="fig-lab" x="{x + half / 2:.1f}" y="40" text-anchor="middle">{_e(lab)}</text>',
                f'<text class="fig-tick" x="{x + half / 2:.1f}" y="56" text-anchor="middle">{_e(sub)}</text>']
    out += [f'<text class="fig-tick" x="10" y="14">{_e(v["low_end"])}</text>',
            f'<text class="fig-tick" x="{W - 10}" y="14" text-anchor="end">{_e(v["high_end"])}</text>',
            f'<text class="fig-tick" x="{W / 2}" y="84" text-anchor="middle">{_e(v["split"])}</text>',
            '</svg>']
    return ''.join(out), v.get('caption', ''), []


def boxes_html(v):
    """Grouped labeled boxes, such as homeowners Section I and Section II coverages."""
    groups = ''.join(
        f'<div class="fig-grp"><p class="fig-gh">{_e(g)}</p><ul>' +
        ''.join(f'<li><b>{_e(k)}</b> {_e(t)}</li>' for k, t in items) + '</ul></div>'
        for g, items in v['groups'])
    return f'<div class="fig-boxes">{groups}</div>', v.get('caption', ''), []


def table_html(v):
    head = ''.join(f'<th scope="col">{_e(h)}</th>' for h in v['head'])
    rows = ''.join('<tr>' + ''.join((f'<th scope="row">{_e(c)}</th>' if i == 0 else f'<td>{_e(c)}</td>') for i, c in enumerate(r)) + '</tr>'
                   for r in v['rows'])
    return (f'<div class="fig-tscroll" tabindex="0" role="region" aria-label="{_e(v["title"])}"><table class="fig-table"><thead><tr>{head}</tr></thead>'
            f'<tbody>{rows}</tbody></table></div>', v.get('caption', ''), [])


def card_images_html(v):
    """Pictures from the cards a figure cites, such as hazmat placards (#1376), each labeled with its card's term.
    build.py fills v['items'] ([file, alt, term]) from the cited cards, so nothing here is typed by hand."""
    tiles = ''.join(f'<li><img src="/assets/q-img/{_e(f)}" alt="{_e(a)}" width="64" height="64" loading="lazy">'
                    f'<span>{_e(t)}</span></li>' for f, a, t in v['items'])
    return f'<ul class="fig-imgs">{tiles}</ul>', v.get('caption', ''), []


RENDER = {'payoff': payoff_svg, 'price_yield': price_yield_svg, 'current_yield': current_yield_svg,
          'coinsurance': coinsurance_svg, 'share_of': share_of_svg, 'moneyness': moneyness_svg,
          'steps': steps_svg, 'scale': scale_svg, 'boxes': boxes_html, 'table': table_html, 'card_images': card_images_html}


def split_limits_svg(v):
    """Auto split limits such as 50/100/25, in thousands of dollars: injury per person, injury per accident,
    property damage."""
    a, b, c = (int(x) for x in v['limits'].split('/'))
    items = [('Injury, per person', a * 1000, money(a * 1000), 'nav'), ('Injury, per accident', b * 1000, money(b * 1000), 'nav'),
             ('Property damage', c * 1000, money(c * 1000), 'nav')]
    return bars_svg(v, items), f"Limits shown as {v['limits']}, in thousands of dollars", []


# ---------------------------------------------------------------- typed figures (numbers must appear in their sources)
def bars_typed(v):
    """Bars with values typed in cheat_topics.json: [[label, value, value text, kind], ...]."""
    items = [(x[0], float(x[1]), x[2], x[3] if len(x) > 3 else 'nav') for x in v['items']]
    return bars_svg(v, items), v.get('caption', ''), []


def formula_html(v):
    """Worked example lines: [[label, text], ...], such as a formula then the numbers."""
    rows = ''.join(f'<div><dt>{_e(k)}</dt><dd>{_e(t)}</dd></div>' for k, t in v['rows'])
    return f'<dl class="fig-formula">{rows}</dl>', v.get('caption', ''), []


def trend_svg(v):
    """Shape-only lines with no numeric scale, such as level, decreasing and increasing term death benefits.
    series: [[label, [y from 0 to 1, ...], kind], ...]."""
    h = 128
    top, bot, left, right = 10, h - 22, 16, W - 92
    out = [f'<svg class="cs-chart" viewBox="0 0 {W} {h}" role="img" aria-label="{_e(v["title"])}: ' +
           _e('; '.join(x[0] for x in v['series'])) + '">',
           f'<line class="fig-axis" x1="{left}" y1="{bot}" x2="{right}" y2="{bot}"/>',
           f'<line class="fig-axis" x1="{left}" y1="{top}" x2="{left}" y2="{bot}"/>']
    for lab, ys, *kind in v['series']:
        n = len(ys) - 1
        pts = ' '.join(f'{left + i * (right - left) / n:.1f},{bot - y * (bot - top):.1f}' for i, y in enumerate(ys))
        out.append(f'<polyline class="fig-line{" fig-" + kind[0] if kind else ""}" points="{pts}"/>')
        out.append(f'<text class="fig-lab" x="{right + 5}" y="{bot - ys[-1] * (bot - top) + 3:.1f}">{_e(lab)}</text>')
    out += [f'<text class="fig-tick" x="{left}" y="{h - 8}">{_e(v["x_start"])}</text>',
            f'<text class="fig-tick" x="{right}" y="{h - 8}" text-anchor="end">{_e(v["x_end"])}</text>',
            f'<text class="fig-tick" x="{left + 4}" y="{top + 6}">{_e(v["y_label"])}</text>', '</svg>']
    return ''.join(out), v.get('caption', ''), []


RENDER.update({'split_limits': split_limits_svg, 'bars': bars_typed, 'formula': formula_html, 'trend': trend_svg})
_FIG_N = 0
COMPUTED = {'split_limits', 'payoff', 'price_yield', 'current_yield', 'coinsurance', 'share_of', 'moneyness'}
_NUM = re.compile(r'\d[\d,]*(?:\.\d+)?')


def numbers(text):
    """Number tokens in text, normalized: commas dropped, trailing zero decimals dropped ($1,000.00 -> 1000)."""
    out = set()
    for t in _NUM.findall(text):
        t = t.replace(',', '').rstrip(',')
        if '.' in t: t = t.rstrip('0').rstrip('.')
        out.add(t)
    return out


def unsourced_numbers(v, corpus):
    """Numbers typed into a figure's text that its cited cards and questions never state. Computed figures are
    checked by tests instead; their typed parameters are numbers, not text, so they are not read here."""
    have = numbers(corpus)
    typed = set()
    for k, val in v.items():
        if k in ('cards', 'questions', 'type', 'span', 'label_width'): continue
        for s in _strings(val): typed |= numbers(s)
    return sorted(typed - have, key=lambda x: float(x))


def figure(v, sources):
    """One <figure>: heading, chart or table, caption with computed facts, and (screen only) its card sources.
    sources: [(label, url)] for the cards and questions it illustrates."""
    if not all(isinstance(s, str) and s.isascii() for s in _strings(v)):
        raise ValueError(f'Cheat sheet figure {v.get("title")!r}: text must be plain ASCII')
    body, cap, facts = RENDER[v['type']](v)
    global _FIG_N
    _FIG_N += 1  # element ids must be unique on a page with several figures of one type
    body = re.sub(r'(id="|url\(#|aria-labelledby=")([a-z][\w-]*)', lambda m: f'{m.group(1)}f{_FIG_N}-{m.group(2)}', body)
    cap = v.get('caption') or cap
    fx = ''.join(f'<span><b>{_e(k)}</b> {_e(t)}</span>' for k, t in facts)
    src = ', '.join(f'<a href="{_e(u)}" rel="nofollow">{_e(l)}</a>' if u else _e(l) for l, u in sources)
    span = f' fig-span{int(v["span"])}' if v.get('span') else ''
    return (f'<figure class="cs-fig figt-{v["type"]}{span}"><h3>{_e(v["title"])}</h3>{body}'
            f'<figcaption>{_e(cap)}' + (f'<span class="fig-facts">{fx}</span>' if fx else '') +
            (f'<span class="cs-src fig-src">Based on: {src}</span>' if src else '') + '</figcaption></figure>')


def _strings(o):
    if isinstance(o, str): yield o
    elif isinstance(o, dict):
        for x in o.values(): yield from _strings(x)
    elif isinstance(o, list):
        for x in o: yield from _strings(x)
