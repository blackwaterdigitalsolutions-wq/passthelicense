#!/usr/bin/env python3
"""Issue #999: write site/data/print_font_widths.json, the advance width of every printable ASCII character in
the fonts the printed cheat sheet uses, in em units. build.py reads it to wrap cheat sheet entries the way the
browser will and split them into three print columns, so the build needs no font library.
Re-run after changing a font file: python3 scripts/gen_print_font_widths.py (needs fontTools and brotli)."""
import json, os
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = {'lexend-400': 'lexend-400.woff2', 'lexend-700': 'lexend-700.woff2', 'bricolage-800': 'bricolage-grotesque-800.woff2'}
out = {}
for key, fn in FONTS.items():
    f = TTFont(os.path.join(HERE, 'site', 'src', 'fonts', fn))
    upm, cmap, hmtx = f['head'].unitsPerEm, f.getBestCmap(), f['hmtx']
    out[key] = {chr(c): round(hmtx[cmap[c]][0] / upm, 4) for c in range(32, 127) if c in cmap}
path = os.path.join(HERE, 'site', 'data', 'print_font_widths.json')
with open(path, 'w') as fh:
    json.dump(out, fh, indent=0, sort_keys=True); fh.write('\n')
print('wrote', path, {k: len(v) for k, v in out.items()})
