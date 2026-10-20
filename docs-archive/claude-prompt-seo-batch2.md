# Prompt for Claude — State-page SEO facts/FAQs, Batch 2 (remaining 26 states)

Copy-paste to Claude:

```
Build Batch 2 of the state-page licensing facts and FAQs for Pass the License, following exactly the pattern of Batch 1 (PR #21, merged 2026-10-08).

Scope — the remaining 26 live states (Batch 1 already covers CA, TX, FL, NY, PA, IL, OH, GA, NC, MI):
AL, AR, AZ, CO, CT, IA, IN, KS, KY, LA, MA, MD, MN, MO, MS, NJ, NV, OK, OR, SC, TN, UT, VA, WA, WI, WV

Requirements:
1. Extend site/data/state_facts.json with one entry per state above, same schema as Batch 1: dept (name + official URL), a 40-60 word plain-ASCII summary unique to that state, facts[] (label, value, source name, official source URL), and faqs[].
2. Official sources only: the state insurance department / regulator site, or the testing vendor's official candidate handbook (PSI, Pearson VUE, Prometric, etc.) hosted or linked from the regulator's site. No aggregators, no mirror sites, no exam-prep blogs.
3. Cover at minimum per state: exam provider, exam length (questions + time) for Life and for Accident & Health (or the combined exam if that is how the state tests), passing score, exam fee, and any notable prelicensing / fingerprinting / CE requirement that is state-specific. Verify each against the source; set status to Secondary with a reason for anything you cannot confirm from an official source (those items stay hidden in the build).
4. Plain ASCII only in all strings. Set "verified" to the date you checked each state.
5. Do NOT touch any question-bank CSV rows, answers, or explanations. Do NOT touch ads.txt or the AdSense loader script anywhere in the repo — the site is mid AdSense review and any change to either file is an automatic hold.
6. Open a PR titled "State pages: licensing facts and FAQs, batch 2 (26 states)" against main. Do NOT merge it yourself. Muse reviews content against sources and merges via the wave-watch pipeline.

Note: WV was the pilot state in state-licensing-pilot.md (Pearson VUE, InsWV-Life01 90q/120min/70%, fee was $84 in the June 2024 handbook) — re-verify the fee against the current handbook before publishing it.
```

## Why now
Batch 1 shipped tonight (PR #21 merged, 10 states live, AdSense undisturbed — ads.txt + loader verified intact). The remaining 26 state pages still carry the thin/templated content the 2026-10-06 SEO audit flagged (50-75% shared text, under 50 words unique prose each), which is the classic AdSense thin-content rejection risk while review is pending. Batch 2 closes that gap for the whole site.

States verified from the live question bank (LH_State_Questions.csv, 36 states / 599 rows checked 2026-10-08): remaining = AL AR AZ CO CT IA IN KS KY LA MA MD MN MO MS NJ NV OK OR SC TN UT VA WA WI WV.
