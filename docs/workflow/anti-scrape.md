# Deterring bank scraping (issue #290, option A + E)

Trevor chose "A + E" on 2026-10-21: leave the pages as they are (all question
text stays indexable for SEO) and add cheap deterrents. This is not real
protection. The quiz data files (`assets/q-*.js`) are public by design.

## 1. Terms line (already in place)

`site/content/legal/terms.html` already forbids scraping, copying and bots
(sections on intellectual property and acceptable use). No change needed.

## 2. Cloudflare rules (Muse, dashboard work)

Muse sets these in the Cloudflare dashboard for passthelicense.com, then notes
the rule names and date in `NOTES-FROM-MUSE.md`.

Status (2026-10-21): DONE. Bot Fight Mode is ON (verified bots untouched).
Rate limiting rule "PTL quiz data rate limit" is deployed and active:
expression starts_with(http.request.uri.path, "/assets/q-"), characteristic
IP. The free plan offered no 1-minute period and no Managed Challenge
action, so the closest equivalents were set: more than 10 requests per
10 seconds from one IP -> Block for 10 seconds. The free plan allows
only this one rate limiting rule (1/1 used); more rules need a plan
upgrade. Weekly analytics check on /assets/q-* still applies.

- Rate limiting rule on `/assets/q-*`: more than 60 requests per minute from
  one IP -> managed challenge for 10 minutes. (A normal quiz loads 2 to 4
  files, so this is far above real use.)
- Bot Fight Mode (free) on. Leave verified bots (Googlebot, Bingbot) allowed so
  SEO is not hurt. Do not challenge `/sitemap.xml`, `/robots.txt` or page URLs.
- Check Cloudflare analytics weekly for heavy hits on `/assets/q-*`. If real
  scraping shows up, reopen the decision on option D (serve questions from a
  function).

## 3. Canary phrases (applied 2026-10-21)

Idea: put one distinctive but accurate sentence into the explanation of a
handful of questions, and keep the list here. If a copy of the bank turns up
elsewhere, those sentences prove where it came from. The repo is private, so
this list stays here; if the repo is ever made public, move it out first.

Status: applied 2026-10-21 to both bank copies (commit 1e712b2), verified in the built assets. Candidates
(each is accurate; the sentence is appended to the existing explanation):

| ID | Appended sentence |
|---|---|
| L-010 | Think of premium money as a trust fund, never a loan to yourself. |
| L-050 | An easy tell: the check goes in once and the income starts within the year. |
| H-040 | Eighteen months is the baseline for job loss; disability is what stretches it. |
| P-020 | The insurer's duty to pay depends on the insured doing their part first. |
| C-030 | The livery exclusion keeps a personal policy from covering a commercial passenger business. |
| P-100 | ICC is paid on top of, not out of, the building coverage limit. |

Both copies of each bank (`question-bank/` and `site/data/`) must change
together.
