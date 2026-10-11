# About page draft for issue #28 - prepared 2026-10-08

Status: DRAFT for Trevor's approval. Nothing built, merged, or deployed.
Recommendation baked in: fuller Blackwater block + company level (no personal name).
Plain ASCII only, per site rules.

## Why the page is thin right now (checked 2026-10-08)

- Live about.html ends with "Pass the License is built and operated by" followed by
  bold text "Blackwater Digital Solutions" - no logo, no description, no links.
- site/build.py bw_credit() only renders the logo image if these files exist in site/src/:
    blackwater-logo.png        (light-background version)
    blackwater-logo-dark.png   (dark-background version)
  Neither file is in site/src/ (only favicon/og-image files are there), so every page
  falls back to bold text. That fallback also appears in the footer credit on all 68 pages.
- The logo files already exist in the brand kit, so no design work is needed:
    ~/workspace/goals/digital-income-operation/files/brand/blackwater-logo-kit/PNG/logo-horizontal-for-light-bg.png  (3000x921)
    ~/workspace/goals/digital-income-operation/files/brand/blackwater-logo-kit/PNG/logo-horizontal-for-dark-bg.png   (3000x921)
  Copy/rename those two to site/src/blackwater-logo.png and site/src/blackwater-logo-dark.png.
  build.py already copies BW_LOGO / BW_LOGO_DARK into dist/assets and the img style uses
  height fixed + width auto, so the 3000x921 horizontal lockup will not distort.

## Proposed replacement for the "Who runs the site" section

<h2>Who runs the site</h2>
<p>Pass the License is built and operated by <strong>Blackwater Digital Solutions</strong>, a small digital products company based in West Virginia. Blackwater builds practical study and money tools: free exam prep here, plus planners, trackers, and workbooks published under the same name.</p>
<p>{bw_credit('', big=True)}</p>
<p>More from Blackwater Digital Solutions:</p>
<ul>
  <li><a href="https://blackwaterdigital.gumroad.com/l/freelancer-money-system" rel="noopener">The Freelancer Money System</a> - a $29 bundle of spreadsheets and guides for self-employed income, taxes, and mileage.</li>
  <li>Print workbooks and puzzle books on Amazon under Blackwater Digital Solutions, including the Mileage Log for the Self-Employed and the Blackwater Logic Puzzles series.</li>
</ul>
<p>Questions about the company or this site: <a href="mailto:hello@passthelicense.com">hello@passthelicense.com</a>.</p>

Notes for whoever builds it:
- Keep the existing sections above this one unchanged (free study, built by someone who
  took the exams, how the site stays free, found a mistake).
- Do NOT name Trevor personally - company level only, matching the current page and the
  legal pages (Blackwater Digital Solutions, hello@passthelicense.com).
- Verify the Gumroad link is still live before merging; it was live on 2026-09-30.
  Amazon author/book links: add only if a clean author page URL is confirmed - do not
  guess ASIN links into the About page.
- After adding the two logo files, rebuild and confirm: (1) About shows the logo,
  (2) footer credit on a state page and a topic page shows the logo instead of bold text,
  (3) the five ad slots (home-top, test-below, topic-mid, state-mid, results) are still
  empty, sensible, and display:none-hidden - this is a layout-adjacent change, so run the
  ad-slot placement check before merge.
- Muse-authored PR rule: build on branch muse-28-about-section, open the PR, and leave
  it for Trevor to review and merge. Do not merge it.

## If Trevor prefers the short version instead

<h2>Who runs the site</h2>
<p style="margin-bottom:10px">Pass the License is built and operated by</p>
<p>{bw_credit('', big=True)}</p>

That is the current copy - the only change would be adding the two logo files so the
lockup renders. One-line approval either way is enough; the build is the same except
for the extra paragraphs and links.
