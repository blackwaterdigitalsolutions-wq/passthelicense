# NMLS SAFE MLO research (#1460)

Master plan #1458. Facts behind `site/content/mlo_exams.json`, checked 2026-12-10.

## The test (federal block)

One national test for every state: the SAFE MLO National Test with Uniform State Content. There is no
state test component; passing once meets every state's test requirement (NMLS Testing FAQ).

| Fact | Value | Source |
|---|---|---|
| Items | 120 (115 scored, 5 unscored) | NMLS content outline |
| Time | 190 minutes | NMLS Testing FAQ |
| Pass | 75 percent, one overall score | SAFE Act; 12 CFR 1008 |
| Retakes | 30 days after a fail; 180 days after three fails in a row | NMLS handbook 10.0 |
| Enrollment window | 180 days | NMLS handbook 2.6 |
| Expiration | Only after 5 years without a valid license or registration | NMLS handbook 11.0 |
| Education | 20 hours PE (3/3/2/12); 8 hours CE a year (3/2/2/1) | NMLS PE FAQ |

Fee: third parties report $110 per enrollment. Not on a page yet; confirm on the NMLS handbook before use.

## State facts

- **Education hours** come from the NMLS State-Specific Education Requirements table (one row per
  agency, with a detail page each). 36 agencies list state hours. Agencies not on the table get the
  20-hour SAFE course and 8 CE hours. Spot-checked against the detail pages: MD (5 MD hours inside the
  20), NJ (4 inside 20; CE 12 with 2 NJ), WV (4 on top, 24 total; CE 9 with 2 WV).
- Where state hours sit inside 20 total, they replace elective hours. Where the total is over 20
  (CT 21, NE 22, WA 22, TX-SML 23, NC 24, OH 24, WV 24, UT-DRE 25, NV 30), they are added on top.
- NMLS flags extra rules for KY, MN, NV, NY, NC, OH and OR ("see agency's section"). The detail
  page link is kept in `education_page` for those.
- **Agencies** come from the CSBS non-depository regulator directory. Its links are old (http, some
  pre-rename names such as CA DBO and AZ DFI), so each `official_page` is the agency's current https
  home page. The weekly link check confirms them; any that fail go to Muse.
- **States with two MLO agencies** (CA DFPI/DRE, IN DFI/SOS, SC BFI/DCA, TX SML/OCCC, UT DRE/DFI): the
  main agency is listed, and `other_agencies` explains the second one.

## Gaps for Muse

- Confirm every `official_page` loads and is the agency's mortgage or MLO page (or home page).
- Confirm the NMLS enrollment fee on the handbook test specifications page.
