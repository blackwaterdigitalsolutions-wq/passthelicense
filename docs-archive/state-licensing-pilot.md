# State licensing facts — pilot spec for Pass the License state pages

Prepared 2026-10-06 as groundwork only. NOT wired into build.py and NOT
published. Trevor's go-ahead is still needed before this feeds the site.

Why: the 2026-10-06 SEO audit found state pages carry roughly 40-50 words
of unique prose each, with 50-75% of static text shared across pages — a
thin/duplicate-content risk while AdSense review is pending. A short,
state-specific licensing block on each state page is the top fix the audit
identified.

## Proposed data file (one row per state, official sources only)

Columns:
state_code, state_name, doi_name, doi_url, exam_provider, exam_provider_url,
life_exam_code, life_questions, life_minutes, health_exam_code,
health_questions, health_minutes, pass_percent, exam_fee_usd,
prelicensing_notes, candidate_handbook_url, last_verified

Rules carried over from the question bank:
- Official sources only (state DOI / regulator, or the provider handbook
  hosted on the regulator's site). No mirror or aggregator citations.
- Plain ASCII in anything that feeds the build.
- Trevor is the subject-matter reviewer before a row goes live.
- last_verified is mandatory — fees and exam specs change.

## Worked example: West Virginia (researched 2026-10-06)

- Regulator: West Virginia Offices of the Insurance Commissioner
  (wvinsurance.gov)
- Exam provider: Pearson VUE
- Life exam: InsWV-Life01 — 90 questions, 120 minutes, 70% to pass
- Accident & Health or Sickness exam: InsWV-AcSi02 — 90 questions,
  120 minutes, 70% to pass
- Exam fee in the June 2024 candidate handbook: $84 per exam
  (re-verify before publishing — handbook edition is dated)
- Source: West Virginia Insurance Licensing Candidate Handbook,
  Pearson VUE, June 2024, hosted at wvinsurance.gov

What one row buys on the page: a 60-90 word block unique to that state
(provider, exam length, pass mark, fee, DOI link) plus matching FAQ
entries — enough to break the shared-text pattern the audit flagged.

## Remaining work if approved
1. Trevor approves the column set above (or trims it).
2. Muse researches the other 32 live states the same way, official
   sources only, and fills last_verified per row. (Updated 2026-10-06
   evening: 33 states are live after Wave 10 — UT, NV, IA — published
   2026-10-06, bringing the site to 540 state-law questions. The pilot
   was drafted when 30 states were live.)
3. Build change (separate step, reviewed before deploy): build.py reads
   the file and renders the block on each state page.
4. Rebuild, spot-check 3-4 state pages against sources, deploy.

No part of steps 2-4 has been started.
