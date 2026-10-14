# Pass the License logos

Chosen direction: **Check Seal** (Trevor, 2026-10-14). Pass the License is a
site of Blackwater Digital Solutions, not its own company, so full lockups
carry the line "by Blackwater Digital Solutions".

Colors: navy `#1d2b6b`, yellow `#ffe14d`, ink `#141b3d`, muted `#525b78`
(the site's own palette). Wordmark: Bricolage Grotesque 800; endorsement
line: Lexend 400. Text in the SVGs is converted to outlines, so they render
the same everywhere without the fonts installed.

| File | Use |
|---|---|
| `ptl-logo-horizontal` | Main logo on white or light backgrounds |
| `ptl-logo-horizontal-for-dark-bg` | Main logo on navy or dark backgrounds (transparent) |
| `ptl-logo-stacked` | Square-ish spaces: documents, cover pages |
| `ptl-mark` | The seal alone, where the name appears elsewhere |
| `ptl-app-icon` (512, 1024) | App and home-screen icons |
| `ptl-social-avatar` | Profile pictures (safe for round crops) |

Rules: keep yellow off white backgrounds (too little contrast); use the
dark-bg version on navy; don't recolor or stretch the seal. The site's own
favicon, header mark, app icon and share image already use this design and
live in `site/src/img/` and `site/build.py`.

`og-image.html` is the source for the share image (`site/src/img/og-image.png`, 1200x630):
put the four fonts from `site/src/fonts/` next to it and screenshot it in a headless
browser at 1200x630.
