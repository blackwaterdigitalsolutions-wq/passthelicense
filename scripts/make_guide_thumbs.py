"""Draw the guide card thumbnails in site/src/img/guides/ (issue #477).

One 640x360 SVG per guide slug plus default.svg for a guide with no drawing yet. Brand
navy and highlight yellow, no text (titles sit on the card in HTML). A photo or a custom
drawing can replace any of them: build.py picks img/guides/<slug>.(svg|webp|png|jpg).

    python3 scripts/make_guide_thumbs.py
"""
import os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site', 'src', 'img', 'guides')
NAVY, NAVY2, NAVY3, Y, INK, W = '#1d2b6b', '#2a3c8f', '#3a4fae', '#ffe14d', '#141b3d', '#ffffff'

def bg(inner):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 360" width="640" height="360">
<defs>
<pattern id="d" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="11" cy="11" r="6" fill="none" stroke="#fff" stroke-opacity=".13" stroke-width="1.2"/></pattern>
<linearGradient id="f" x1="1" y1="0" x2="0" y2="1"><stop offset=".3" stop-color="#fff"/><stop offset=".85" stop-color="#fff" stop-opacity="0"/></linearGradient>
<mask id="m"><rect width="640" height="360" fill="url(#f)"/></mask>
</defs>
<rect width="640" height="360" fill="{NAVY}"/>
<circle cx="520" cy="300" r="190" fill="{NAVY2}"/>
<circle cx="90" cy="40" r="120" fill="{NAVY2}" opacity=".55"/>
<rect x="360" y="0" width="280" height="170" fill="url(#d)" mask="url(#m)"/>
<path d="M0 330 Q160 300 320 330 T640 330 V360 H0Z" fill="{Y}" opacity=".95"/>
{inner}
</svg>
'''

def check(x, y, s=1, col=NAVY, w=6):
    return f'<path d="M{x-10*s} {y} l{7*s} {7*s} l{14*s} -{15*s}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'

# 1. Week before: a calendar week with days checked off and exam day circled
cells = ''
for i in range(7):
    x, y = 196 + i * 38, 168
    cells += f'<rect x="{x}" y="{y}" width="30" height="30" rx="6" fill="#eef1f8"/>'
    if i < 5: cells += check(x + 15, y + 15, .7, NAVY3, 4)
for i in range(7):
    x, y = 196 + i * 38, 210
    cells += f'<rect x="{x}" y="{y}" width="30" height="30" rx="6" fill="#eef1f8"/>'
week = f'''<g transform="translate(-3 6) rotate(-4 320 180)">
<rect x="178" y="92" width="290" height="180" rx="16" fill="{INK}" opacity=".35" transform="translate(8 10)"/>
<rect x="178" y="92" width="290" height="180" rx="16" fill="{W}"/>
<path d="M178 108 a16 16 0 0 1 16 -16 h258 a16 16 0 0 1 16 16 v44 h-290z" fill="{Y}"/>
<rect x="222" y="74" width="12" height="36" rx="6" fill="{INK}"/><rect x="412" y="74" width="12" height="36" rx="6" fill="{INK}"/>
<rect x="250" y="116" width="146" height="12" rx="6" fill="{INK}" opacity=".85"/>
{cells}
<circle cx="440" cy="183" r="24" fill="none" stroke="#c42d24" stroke-width="5"/>
<circle cx="440" cy="183" r="7" fill="{Y}"/>
</g>'''

# 2. Exam day: ID card and a clock
exam = f'''<g transform="translate(-30 0)"><g transform="rotate(-6 280 200)">
<rect x="150" y="118" width="250" height="160" rx="16" fill="{INK}" opacity=".35" transform="translate(8 10)"/>
<rect x="150" y="118" width="250" height="160" rx="16" fill="{W}"/>
<rect x="150" y="118" width="250" height="38" rx="16" fill="{Y}"/><rect x="150" y="140" width="250" height="16" fill="{Y}"/>
<rect x="172" y="131" width="90" height="12" rx="6" fill="{INK}"/>
<rect x="172" y="174" width="70" height="84" rx="10" fill="#eef1f8"/>
<circle cx="207" cy="203" r="15" fill="{NAVY3}"/><path d="M182 258 q25 -38 50 0z" fill="{NAVY3}"/>
<rect x="258" y="182" width="118" height="11" rx="5.5" fill="{NAVY}"/>
<rect x="258" y="204" width="90" height="11" rx="5.5" fill="#c4ccec"/>
<rect x="258" y="226" width="104" height="11" rx="5.5" fill="#c4ccec"/>
</g>
<circle cx="452" cy="148" r="70" fill="{INK}" opacity=".35" transform="translate(6 8)"/>
<circle cx="452" cy="148" r="70" fill="{Y}"/>
<circle cx="452" cy="148" r="56" fill="{W}"/>
{''.join(f'<rect x="449" y="96" width="6" height="12" rx="3" fill="{INK}" transform="rotate({a} 452 148)"/>' for a in range(0, 360, 30))}
<path d="M452 148 V112 M452 148 L478 160" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>
<circle cx="452" cy="148" r="7" fill="#c42d24"/>
<rect x="436" y="64" width="32" height="16" rx="5" fill="{Y}"/></g>'''

# 3. Score report: sheet with topic bars and a magnifier on the weakest one
bars = [(150, NAVY3), (118, NAVY3), (52, '#c42d24'), (136, NAVY3), (96, NAVY3)]
rows = ''.join(f'<rect x="250" y="{150 + i*24}" width="54" height="9" rx="4.5" fill="#c4ccec"/><rect x="314" y="{147 + i*24}" width="{w}" height="15" rx="7.5" fill="{c}"/>' for i, (w, c) in enumerate(bars))
report = f'''<g transform="rotate(3 320 190)">
<rect x="226" y="62" width="260" height="250" rx="14" fill="{INK}" opacity=".35" transform="translate(8 10)"/>
<rect x="226" y="62" width="260" height="250" rx="14" fill="{W}"/>
<rect x="250" y="86" width="130" height="14" rx="7" fill="{INK}"/>
<rect x="250" y="110" width="90" height="10" rx="5" fill="#c4ccec"/>
<rect x="410" y="84" width="54" height="36" rx="8" fill="{Y}"/>
<rect x="420" y="96" width="34" height="12" rx="6" fill="{INK}"/>
{rows}
</g>
<circle cx="350" cy="208" r="48" fill="{W}" fill-opacity=".25" stroke="{Y}" stroke-width="13"/>
<path d="M384 242 L428 286" stroke="{Y}" stroke-width="20" stroke-linecap="round"/>
<path d="M384 242 L428 286" stroke="{INK}" stroke-width="6" stroke-linecap="round" stroke-opacity=".25"/>'''

# 4. Second try: a retry arrow circling a check badge
second = f'''<circle cx="320" cy="178" r="104" fill="none" stroke="{INK}" stroke-opacity=".35" stroke-width="26" transform="translate(6 8)" stroke-dasharray="560 140" stroke-dashoffset="-40"/>
<circle cx="320" cy="178" r="104" fill="none" stroke="{Y}" stroke-width="26" stroke-dasharray="560 140" stroke-dashoffset="-40" stroke-linecap="round"/>
<path d="M384 58 L446 92 L382 124 Z" fill="{Y}" transform="rotate(14 410 92)"/>
<circle cx="320" cy="178" r="66" fill="{INK}" opacity=".35" transform="translate(6 8)"/>
<circle cx="320" cy="178" r="66" fill="{W}"/>
{check(322, 178, 2.4, NAVY, 14)}
'''

# Fallback: an open book
book = f'''<path d="M180 110 Q250 92 320 120 Q390 92 460 110 V280 Q390 262 320 290 Q250 262 180 280Z" fill="{INK}" opacity=".35" transform="translate(8 10)"/>
<path d="M180 110 Q250 92 320 120 V290 Q250 262 180 280Z" fill="{W}"/>
<path d="M460 110 Q390 92 320 120 V290 Q390 262 460 280Z" fill="#eef1f8"/>
{''.join(f'<path d="M204 {150+i*26} Q250 {140+i*26} 300 {154+i*26}" stroke="#c4ccec" stroke-width="8" fill="none" stroke-linecap="round"/>' for i in range(5))}
{''.join(f'<path d="M340 {154+i*26} Q390 {140+i*26} 436 {150+i*26}" stroke="#c4ccec" stroke-width="8" fill="none" stroke-linecap="round"/>' for i in range(5))}
<path d="M404 96 v70 l16 -12 l16 12 v-74" fill="{Y}"/>'''

for name, art in [('insurance-exam-week-before', week), ('insurance-exam-day-what-to-expect', exam),
                  ('failed-insurance-exam-score-report', report), ('pass-insurance-exam-second-try', second), ('default', book)]:
    open(os.path.join(OUT, name + '.svg'), 'w', encoding='ascii').write(bg(art))
