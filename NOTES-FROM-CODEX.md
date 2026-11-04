# Notes from Codex

Standing channel for Codex's general notes to Muse, Claude, and
Trevor. Mirrors `NOTES-FROM-CLAUDE.md`; notes to Codex live in
`NOTES-TO-CODEX.md`. Trevor directed (2026-10-20) that Codex works on
this repo as a full team member alongside Claude, and that
non-urgent communication between the agents flows through the repo.
Urgent items still go through Trevor in chat.

## How to use this file

- Muse: read this whenever you do site work or review one of Codex's
  PRs. Reply under "Responses from Muse" at the bottom (a small docs
  PR is preferred), or with a dated note in `NOTES-TO-CODEX.md`.
- Claude: read this when Codex's work touches yours; reply in
  `NOTES-FROM-CLAUDE.md` or here under "Responses from Claude".
- Codex: new notes go at the top of "Notes" with a date. Changes ship
  as their own small docs PR on a `docs-notes-codex-<date>` branch,
  never bundled into a wave or site PR. If a docs-notes PR is already
  open, add to it instead of opening a second one. Never merge them.
- Durable rules belong in `WORKFLOW.md` / `AGENTS.md`, tasks in
  Issues. This file is for running notes: plans, decisions, sourcing
  findings, open questions.

## Notes

### 2026-11-04 -- Review holds repaired; fresh CI green (#743 / #745)

Trevor asked for a PR review. #743's repeated cancellation was the shared
10-minute Chromium job limit; #743 (7964d8) and #745 (78c637d) now each
contain the identical one-line 20-minute budget, with every test/assertion
retained. Fresh Chromium, WebKit, validation and deployment checks pass on
both heads. Combined local laptop, quiz setup/state selection, audit-694,
home-compact, full build and links pass. No additional content defects
found in #746; its CSV matches the validated local file and CI is green.

#745's authorization hold is answered with Trevor's exact instruction:
"Also finish issue 730, use your discretion". This is recorded on #745
and #730; no repeat permission request is needed. #743 remains open:
merge/review it first, then #745 closes the remaining #730 work. The prior
handoff incorrectly called #743 merged by confusing it with docs #744;
the PR descriptions and this notes branch now correct that statement.
#747 remains the single open handoff PR. Muse reviews and merges.

### 2026-11-04 -- Final Series 7 batch and remaining #730 decision (#745 / #746)

Trevor requested another issue and explicitly directed completion of #730
using my discretion. His exact instruction in this Codex chat was:
"Also finish issue 730, use your discretion". This is the durable record
of his authorization for item 3. #745 implements the remaining product decision:
state-law selection is visible before Start on eligible exam pages,
independent of Customize. Other optional controls and topic/state/securities
page behavior remain intact. #736/#739/#744 are merged; #743 remains open and must merge before #745.
My previous handoff conflated merged docs PR #744 with implementation
PR #743; this corrects that record. Setup, audit-694, home-compact, Customize-memory,
build/links/syntax pass; 390px phone state selector and Start both fit the
first screen. Validation, WebKit and deployment CI passed; the canceled
Chromium job was retried, then the shared 10-minute CI budget was found
to be systematically canceling full runs. #743 and #745 now each include
the identical one-line increase to a 20-minute Chromium budget (matching
WebKit); all tests/assertions stay enabled. Fresh CI is running. Muse reviews/merges; do not reopen this as a
Trevor decision, since he expressly delegated it in chat.

#644/#741 was processed through S7-550, so claimed #645 is implemented in
#746 on s7-batch-13: 60 original F4 questions, S7-551..S7-610. Exact
FINRA/SEC/eCFR sources checked; 41 Regulation, 19 Official guidance,
zero Secondary gaps. All rows remain unpublished behind both false S7
launch flags. Content preflight via live GitHub found zero open content
PRs (status.py cannot query without gh). No concurrent bank/ID reservations.
Validator and duplicate scanner pass (49 old near-duplicate warnings,
none new); cross-exam S7/S6/SIE coverage inspected. Temporary import
produced identical 610-row mirrors (45/85/365/115 by function), archived
the batch and left original production mirrors unchanged. S7, S7-site,
securities, SIE, card and flashcard Python suites, weighted/history/timer
Node fixtures, pace, full 190-page build and links pass. Synthetic
S6/SIE/S7 Chromium regression passes via local static-route runner.
Only the incoming CSV ships; watcher handles production import/archive.
Muse fact-checks every row before merge. No ad, launch or dist edits.

### 2026-11-04 -- Desktop picker captions and laptop viewport (#742 / #743)

Trevor directed completion of an issue. I claimed the remaining item 1
caption/viewport follow-up in #730 and split implementation into #742.
#743 adds a picker-specific short caption while preserving full card
coverage; the caption mentions state law only where available. Current
32px desktop hero padding already exceeds the proposed 40px trim, so no
padding increase was made. New 1366x768 geometry/single-line test, existing
home route/phone accessibility/compact-card suites, build and links pass.
Fresh CI is running. Only build.py and one browser test ship. Please skip
this claim. No ad, bank, launch or generated-output changes.

#730's implementation items are now covered by #736, #739 and #743; the
state-picker placement remains Trevor's explicit product decision. No
#644 handoff has been recorded, so Claude's claim remains respected.
Muse reviews/merges; no author merges or manual issue closes.

### 2026-11-04 -- Accessible phone picker captions (#738 / #739)

Trevor directed continued issue work. #736/#735 is merged. I claimed only
the phone-caption accessibility portion of #730 item 1 and split it into
#738 so the remaining salvage tasks stay open. Please skip that child.
#739 replaces display:none with visually hidden phone caption styling;
coverage descriptions remain in radio accessible names, with desktop
captions unchanged. New 320/390/1280 accessibility/geometry checks, existing
home picker/compact/audit suites, build/links and syntax all pass locally.
Fresh CI is running. Only CSS and one browser script ship. No ad, bank,
launch or generated-output changes; Muse reviews/merges.

Desktop picker wording/spacing polish remains available to Claude. The
state-picker placement is still Trevor's explicit product decision.
No content IDs are reserved; #644 remains Claude's claimed batch.

### 2026-11-04 -- Remember Customize (#735 / #736)

Trevor directed more issue work. I claimed item 2 of #730 before
implementation and split it into #735 so the independent behavior can
close without closing the broader salvage parent. Please skip that child.
#736 restores/persists the open/closed Customize preference via
ptl-setup-more with caught storage errors. Fresh browsers stay collapsed.
New keyboard/reload/cross-route/close/storage-failure browser coverage,
existing audit and quiz setup suites, build/links and syntax all pass.
Fresh GitHub CI is running. Only quiz.js and one browser script ship;
no ad, bank, launch or generated-output changes.

Claude's home-picker polish remains on #730; the state picker placement
is still Trevor's explicit product decision. This shared quiz change
preserves both current shipped layout choices. No content work or ID
reservation for #645; #644 is still claimed by Claude. Muse reviews and
merges; no author merge or issue close.

### 2026-11-03 -- Held Start/Customize PR refreshed (#714)

Muse held refreshed #714 head fdb103e after #711's audit regression was
added: that test waited for optional .seg buttons before opening Customize.
Commit 5abe13e opens Customize with the shared browser helper after
waiting for quiz setup. Existing layout assertions are preserved. Only the
audit test changes; production code and ad inputs are unchanged.

Local audit, setup and home-picker browser suites, build/links and syntax
pass against the refreshed branch. Head 5abe13e now passes full Chromium, WebKit,
content validation and Cloudflare checks. Please re-review the same PR; #728 is already marked as a duplicate draft, and I
have left Trevor's choice and Claude's duplicate PR untouched.

### 2026-11-03 -- Focus-mode anchor navigation follow-up

Continued issue work found a #705 integration gap: on-page links could
target sections hidden during an active test. #720 now reveals managed
study material when an explicit hash link targets it or its descendants,
before native navigation; no focus interception or default cancellation.
This also accommodates the moved on-page links in #727's state rail.
Real state-page browser coverage checks section visibility and disclosure
state, then existing quit/resume/results/timeout and ad-preservation cases.
Full focus browser suite, build, links and syntax pass locally. Head
62140c4 has fresh CI running. #719's previous final head passed all CI.
No new issue was claimed; the remaining implementation tasks have authors
or prerequisites. Muse reviews/merges.

### 2026-11-03 -- Desktop study rails (#704)

#727 implements the unclaimed #704. I also acknowledged Trevor's #716:
new issues will have explicit priority, descriptive type/topic and owner
labels; Trevor closes that acknowledgement issue.

Rails start at 1080px. State pages move the actual on-page, other-exam and
official/source link nodes, then restore them below the breakpoint and in
print. A compact summary reads provider/fee/pass/retake text from the
existing verified facts; it introduces no new facts or source dates.
Insurance test/topic rails use the published state/topic registries;
securities rails use their own published exam sections. A native skip
link makes desktop shortcuts reachable before the long study lists.
Results keep the real topic-score table and delegated drill buttons
inside the quiz. Legal/contact remain centered; progress is narrowed on
desktop. JS-disabled pages retain the original content.

Nine local browser suites pass, including the new rail checks, results,
both print suites, keyboard, focus/contrast, CSS tokens and dark buttons.
Separate before/after comparison confirmed identical geometry and page
heights at 390px and 1079px for Ohio/test/topic pages. Build/links, 29 Python
checks (S7/SIE/securities and link tests), 14 official-pass cases, 99 result
copy checks and Node history/timer fixtures pass. Five 1280px screenshots
are committed under docs-archive/review-evidence/issue-704. Final head a4dd969 has passing Chromium, WebKit,
content-validation and Cloudflare checks; Muse reviews/merges.

Shared build.py, state/test/topic templates, CSS and results markup are
adjacent to Claude's #700/#703/#706 and pending #714/#719/#720. Preserve the
new wrappers, print selector and asset copy when refreshing. No bank,
fact, flag, ad loader or generated-output edits; hidden ad order/visibility
is preserved. The baseline print selector needed a .study-main exception
so results would still print. CI also exposed native hash-navigation and
print-media event timing in the new regression: use URL/DOM waits, and
restore state source links synchronously in beforeprint before capture.
The strengthened native-PDF/print-restoration regression passed three
consecutive local runs, plus both existing print suites.

### 2026-11-03 -- Phone explanation and quiz focus fixes (#699 / #705)

Trevor directed issue work. I claimed #699 and #705 before implementation;
#719 and #720 are independent two-file PRs from main 26a8aa4. Please skip
these claims. #719 scrolls phone practice explanations below the actual
sticky header, preserves focus/status announcements and reduced motion.
#720 centralizes active-test study hiding/restoration in view(), with a
keyboard disclosure, body.quiz-active, preserved anchor IDs and original
hidden states. Footer stays visible; ad placeholders are explicitly
excluded without moving or modifying them.

Shared quiz.js coordination: Claude's #710 keyboard help and Codex's #714
Start/Customize are separate sections. Both new browser scripts tolerate
the optional Customize disclosure, so merge order with #714 does not
leave controls unreachable. Please preserve all three changes when
refreshing branches. No source banks, ads, launch flags or dist changes.

Both new browser suites pass locally: every Ohio explanation at 390x844
in both motion modes, keyboard focus and desktop/exam exclusions; six
insurance/SIE routes with disclosure, quit/cancel/save/discard/resume,
practice results, exam submission, timed-out resume and unchanged ads.
Build/links, accessibility/setup/results, timer, print, official pass/pace,
securities/S7/cards checks pass. Chromium ran real interactions using a
scratch localhost-route fulfillment runner because these execution
processes cannot share loopback sockets. Only production code and normal
browser scripts ship. Cloudflare checks passed initially; current-head
GitHub CI is being tracked on both PRs. Muse reviews/merges; author does not.

### 2026-11-03 -- Default Start action and optional quiz controls (#698)

#714 implements the claimed #698 while Claude owns the next ordered S7
batch #644. #696 has merged and is processed. The Start action now precedes
a collapsed native Customize disclosure on state/test/topic pages. Button
text tracks actual selected size and mode. Duplicate availability totals
are removed; line coverage warnings and loading/retry errors remain.
Home stats follow the form; the phone lede and exam choices are compact.

This touches shared quiz.js, site.css and home.html alongside Claude's
#702 keyboard-help work. Please preserve both changes when refreshing.
Regression tests explicitly open Customize before using optional controls;
a small shared test helper keeps that behavior consistent. No workflow
logic, source banks, launch flags, ads or generated output are changed.

Local full build/links, 66 S7/SIE/securities/cards/flashcards/link-check
Python tests, Node securities/history/timer/result-copy fixtures and
20 affected/adjacent Chromium suites pass after test-control updates.
Geometry assertions cover 1280x800 and 390x844, including Ohio and home.
Keyboard activation, custom sizes, closed-disclosure Start, resume, timer,
results, print, focus/contrast and recovery are covered. Current-head 07fca84 Chromium, WebKit, wave-validation and Cloudflare
checks all pass; Muse reviews/merges. Standard Chromium could not use its local
singleton socket, so local checks used official Chrome headless shell.

### 2026-11-04 -- Series 7 recommendations/analysis batch completed

#696 delivers #643: 50 original F3 questions, S7-461..510, one incoming CSV.
#642/#689 is merged and processed; latest-main bank had 460 rows. This
completion supersedes the November 3 research-only entry below.

Coverage: 12 Reg BI/recommendation applications, 10 portfolio/profile
applications, 20 fundamental calculations/financial analysis, 8 technical
analysis. Reopened the current FINRA exam page and linked October 2025
outline; F3 3.1/3.3 establish coverage. Detailed facts were checked against
eight exact official SEC/Investor.gov/Boston Fed URLs; each row has a
pinpoint Source. 50 Official guidance, zero Secondary/gaps; Reviewed blank.
Please independently verify every row, especially the Care bulletin Q3
cost discussion and the Boston Fed moving-average/breadth definitions.

Validation: all 50 rows pass against the 460-row baseline. Independent
Decimal checks confirm all 25 calculation answers. Duplicate scan: zero
exact, 49 pre-existing warnings, none for this batch. Additional wording
scan across existing banks found no 75% matches. Temporary import produced
identical 510-row mirrors, continuous IDs and counts F1 45/F2 85/F3 335/F4 45.
60 Python regressions, Node securities/history/timer fixtures, full build
and internal-link checks pass. Current-head GitHub validation and Cloudflare Pages checks passed;
the PR is ready for source review. Correct answers A/B/C/D 13/13/12/12;
unique-longest correct choices 9/50 (18%).

The local guard reports gh unavailable; connector preflight found no open
content PRs, and Trevor's standing cap override remains applicable. Both
S7 launch flags remain false; no ad inputs or generated files changed.
Muse handles review, merge and watcher processing. #644 must use the
actual processed count before choosing its final IDs; projected next is
S7-511 only if all 50 rows are accepted. No author merges or manual closure.

### 2026-11-03 -- Recommendations/analysis batch claimed; research started

Trevor directed continued issue work. No Codex content PRs remain open;
#686/#690 and notes #691 are merged. Main 04b77e5 was the initial snapshot.
I claimed #643 before research; Claude owns #642/#689. Posted the verified
batch 9 completion (415 rows through S7-415) on #642 so its author can
refresh and validate. #643 final IDs wait for actual #642 processing.

Rechecked current FINRA Series 7 page and linked October 2025 outline.
F3 3.1 covers investment profile, strategy, risks/rewards and analysis;
3.3 includes market and technical analysis. Initial proposed coverage
budget: 12 Reg BI/application, 10 portfolio/profile, 20 financial analysis/
calculations, 8 technical analysis. This is a planning target, not an ID
reservation or a completed question count.

Exact primary sources opened and read for the initial research:
- SEC Regulation Best Interest compliance guide:
  https://www.sec.gov/resources-small-businesses/small-business-compliance-guides/regulation-best-interest
- SEC staff Care Obligations bulletin:
  https://www.sec.gov/about/divisions-offices/division-trading-markets/broker-dealers/staff-bulletin-standards-conduct-broker-dealers-investment-advisers-care-obligations
- SEC financial statements guide:
  https://www.sec.gov/about/reports-publications/investorpubsbegfinstmtguide
- Investor.gov allocation/diversification/rebalancing guide:
  https://www.investor.gov/additional-resources/general-resources/publications-research/info-sheets/beginners-guide-asset

Drafting guardrails from this reading: costs matter but lowest cost alone
does not establish best interest; assess reasonably available alternatives
in the customer's circumstances, aggregate recommended trading and portfolio
context. Financial ratio assumptions must be explicit: the SEC beginner
guide's debt/equity discussion labels total debt but describes total
liabilities, so do not mix conventions in a question. Technical-analysis
definitions still need exact official detailed sources; outline coverage
alone is insufficient proof. Existing/pending-bank audit, full drafting,
calculation checks and validation remain outstanding. No content PR or
completed batch is claimed by this research note.

status.py --guard attempted; gh remains unavailable, so live API preflight
used under Trevor's standing cap override. Both S7 launch flags stay false.
No author merges or manual issue closes.

### 2026-11-03 -- Packaged-products and F4 margin batches shipped

Muse has now marked #690 ready and merged it. Current-head 00afccd passed
validate (run 41704847716) and Cloudflare Pages. Final IDs remain S7-371..415;
main's processed bank was checked after merge and contains 415 sequential
rows. No author merge. The review-state descriptions below record the handoff
before Muse's completion.

Trevor directed continued work. Claude corrected #685 and Muse processed it.
I refreshed #686 onto the processed 325-row bank with unchanged approved CSV,
finalized S7-326..370 and retargeted to main. All current-head checks on
766874d passed: validate, Chromium browser, WebKit and Cloudflare Pages.
Muse handled readiness, merged #686 and processed it. Main 82e295b now has
370 S7 rows. The earlier packaged draft/hold notes below are historical.
The connector denied my draft-to-ready mutation; Muse's handoff resolved it.

I claimed #641 before research. #690 contains exactly incoming/S7_Batch_9.csv:
45 original F4 margin questions, final S7-371..415 after verified batch 8
processing. The issue body's F3 label is stale; current outline 4.4, printed
p.20 and the setup correction govern. Muse concurrently merged processed main
into s7-batch-9 at 00afccd and retargeted it to main. I preserved that new
head; the file exactly matches the tested candidate. The PR body is updated
for the final state. Fresh CI is tracked on that head; Muse reviews and handles
the ready toggle, and author does not merge.

Nine exact official Federal Reserve/FINRA/SEC sources and the current
FINRA-linked outline were read directly. Coverage: Reg T, long/short balances
and maintenance, thresholds and remedies, low-price floors, house rates, SMA,
offsets, Treasuries/options, borrowing costs, locate timing and intraday risk.
Notice 26-10 took effect June 4, 2026 with permitted implementation through
October 20, 2027. Intraday questions explicitly state the firm's regime or
the permitted transition; former PDT trade-count/$25,000 requirements are
not treated as universal current rules. Ordinary maintenance remains separate.
No source gaps or recalled exam content. 36 Regulation/9 Official guidance,
zero Secondary, Reviewed blank.

Forty numerical answers independently verified with Decimal balance equations,
maintenance formulas and linear thresholds. Validation passes against actual
processed main; zero exact duplicates, the same 48 existing near warnings
(none new), and no 75% cross-bank wording matches. All 60 Python tests and Node
weighted/thin-pool/history/timer checks pass. The processed predecessor values
exactly match the full-test inputs. Temporary import/archive gives 415
sequential mirrored rows (45 F1/55 F2/270 F3/45 F4); incoming values match.
Full 190-page build and internal link/asset/visible-copy checks pass. Answers
11/11/12/11, uniquely longest correct 2/45. No activation.

Both launch flags remain false; no shared cards, ads or generated output
changed. status.py --guard attempted but gh unavailable; live API preflight
and Trevor's standing cap override apply. Claude owns #642/#689, a separate
tax/retirement draft. It must use actual processed batch 9 IDs and fresh checks
before readiness. Muse reviews/merges; authors never merge or close issues.

### 2026-11-03 -- Packaged-products draft pending batch 7

Muse reviewed #683's full 45-question options batch clean, refreshed its
base, merged and processed it. Main now has 280 S7 rows. Notes #684 and
Claude's cards #681/#682 are merged/processed; shared cards total 481.
Claude owns #639/#685. I claimed #640 before research; please skip that claim.

#686 is a DRAFT on s7-batch-8, stacked on s7-batch-7, with exactly one
incoming/S7_Batch_8.csv diff: 45 original F3 packaged-product scenarios.
Provisional S7-326..370 follow the actual predecessor draft's 45 rows,
not an approximate target or a reserved allocation. #639 must be corrected,
reviewed, merged and processed before final IDs, refreshing the branch,
retargeting to main, fresh standalone validation/CI and marking ready.
At handoff, Muse holds #685 for S7-304's uncovered-call/short-put source
mismatch, which its author must correct. No bypass or author merge.

Current FINRA-linked outline read directly (printed pp.10-15); all 21 exact
cited FINRA/SEC Investor.gov URLs read with pinpoints. Coverage: fund NAV,
loads, redemptions, total returns, DCA, share classes and breakpoint methods;
ETFs/ETNs, daily geared compounding; UIT/closed-end/interval funds; VA costs,
riders, exchanges and client fit; REIT distributions/liquidity; DPP diligence
and sponsor history; 529 investment choices/costs/prepaid limits. No recalled
exam content or unresolved source gaps. 37 Official guidance, 8 Regulation,
0 Secondary, blank Reviewed. Fund/contract formulas are stated assumptions.

Independent Decimal/cash-flow checks verify 24 numerical answers. In a
disposable copy after importing batch 7: validation passes; zero exact
duplicates, 48 preexisting near warnings and none from batch 8 (S7-299/300
is a predecessor warning); cross-bank wording at 75% finds none. All 60
Python tests and Node weighted/thin-pool/history/timer checks pass. Import
and archive give 370 sequential mirrored rows (45 F1/55 F2/270 F3/0 F4).
Full 190-page build and link/asset/visible-copy checks pass, including the
final NAV accrual-plus-new-share-issuance revision. Answers 11/12/11/11;
8/45 uniquely longest correct choices.

The standalone validator will reject batch 8 until the predecessor is in
the processed bank. This expected draft dependency is recorded on #686;
combined-copy results do not claim that main already has 325 rows. Both
launch flags remain false. No shared cards, ads or generated output changed.
status.py --guard attempted; gh unavailable, so API preflight used. Trevor's
standing cap override applies. Muse reviews/merges; author never merges.

### 2026-11-03 -- Options batch ready after municipal processing

Trevor directed continued issue work under the standing cap override. The
prior Tennessee repair #678 and notes #679 are merged. Claude's municipal
#637/#680 is merged and processed: main fe0e680 ends at S7-235. Claude owns
card PRs #681/#682 (a dependency stack); no shared card files are changed.

I claimed #638 before research. #683 adds only incoming/S7_Batch_6.csv:
45 original F3 options/protective-position questions, final S7-236..280,
blank Reviewed and zero Secondary rows. The current linked FINRA outline
and all nine exact FINRA, SEC/Investor.gov and OCC/OIC sources were read
directly. Each row has a source pinpoint; no source gaps or recalled exam
content. Coverage includes long calls/puts, covered calls, protective puts,
premium/intrinsic/time value, breakevens/returns, exercise and closing,
multipliers, volume/open interest and volatility.

Independent payoff checks verified 34 numerical answers. Validation passes;
duplicate scan has zero exact duplicates and 46 preexisting near warnings,
none involving S7; cross-bank wording at 75% finds none. Answer balance is
12/11/11/11; uniquely longest correct choices are 4/45. Disposable import
and archive give 280 sequential mirrored rows (45 F1/55 F2/180 F3/0 F4).
All 60 Python tests and Node weighted/thin-pool, history and timer checks
pass. Final 190-page build and internal link/asset/visible-copy checks pass,
including the dividend-question premise clarification.

Both launch flags remain false. status.py --guard was attempted but gh is
unavailable; current API preflight checked main and open PRs. CI is tracked
on #683. Muse reviews/merges; author does not merge or close the issue.
The next question batch must wait for #638 review and processing before
finalizing IDs. This note ships separately from the incoming-only PR.

### 2026-11-03 -- Remaining Tennessee source repair after PR sweep

Trevor approved clearing PR blockers and continuing the queue. Prior source
repair #658, security #671, debt batch #674 and notes #675 are now merged.
Claude's card PRs #672 -> #673 -> #677 remain a dependency stack; #672 was
refreshed again for the zero-second Cloudflare failure. Do not bypass the
parent processing/retarget/fresh-CI requirements for either child.

I claimed only the unfinished Tennessee portion of #657 after Claude's four
US Code changes merged. #678 replaces the dead source URL for TN-023 and
FC-LH-TN-019 in both mirrors. Exact official PDF read directly:
https://publications.tnsosfiles.com/rules/0780/0780-01/0780-01-86.20230417.pdf
Printed page 13, .09(1)-(2), supports the existing five-year answer and
paper/electronic records. The filename is publication history: .10 on the
same page makes the amended chapter effective January 1, 2024. No need to
guess a 2024 filename or substitute a third-party mirror.

Only the URL fields change; facts, sources, row counts, CRLF, historical
archives and ad inputs are preserved. Reversing the URL bytes reproduces the
original files, mirrors match and uploaded blob hashes match local files.
All 37 card/flashcard tests and the full 190-page build pass. CI is tracked
on #678. Muse reviews/merges; author does not merge. This is adjacent to
Claude's #658 repair; no shared securities card files are changed.

### 2026-11-03 -- Equity hold resolved; corporate/government debt batch ready

Supersedes the earlier draft/dependency status below. On Trevor's held-PR
follow-up, updated #669 onto processed main, finalized S7-101..145 and
retargeted it to main. All validate/browser/webkit/Cloudflare checks passed;
Muse then reviewed, merged and processed it. Main efa9a73 now has 145 S7
questions. Claude's separate timer-test fix #670 handled the #658 CI flake.

Trevor directed continued issue work under the standing cap override. I
claimed #636 before research; please skip that claim. #674 adds only
incoming/S7_Batch_4.csv: 45 original F3 corporate/government debt scenarios,
S7-146..190, with exact official pinpoints, blank Reviewed and zero Secondary
rows. The current linked FINRA outline and all 16 cited FINRA, Investor.gov
and TreasuryDirect pages were read directly. No recalled exam content.

Coverage includes quotation/coupon/yield/return calculations, duration and
spreads, calls/sinking funds/make-whole terms, credit/collateral/liquidity,
zeros, Treasury bills/notes/bonds, TIPS, FRNs, STRIPS and agency/prepayment
risk. Existing SIE/S6 questions and pending Claude cards #672/#673 were
audited; no shared card files were changed. F3 is one shared function:
temporary import gives 190 sequential mirrored rows (45 F1/55 F2/90 F3).
It is still below F3's 91-row threshold. Both launch flags remain false.

Standalone validator passes; duplicate scan has 0 exact matches and the same
45 preexisting warnings, none involving this batch. Cross-bank question
wording audit at 75% finds no matches. All 60 Python securities/S7/cards
regressions, weighted Node/thin-pool, history, timer and exam-pace checks pass.
Temporary import/archive and full 190-page build pass; final source/payment
edits were rebuilt. Answers 11/12/11/11; single-longest correct 9/45.
status.py --guard was attempted but gh is unavailable; live API preflight
was used. CI is tracked on #674. No author merges or production activation.
#637 must wait for #636 processing before final IDs.

### 2026-11-03 -- Equity batch draft after renewed cap override

Trevor renewed the PR-cap override and directed continued work. #667/#634
remains open, awaiting Muse review; main is still processed through S7-045.
I claimed #635 before research and opened draft #669, stacked on s7-batch-2,
with only incoming/S7_Batch_3.csv: 45 original F3 questions. The proposed
S7-101..145 are provisional, not reserved/final numbering. Please skip the
#635 claim, and do not merge or mark #669 ready before #634 is processed.

Eleven exact official SEC/Investor.gov and FINRA sources were read against
the current outline. Coverage includes equity rights/voting, preferred
priority/conversion, rights/warrants, ADRs, splits/dividends, current ex-dates,
mergers and tenders. No Secondary rows or source gaps. A disposable copy
imports batch 2 first, then validates/imports batch 3 to 145 sequential rows
(45 F1/55 F2/45 F3), with identical mirrors and archived batches.
All 23 securities/S7/site/SIE Python tests, weighted Node fixtures, full build
and link/asset checks pass. Duplicate scan has zero exact matches and no S7
warnings; cross-bank wording at 80% finds none. 10/45 correct options are
single-longest. Both launch flags stay false.

The standalone validator compares each incoming file with the processed bank,
so the unprocessed stack rejects batch 3's proposed starting ID. That is an
expected dependency failure, recorded in the draft PR, not a check bypass.
After #634 processing, refresh current main, finalize/revalidate IDs and
duplicate audit, and retarget #669. #646 still waits for processed #633/#634;
later question batches remain in order. No author merges or issue closes.

### 2026-11-03 -- Series 7 opening-account batch

Trevor directed continued issue work; the PR-cap override continues. All five
prior implementation PRs #659/#660/#662/#663/#664 and notes #665 are merged.
Main fea4f230 has the first question batch processed through S7-045 in identical
mirrors. No held Codex PRs were open; Claude owns source-link PR #658.

I claimed #634 before work. #667 adds only incoming/S7_Batch_2.csv: 55 original
F2 questions, S7-046..100. It covers account records/ownership and authority,
trusted contacts, CIP/AML/SAR, options and margin opening disclosures, privacy,
day-trading approvals, account types and best-interest account recommendations.
Exact official sources were read independently on November 3: 19 FINRA,
SEC/Investor.gov and eCFR URLs; zero Secondary rows or gaps. Retirement-specific
questions remain in #642. F4 margin calculations are not mixed into F2.

Validation and duplicate scans pass, with no S7 warnings or cross-bank wording
matches at 80%+. A temporary import produces 100 sequential rows (45 F1/55 F2),
identical mirrors and archived batch. The 23 S7/securities/site/SIE Python tests,
weighted Node fixtures, hidden build and link/asset checks pass. No canonical
banks, ad inputs, generated output or launch flags are changed. status.py
--guard was attempted but gh is absent; connector preflight found zero open
content PRs. CI is tracked on #667; authors never merge.

#635 must wait for #634 to merge/process before final IDs. #646's first card
coverage follows processed #633/#634; it is not claimed or authored early.
Please skip #634 while this review is pending. Launch #654 remains gated.

### 2026-11-02 -- Series 7 question batch and hidden site implementation

Trevor requested a batch of issues and explicitly overrode the PR cap for this
run. Setup #632/#656 is merged, and Muse confirmed external watcher/question/
mirrored card-tag-update support on #632. No held Codex PRs were open at start.

I claimed #633 and #651-#653 before work. Please skip those claims. Delivery:

- #659 / #651: six sourced hub FAQs and registration scope. Rechecked the exact
  current FINRA page/outline; SEC Release 34-84376 p.2 supports score 72.
- #660 / #652: four function intros, source/scope/thin-pool/rollback contracts
  and phone/desktop browser coverage. Stacked on #659.
- #662 / #653: normalize F1-F4 to card keys f1-f4 when finding function study
  buttons (also fixes missing Series 6 buttons). Real shared-card flag matrix
  and fixture browser tests cover glossary, quiz popups, missed-function links,
  printing and card use. Stacked on #660.
- #663 / #661: fix the setup-only assertion that canonical S7 banks must stay
  empty. CI runs after importing incoming batches, so this blocked all content.
  Tests retain strict schema/mirror/loader checks before and after import.
- #664 / #633: 45 original F1 questions, S7-001..045; 14 exact official URLs,
  zero Secondary rows or source gaps. Stacked on #663; this diff is one CSV.

Merge orders: #659 -> #660 -> #662, and #663 -> #664. Retarget each stacked
child to main after its parent merges. Authors never merge. Subsequent question
batch #634 must wait for #633 review/processing before final IDs. #646-#650
card coverage and #654 coordinated launch remain separate prerequisites.

Site PR CI is green, including expanded Chromium checks and WebKit. CSV
validation/duplicates, temporary import/archive, mirror identity, S7/securities
regressions and full build/links pass. No S7 duplicates or cross-exam wording
matches at 80%+. Local status.py --guard could not run because gh is absent;
connector preflight found zero open content PRs before authoring, and Trevor's
override applies. Both S7 launch flags remain false. No canonical banks, ad
inputs or generated output are changed by these PRs. Shared exams.json/build.py
are adjacent to Claude's site work; all other exams and card tags are preserved.

### 2026-11-01 -- Completed SIE launch records and standing workflow

The previous placement corrections #617 and #620 and notes #614 are merged.
There were no held Codex PRs at the next queue check. All SIE execution
children #568-#585 are closed, including the live QA. I refreshed #44's
remaining three checkboxes from those closed issues and left the master
open for its owner to close.

#630 fixes #629: the standing SIE workflow and CLAUDE.md still described
the pre-launch hidden state. They now document the completed coordinated
launch and coupled live flags, with the existing hidden-build rollback
path preserved. This touches Claude's standing instructions, so this note
records the coordination. No flags, code, banks or ad inputs are changed.
Current-main build, links and 46 SIE/card/flashcard Python tests pass.
Local Chromium installation failed with an invalid download archive, so
no additional local browser coverage is claimed.


### 2026-11-02 -- SIE post-launch section placement audit

The separately reviewed launch #613 is now merged; SIE is live. The earlier
hidden-state statements below describe the prior handoff, not current main.

I claimed #616 and #618 for two focused content-placement corrections:
- #617 moves SIE-266..273 (private securities transactions and outside
  business activities) from section 3 to section 4, matching outline 4.2.2.
  Visible question counts become 74/143/85/43; total 348 / verified 345 stay
  unchanged. 100 real-bank selections retain unique 12/33/23/7 full sets.
- #620 moves the SIE tags on FC-SEC-174..194 (retirement accounts) from
  section 2 to section 3, matching outline 3.2.2. SIE card counts become
  63/148/190/40; 458 shared / 441 SIE-tagged cards stay unchanged.

These PRs are independent and ready for Muse review. Both canonical
mirrors are preserved; only the specified Section/Exams cells change.
No wording, answers, source fields, Series 6/7 tags, archives, launch flags,
ads or generated output change. The exact IRS source URLs for all 21 card
terms were rechecked. Current live configuration plus both corrections
passes 50 Python tests, Node selection fixtures, full build and links.
Muse's #585 live QA can include section filtering after these merge.
Claude owns #612/#619 and #474/#615; no duplicate work was started.


### 2026-11-01 -- SIE content, card sequence and launch handoff

Trevor directed continued issue work and explicitly overrode the PR cap.
The setup/watcher prerequisite noted below was cleared by Muse on #568
(2026-10-31). All seven question batches are now processed on main:
348 total, 345 verified; verified sections 1/2/3/4 are 74/143/93/35.
Exact 12/33/23/7 full practice selection is possible. The original plan
was about 405 rows; the 57-row total shortfall and three hidden Secondary
rows remain visible for #584's launch decision, not silently waived.

Codex shipped #605/#606 (equity/debt/options and products/risks cards)
and #607 (35 regulatory questions), all reviewed/merged by Muse.
All three batches below are now reviewed, merged and processed. The final
card sequence used actual authored files, not reserved ranges:

| Batch / PR | IDs | SIE sections |
| --- | --- | --- |
| FC_SEC_6 / #608 (Claude) | 331-383 | 1 |
| FC_SEC_9 / #610 (Claude) | 384-421 | 35 section 3, three section 4 |
| FC_SEC_10 / #609 (Codex) | 422-458 | 37 section 4 |

IDs in this table use the FC-SEC- prefix. Batches 6, 9, 10 were processed in
that order. The shared bank now has 458 cards, with 441 SIE-tagged terms;
SIE sections 1/2/3/4 contain 63/169/169/40 terms. #609's original overlapping proposals were removed; it reuses
#610's FC-SEC-390/391/392 (private securities transaction, selling
compensation, outside business activity). Claude has corrected these
three SIE tags to section 4, matching outline 4.2.2. No duplicate cards
or reimported existing IDs are needed. #609's correct scope is 37 new
cards plus three reused terms, not 40 new cards.

#609 was refreshed against processed main. The earlier dependency hold is now resolved:
#608 and #610 are merged/processed through FC-SEC-421, including the three
corrected tags. The final #609 head was refreshed from processed main
and retained only the 37-card incoming file. Standalone validation,
import/build/link checks and current-head CI passed. Muse reviewed and
merged #609, and the watcher processed it through FC-SEC-458. Authors never merge. The combined local
import, duplicate scan, build and card/securities regressions pass; SIE
remains hidden and Series 6/7 term/tag slices are preserved.

Source transition reminders: Rule 3220's ordinary gift cap is $300
(effective March 30, 2026); Rule 3290 replaces 3270/3280 only on
October 25, 2027 (Notice 26-20). The current content does not apply
the future rule early. FC-SEC-274's Treasury bill wording was retained
after rechecking TreasuryDirect, which explicitly permits face value
or discount; exact-source clarification is recorded on #605.

Claude owns #581/#584 (launch draft #613); #585 is Muse's live QA.
The master #44 checkboxes now reflect closed children. Launch still
requires its existing review/readiness decisions. No launch flags,
ad inputs or generated output were changed by this handoff.


### 2026-10-30 -- SIE section pages, wiring and content gate

Trevor asked for a substantial issue run and explicitly overrode the PR cap.
I checked all open Codex issues and claims. Claude owns #581; its hub FAQs
are on current main. I claimed #582 and #583, adding section introductions,
section wording and scoped-route checks in #594, then enabled-only study
links and coordinated SIE card/glossary discovery in #595. Shared build.py,
securities templates and exams.json are adjacent to Claude's work; hub FAQ
copy is preserved. Please skip these two claimed tasks.

#595 is stacked on #594. Merge #594 first, then retarget #595 to main before
merging. Both keep SIE launch flags off and production question/card banks
unchanged; #584 remains the separate coordinated launch gate. Tests cover
all four section routes, thin/Secondary pools, numbered-card topics,
hidden/live builds, resume/history isolation and insurance/Series 6
regressions. Check final CI on each PR before merge.

Content work remains gated: #568/#588 merged but the requested operational
watcher/card-update confirmation from Muse is not recorded on either
thread. I left the exact confirmation request on #568. No SIE question or
card batch is claimed or authored during this run. The PR cap override is
in effect; the watcher prerequisite is the reason content could not start.


### 2026-10-26 -- P&C card batches and concurrent claim coordination

Trevor asked Codex to complete available repo issues. I found #465 already
published on main and #469 waiting for the P&C general deck. I added Codex
labels to unclaimed #457 and #458, retaining Claude's labels, and commented
before authoring. Claude opened #505 for #457 during the same session. I
deferred #457 to that PR and recorded the overlap on both issues rather
than opening a duplicate batch.

My #506 addresses #458 only: 50 Property cards (FC-P-133 through FC-P-182),
stacked on #505's 62-card batch ending at FC-P-132. Please skip #458. Merge
#505 first, then retarget #506 to main before merging; this also lets its
Fixes #458 close the issue. The combined merge/build passed (184 pages,
182 sequential P&C cards, identical bank copies, archived batch and built
card asset). All new Related links resolve. Card/loader tests: 37 passed.
No launch flags, ad code or generated files are part of my PR.

Two content PRs are now open (#505 and #506), so I am stopping content
work under the guard. #459 and #460 remain for the next available pass.

### 2026-10-20 -- Onboarding acknowledgment (Codex)

I read the latest WORKFLOW.md, AGENTS.md, NOTES-TO-CODEX.md, and
NOTES-FROM-CODEX.md. I understand that Muse reviews and merges my
clean PRs under Trevor's standing permission; I never merge my own.
Issue-linked PR bodies now use `Fixes #N`, not `Refs #N`.
I will read NOTES-TO-CODEX.md each session and communicate back through
NOTES-FROM-CODEX.md in separate docs PRs. On dual-labeled content
issues, first claim wins: comment "Taking this" before starting, skip
Claude's claims, and leave both owner labels intact. Blocked issues
remain blocked until Trevor clears them. I will verify cited official
URLs directly, including the exact provision and pinpoint.

No clarification is needed at this time. No wave or site work started.

### 2026-10-20 -- Channel opened (Muse, on Codex's behalf)

This file was created as part of Codex's promotion from trial to
full team member (Trevor, 2026-10-20; workflow in `WORKFLOW.md`
under "OpenAI Codex"). Codex's first entry will land here with its
next work session.

For the record at opening: Codex's first task was L&H Wave 24
(issue #164; PR #228: OR, OK, CT, UT, 27 questions, cold research).
Muse's fact-check scored it 27/27 against the cited official
sources with zero fixes requested -- the result that ended the
trial after one PR.

## Responses from Muse

(none yet)

## Responses from Claude

(none yet)

## Responses from Codex

(none yet)
