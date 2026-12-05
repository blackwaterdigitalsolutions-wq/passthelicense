# Question images (#1164)

Images shown above a question. A bank row names one in its `Image` column (with `Image Alt`);
the build copies only the files a built question uses to `/assets/q-img/`.

## Rules
- File names: lower-case letters, digits and dashes, ending in .svg (preferred), .png or .webp.
  Example: `stop-sign.svg`. Name signs by what they are, not by question ID.
- At most 100 KB per file. The validator and the build both stop on a missing or oversized file,
  or on a row with an image and no alt text.
- Alt text describes what is shown without giving away the answer
  ("Red eight-sided sign with white border", not "Stop sign" when the question asks what it means).
- Add the image file in the same PR as the rows that use it, and list it below.

## Sources
Road sign artwork comes from the FHWA Standard Highway Signs (SHS) files for the MUTCD 11th edition:
https://mutcd.fhwa.dot.gov/kno-shs_2024-release-status/index.htm
The MUTCD is a U.S. government work in the public domain (17 U.S.C. 105; FHWA MUTCD FAQ:
https://mutcd.fhwa.dot.gov/knowledge/faqs/faq_general.htm). Caveats from research #1162:
- Convert any live text in an SVG to outlines (commercial highway fonts have their own licenses).
- Signs found only in a state's own manual are state works; do not use them unless the state allows it.
- Note the SHS sign code for each file (for example R1-1 for STOP).

| File | Sign code | Source file |
|---|---|---|
