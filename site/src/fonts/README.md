# Fonts

All fonts are self-hosted latin subsets (woff2) and licensed under the SIL Open Font License 1.1.

| File | Family | Used for |
|---|---|---|
| `lexend-400/700.woff2` | Lexend | body text |
| `bricolage-grotesque-700/800.woff2` | Bricolage Grotesque | headings across the site |
| `source-serif-4-latin-600/700-normal.woff2` | Source Serif 4 (Adobe, via the Fontsource npm package) | headlines in the Guides section (issue #487) |

Files are listed in `FONT_FILES` in `site/build.py` and declared in `site/src/site.css`. Source Serif is only
downloaded by pages that use it (the guides index and guide articles), because browsers fetch a font file
only when text on the page needs it.
