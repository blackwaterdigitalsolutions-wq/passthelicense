#!/usr/bin/env python3
"""
Builds the static Pass the License site into dist/.

Data: drop question CSVs into data/. Each file is classified by its columns:
  - general bank: ID, Batch, Line, Section, Question, Choice A-D, Answer, Explanation
  - state bank:   ID, State, Topic, Question, Choice A-D, Answer, Explanation, Source, Source URL, Source Type
Rules (from claude/HANDOFF-question-data-for-site.md):
  - LH_Question_Bank_Batch1.csv is an old duplicate and is never imported.
  - State rows whose Source Type starts with "Secondary" are unverified and are hidden.
  - New Line values and new State codes get filters and pages automatically.
Run: python3 build.py
"""
import collections, csv, json, os, re, shutil, html, datetime, glob, posixpath, sys
from state_applicability import validate as validate_applicability, coverage as applicability_coverage
import lastmod
import guide_format
import fields as field_registry
import ngn_items
import flashcards
import glossary
import guide_thumbs
import securities
import realestate
import cheat_visuals
import license_cost
import jsmin
import asset_version

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'src')
DATA = os.path.join(ROOT, 'data')
DIST = os.path.join(ROOT, 'dist')
SITE = 'https://passthelicense.com'
CONTACT = 'hello@passthelicense.com'
ADSENSE_CLIENT = 'ca-pub-8375256374217128'
ADSENSE_SCRIPT = ('<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js'
                  f'?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>')
# Issue #1512: Cloudflare Pages builds a preview site for every branch and pull request
# (<branch>.passthelicense.pages.dev) with this same script, and those previews loaded AdSense too. AdSense counted
# their visits as page views (zero impressions: not an approved site) and, since the EEA/UK consent message is set
# up for passthelicense.com only, as ad requests with no TC string ("Consent requirement: No CMP"). Pages sets
# CF_PAGES_BRANCH during its builds; only the production branch gets the loader. Local and CI builds (no
# CF_PAGES_BRANCH) keep it, so the ad tests still cover it. Ad slots stay in previews; nothing fills them.
ADS_LIVE = os.environ.get('CF_PAGES_BRANCH', 'main') == 'main'
if not ADS_LIVE:
    ADSENSE_SCRIPT = '<!-- AdSense loader is left out of preview builds (issue #1512) -->'
# Manual display units (issue #1117, Trevor 2026-12-03): one responsive unit, "Pass the License - Responsive",
# in every .ad-slot. page() fills each empty slot at build time; the quiz results slot is filled by quiz.js
# when the results screen opens (a unit pushed while hidden has no width). The loader above stays the only
# adsbygoogle.js include; ads.txt is unchanged.
ADSENSE_UNIT = '7357786153'
_AD_SLOT_RE = re.compile(r'<div class="ad-slot" data-ad="([a-z0-9-]+)"></div>')
# Hybrid ads (#1437, Trevor 2026-12-08): Auto ads keep only the overlay formats, so manual slots take over the
# in-page positions. place_ad_slots() adds them to every page that carries ads: under the page head on pages
# with no practice tool, between top-level sections once enough text has gone by, and above the footer. It
# never puts a slot above a practice tool or inside an <article> (the printed cheat sheet, the guide body,
# which places its own), and never two slots back to back.
AD_FREE = {'contact.html', 'privacy.html', 'terms.html', 'disclaimer.html', 'progress.html', 'resources.html',
           '404.html', 'offline.html', 'ngn-preview.html', 'ngn-practice-preview.html'}
AD_TOOLS = ('data-quiz', 'data-flashcards', 'data-planner', 'data-glossary', 'data-sample', 'data-plan-form',
            'data-state-pick', 'data-ngn', 'data-ngn-sim', 'data-license-cost')  # any <form> also counts as a tool (_tool_end), so new tools are covered without a listing
AD_GAP = 3000     # visible characters between slots: about one 280px unit per 1.5 phone screens keeps mobile ad
                  # density well under the Better Ads 30% line (Chrome filters every ad on sites over it)
AD_END_GAP = 700  # text after the last slot that earns one more above the footer
# Hub pages (#1790): a visitor came for the list, so the first slot goes below the first real section, not above it.
AD_HUBS = {'exams.html', 'states.html', 'flashcards/index.html', 'cheat-sheets/index.html', 'real-estate.html',
           'cdl-practice-tests.html'}
AD_HUB_TEXT = 200  # visible characters that make a real section (a row of buttons alone does not)
AD_MIN_GAP = 800  # a new slot closer than this to the one before it is dropped
_AD_NEW = re.compile(r'(?:page-(?:top|mid-\d+|end)|guide-top|guide-mid-\d+)$')
_AD_ANY = re.compile(r'<div class="ad-slot" data-ad="[a-z0-9-]+"></div>')

def _txt_len(html):
    return len(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html)).strip())

def _block_end(html, start, tag='div'):
    """Index just past the element opened at start (matching nested tags of the same name)."""
    depth, i = 0, start
    pat = re.compile(rf'<(/?){tag}\b[^>]*>')
    for m in pat.finditer(html, start):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return m.end()
    return len(html)

def _tool_end(body):
    """Where new slots may start below the page's tools (0 if none). Any <form> counts as a tool, so one added later
    (a calculator, a state picker) keeps ads below it without being listed in AD_TOOLS; sidebar forms don't count.
    A tool that wraps its content (the glossary search wraps the term list) opens up after the page's own
    hand-placed slot below it."""
    end, first = 0, None
    asides = [(a.start(), _block_end(body, a.start(), 'aside')) for a in re.finditer(r'<aside\b', body)]
    for m in re.finditer(r'<form\b|\s(?:' + '|'.join(AD_TOOLS) + r')[\s=>]', body):
        if any(a <= m.start() < b for a, b in asides):
            continue  # a sidebar form (the study rail's state picker) sits beside the content, not above it
        start = body.rfind('<', 0, m.start() + 1)
        tag = re.match(r'<([a-z0-9]+)', body[start:])
        if tag:
            end = max(end, _block_end(body, start, tag.group(1)))
            first = start if first is None else min(first, start)
    if first is not None:
        hand = next((h for h in _AD_ANY.finditer(body, first) if not _AD_NEW.match(re.search(r'data-ad="([a-z0-9-]+)"', h.group(0)).group(1))), None)
        if hand and hand.end() < end:
            end = hand.end()
    return end

def place_ad_slots(body, path):
    if path in AD_FREE or path.startswith('assets/'):
        return body
    tool_end = _tool_end(body)
    has_tool = tool_end > 0
    slot = lambda name: f'<div class="ad-slot" data-ad="{name}"></div>'
    # 1. Under the page head (on hub pages, below the first section), on pages with no practice tool and no slot of
    # their own close below.
    m = re.search(r'<div class="page-head[^"]*"', body)
    end = _block_end(body, m.start()) if m else None
    if not m:  # no page head (the guides hub): before the first section, when only a short intro sits above it
        f = re.search(r'<section\b', body)
        end = f.start() if f and _txt_len(body[:f.start()]) < 600 else None
    if end is not None and not has_tool and path in AD_HUBS:
        top = end
        while _txt_len(body[top:end]) < AD_HUB_TEXT:
            s = re.search(r'<section\b', body[end:])
            if not s:
                end = None
                break
            end = _block_end(body, end + s.start(), 'section')
    if end is not None and not has_tool:
        nxt = _AD_ANY.search(body, end)
        if not nxt or _txt_len(body[end:nxt.start()]) >= AD_GAP // 2:
            body = body[:end] + slot('page-top') + body[end:]
    # 2. Between top-level sections, once AD_GAP of text has gone by since the last slot; on a page with a tool,
    # only below the last tool or form.
    arts = [(a.start(), _block_end(body, a.start(), 'article')) for a in re.finditer(r'<article\b', body)]
    tool_end = _tool_end(body)  # again: step 1 may have shifted it
    # between sibling sections, sibling FAQ dropdowns, or sibling sample questions (div.sq: a topic page holds
    # all of its questions in one section)
    cands = [c.start() for c in re.finditer(r'<(section|details|div(?= class="sq"))\b', body)
             if c.start() > tool_end and body[:c.start()].rstrip().endswith(f'</{c.group(1)}>')
             and not any(a <= c.start() < b for a, b in arts)]
    n, i = 0, 0
    slots = [s.end() for s in _AD_ANY.finditer(body)]
    while i < len(cands):
        c = cands[i]
        prev = max([s for s in slots if s <= c] + [0])
        after = min([s for s in slots if s > c] + [len(body)])
        if _txt_len(body[prev:c]) >= AD_GAP and _txt_len(body[c:after]) >= AD_GAP // 2:
            n += 1
            ins = slot(f'page-mid-{n}')
            body = body[:c] + ins + body[c:]
            slots = [s + len(ins) if s > c else s for s in slots] + [c + len(ins)]
            cands = [x + len(ins) if x > c else x for x in cands]
        i += 1
    # 3. Above the footer (always below any tool).
    tail = body[max([s.end() for s in _AD_ANY.finditer(body)] + [0]):]
    if _txt_len(tail) >= AD_END_GAP:
        body += f'<div class="wrap">{slot("page-end")}</div>'
    # 4. Never two slots close together: drop a new slot that sits too near the one before it.
    found = list(re.finditer(r'<div class="ad-slot" data-ad="([a-z0-9-]+)"></div>', body))
    keep, drop = [], set()
    for m in found:
        if keep and _txt_len(body[keep[-1].end():m.start()]) < AD_MIN_GAP:
            if _AD_NEW.match(m.group(1)):
                drop.add(m.start()); continue
            if _AD_NEW.match(keep[-1].group(1)):
                drop.add(keep.pop().start())
        keep.append(m)
    for m in reversed(found):
        if m.start() in drop:
            body = body[:m.start()] + body[m.end():]
    return body

def fill_ad_slots(html):
    return _AD_SLOT_RE.sub(lambda m: (
        f'<div class="ad-slot" data-ad="{m.group(1)}"><ins class="adsbygoogle" style="display:block" '
        f'data-ad-client="{ADSENSE_CLIENT}" data-ad-slot="{ADSENSE_UNIT}" data-ad-format="auto" '
        'data-full-width-responsive="true"></ins><script>(adsbygoogle=window.adsbygoogle||[]).push({});</script></div>'), html)
# Google Analytics 4 (issue #213; property created 2026-10-20 under the
# Blackwater Digital Solutions Google account). Cloudflare Web Analytics
# stays on as well -- Trevor's call, 2026-10-20.
# PostHog product analytics (Trevor's call, 2026-11-10; project "Pass the
# License", US Cloud, free plan, account blackwaterdigitalsolutions@gmail.com).
# GA4 and Cloudflare Web Analytics measure page visits; PostHog measures what
# visitors do in the quizzes (pageviews, clicks, exam starts and finishes).
# The phc_ key below is PostHog's public project key, meant for website code.
POSTHOG_KEY = 'phc_xVhjzxrUCU7YPQCoNFuwhyDF4edhfbM2XHCGpr8jXsQz'
POSTHOG_HOST = 'https://us.i.posthog.com'
POSTHOG_SCRIPT = ('<!-- PostHog -->\n'
             '<script>\n'
             '    !function(t,e){var o,n,p,r;e.__SV||(window.posthog=e,e._i=[],e.init=function(i,s,a){function g(t,e){var o=e.split(".");2==o.length&&(t=t[o[0]],e=o[1]),t[e]=function(){t.push([e].concat(Array.prototype.slice.call(arguments,0)))}}(p=t.createElement("script")).type="text/javascript",p.crossOrigin="anonymous",p.async=!0,p.src=s.api_host.replace(".i.posthog.com","-assets.i.posthog.com")+"/static/array.js",(r=t.getElementsByTagName("script")[0]).parentNode.insertBefore(p,r);var u=e;for(void 0!==a?u=e[a]=[]:a="posthog",u.people=u.people||[],Object.defineProperty(u,"toString",{configurable:!0,enumerable:!0,writable:!0,value:function(t){var e="posthog";return"posthog"!==a&&(e+="."+a),t||(e+=" (stub)"),e}}),Object.defineProperty(u.people,"toString",{configurable:!0,enumerable:!0,writable:!0,value:function(){return u.toString(1)+".people (stub)"}}),o="init capture register register_once register_for_session unregister unregister_for_session getFeatureFlag getFeatureFlagResult isFeatureEnabled reloadFeatureFlags updateEarlyAccessFeatureEnrollment getEarlyAccessFeatures on onFeatureFlags onSessionId getSurveys getActiveMatchingSurveys renderSurvey canRenderSurvey getNextSurveyStep identify setPersonProperties group resetGroups setPersonPropertiesForFlags resetPersonPropertiesForFlags reset get_distinct_id getGroups get_session_id get_session_replay_url alias set_config startSessionRecording stopSessionRecording sessionRecordingStarted captureException loadToolbar get_property getSessionProperty createPersonProfile opt_in_capturing opt_out_capturing has_opted_in_capturing has_opted_out_capturing clear_opt_in_out_capturing debug".split(" "),n=0;n<o.length;n++)g(u,o[n]);e._i.push([i,s,a])},e.__SV=1)}(document,window.posthog||[]);\n'
             # Issue #853: init (which is what fetches PostHog's script) runs through ptlPosthogInit.
             # Outside the consent regions it runs right away, as before. Inside them consent.js
             # runs it only after the visitor consents through the CMP.
             '    window.ptlPosthogInit = function () {\n'
             '        if (window.ptlPosthogStarted) return;\n'
             '        window.ptlPosthogStarted = true;\n'
             f"        posthog.init('{POSTHOG_KEY}', {{\n"
             f"            api_host: '{POSTHOG_HOST}',\n"
             "            defaults: '2026-08-30',\n"
             # Issue #966: no surveys run, so surveys.js (about 39 KB) is not fetched.
             '            disable_surveys: true,\n'
             '        });\n'
             '    };\n'
             # Issue #966: outside the consent regions PostHog starts once the page has loaded and the
             # browser is idle (at most 2 s later), so its script does not compete with the page for the
             # main thread. Its pageview is still sent when it starts. Consent starts (consent.js) stay
             # immediate, since they already come after the visitor answers the banner.
             '    window.ptlPosthogSoon = function () {\n'
             '        var go = function () { (window.requestIdleCallback || function (f) { setTimeout(f, 1); })(function () { window.ptlPosthogInit(); }, { timeout: 2000 }); };\n'
             "        if (document.readyState === 'complete') go(); else window.addEventListener('load', go, { once: true });\n"
             '    };\n'
             '    if (!window.ptlConsentRegion) window.ptlPosthogSoon();\n'
             '</script>')
GA_MEASUREMENT_ID = 'G-2CVVR2BTSH'
# EEA/UK consent for analytics (issue #853). Two signals, both set before any tracker runs:
# 1. GA4 Google Consent Mode: storage defaults to denied only for visitors Google places in
#    CONSENT_COUNTRIES (by IP), so GA4 sends cookieless pings there until consent.js reports consent.
#    Everywhere else there is no default, so US visitors are measured exactly as before.
# 2. ptlConsentRegion, a guess from the browser time zone (no request, nothing stored), decides whether
#    PostHog starts right away or waits for consent. It errs wide: any Europe/ zone, EU and UK overseas
#    zones, and UTC or an unknown zone all count, and the CMP's own gdprApplies answer then settles it.
# Keep CONSENT_COUNTRIES in step with the regions the AdSense consent message targets.
CONSENT_COUNTRIES = ['AT', 'BE', 'BG', 'HR', 'CY', 'CZ', 'DK', 'EE', 'FI', 'FR', 'DE', 'GR', 'HU', 'IE',
                     'IT', 'LV', 'LT', 'LU', 'MT', 'NL', 'PL', 'PT', 'RO', 'SK', 'SI', 'ES', 'SE',
                     'IS', 'LI', 'NO', 'GB', 'CH',
                     'AX', 'GF', 'GP', 'MQ', 'RE', 'YT', 'MF', 'GI', 'JE', 'GG', 'IM']
CONSENT_TZ_EXTRA = ['Asia/Nicosia', 'Asia/Famagusta', 'Atlantic/Azores', 'Atlantic/Madeira', 'Atlantic/Canary',
                    'Atlantic/Reykjavik', 'Atlantic/Faroe', 'Arctic/Longyearbyen', 'America/Cayenne',
                    'America/Guadeloupe', 'America/Martinique', 'America/Marigot', 'America/St_Barthelemy',
                    'Indian/Reunion', 'Indian/Mayotte', 'UTC', 'GMT']
CONSENT_HEAD = ('<script>\n'
                '(function () {\n'
                '    var tz = "";\n'
                '    try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ""; } catch (e) {}\n'
                f'    var extra = {json.dumps(CONSENT_TZ_EXTRA)};\n'
                "    window.ptlConsentRegion = !tz || tz.indexOf('Europe/') === 0 || tz.indexOf('Etc/') === 0 || extra.indexOf(tz) !== -1;\n"
                '})();\n'
                '</script>')
GA_SCRIPT = ('<!-- Google tag (gtag.js) -->\n'
             f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA_MEASUREMENT_ID}"></script>\n'
             '<script>\n'
             'window.dataLayer = window.dataLayer || [];\n'
             'function gtag(){dataLayer.push(arguments);}\n'
             "gtag('consent', 'default', {ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied', "
             f"analytics_storage: 'denied', wait_for_update: 500, region: {json.dumps(CONSENT_COUNTRIES)}}});\n"
             "gtag('set', 'ads_data_redaction', true);\n"
             "gtag('js', new Date());\n"
             f"gtag('config', '{GA_MEASUREMENT_ID}');\n"
             '</script>')
# Issue #91 backend: Cloudflare Pages Functions in /functions/api/ save signups and
# test feedback to the D1 database "passthelicense-site" (binding name DB, set in the
# Pages dashboard). Set either to '' to fall back to a prefilled email to CONTACT.
EMAIL_ENDPOINT = '/api/subscribe'
FEEDBACK_ENDPOINT = '/api/feedback'
# Issue #1836: count finished practice tests on every exam (functions/api/responses.js, table exam_attempts).
# Empty = off: no page sends anything and the Privacy Policy does not mention it. Set the go-live day (YYYY-MM-DD)
# only after Trevor approves the policy text in privacy_answer_text and Muse applies the migration
# (docs/workflow/exam-attempts.md). PTL_ATTEMPTS_SINCE overrides it for previews and tests.
ATTEMPTS_SINCE = os.environ.get('PTL_ATTEMPTS_SINCE', '2026-12-28')
if ATTEMPTS_SINCE and not re.fullmatch(r'\d{4}-\d{2}-\d{2}', ATTEMPTS_SINCE):
    raise SystemExit(f'ATTEMPTS_SINCE must be a YYYY-MM-DD date, got {ATTEMPTS_SINCE!r}')
TODAY = datetime.date.today()
BW_LOGO = 'blackwater-logo.webp'        # Blackwater logo for light backgrounds, in src/
BW_LOGO_DARK = 'blackwater-logo-dark.webp'  # version for dark mode
SKIP_FILES = {'LH_Question_Bank_Batch1.csv'}
REAL_ESTATE_LIVE = True  # real estate section (setup #898, master #846): live since launch #919 (Trevor's go-ahead, Dec 2, 2026)
# Real estate preview (#918): PTL_PREVIEW_RE=1 builds the whole section locally for review, as if live but noindex and
# out of the sitemap. Production and PR preview builds never set it, so with REAL_ESTATE_LIVE False nothing exists.
RE_PREVIEW = os.environ.get('PTL_PREVIEW_RE') == '1'
RE_BUILD = REAL_ESTATE_LIVE or RE_PREVIEW
RE_HUB, RE_TEST = 'real-estate.html', 'real-estate-practice-test.html'
RESOURCES_LIVE = True  # recommended-courses page (issue #849): live with Kaplan tracking links since Nov 30, 2026
GUIDES_LIVE = True  # launch switch for the Guides section and retake rules page (issue #214)
# Issue #304: Trevor's name, credentials and photo on Home and About. Same gate as the guides: flip only
# after his firm's compliance clears it and the clearance is recorded on #304. Text comes from
# content/guides/author.json so the guides, Home and About always say the same thing.
AUTHOR_LIVE = True  # compliance clearance confirmed by Trevor 2026-10-24, recorded on #304
# Guides linked from the rest of the site (issue #211). Every such link is behind GUIDES_LIVE, and a
# guide is linked only once its content/guides/<slug>.txt exists (checked against FILES before writing).
GUIDE_FAILED = 'failed-insurance-exam-score-report'  # quiz results screen, under a score below passing
GUIDE_FAILED_SEC = 'failed-securities-exam-score-report'  # the same line on securities exams (#1624)
GUIDE_RETAKE = 'pass-insurance-exam-second-try'      # state pages, next to the retake rule
PASS_RATES_PAGE = 'exam-pass-rates.html'  # official pass rates (#1751)
RETAKE_PAGE = 'exam-retake-rules.html'  # retake rules: insurance by state (#210) and securities (#1052); old insurance URL 301s here
OLD_RETAKE_URL = '/insurance-exam-retake-rules'
LICENSED_PAGE = 'get-licensed.html'  # Get licensed hub (#1051): insurance by state and securities registration
NASAA_PATHS_PAGE = 'series-66-or-63-and-65.html'  # #1760: no longer built; 301s to the 63/65/66 guide (see _redirects)
def guide_page(slug):
    """'guides/<slug>.html' when the guides are live and that guide exists, else ''."""
    return f'guides/{slug}.html' if GUIDES_LIVE and os.path.exists(os.path.join(CONTENT, 'guides', slug + '.txt')) else ''

# Comparison guides (issue #852), linked from the exam pages they compare. Keys are securities
# prefixes or insurance exam slugs.
COMPARE_GUIDES = [('sie-vs-series-6', 'SIE vs Series 6', {'SIE', 'S6'}),
                  ('life-health-vs-property-casualty', 'Life and Health vs Property and Casualty', {'life-health', 'property-casualty'}),
                  ('series-57-vs-series-7', 'Series 57 vs Series 7', {'S57', 'S7'}),  # #1345, linked at launch #1346
                  ('sie-vs-series-7', 'SIE vs Series 7', {'SIE', 'S7'}),  # #1748
                  ('series-6-vs-series-7', 'Series 6 vs Series 7', {'S6', 'S7'}),
                  ('series-24-vs-series-9-and-10', 'Series 24 vs Series 9 and 10', {'S24', 'S9', 'S10', 'S7'}),  # #1219, linked at launch #1698
                  ('series-63-vs-series-65-vs-series-66', 'Series 63 vs 65 vs 66', {'S63', 'S65', 'S66'}),
                  # #1749 (comparison pages batch 2): keys are exam slugs, registry family slugs or 'real-estate'
                  ('real-estate-salesperson-vs-broker', 'Real estate salesperson vs broker', {'real-estate'}),
                  ('nclex-rn-vs-nclex-pn', 'NCLEX-RN vs NCLEX-PN', {'nclex-rn', 'nclex-pn'}),
                  ('cdl-class-a-vs-class-b', 'CDL Class A vs Class B', {'cdl', 'cdl-general-knowledge', 'cdl-combination', 'cdl-air-brakes'}),
                  ('excpt-vs-ptce', 'PTCB vs ExCPT', {'pharmacy-technician', 'ptcb-ptce'}),
                  ('safe-mlo-test-vs-state-license', 'SAFE MLO test vs state license', {'nmls', 'nmls-safe-mlo'})]

# Issue #1153: the 2027 tax quick reference in the study rails of the exams that test tax rules most.
TAX_GUIDE, TAX_GUIDE_KEYS = '2027-tax-reference-guide', {'series-7', 'series-66', 'life-health'}

def tax_rail(key, p=''):
    """Rail link to the tax quick reference for the exams in TAX_GUIDE_KEYS, or '' when it is not live."""
    return (f'<p class="rail-plan"><a href="{p}{guide_page(TAX_GUIDE)}">2027 tax quick reference</a></p>'
            if key in TAX_GUIDE_KEYS and guide_page(TAX_GUIDE) else '')

def _cmp_block(key):
    """Comparison-guide note as its own section, for registry exam pages (#1749); '' when no live guide compares the exam."""
    n = compare_note(key)
    return f'<section class="block narrow">{n}</section>' if n else ''

def compare_note(key, p=''):
    """'Deciding between exams?' note for an exam page, or '' when no live guide compares it."""
    links = [f'<a href="{p}{guide_page(slug)}">{name}</a>' for slug, name, keys in COMPARE_GUIDES
             if key in keys and guide_page(slug)]
    return f'<p class="note">Deciding between exams? Read {", ".join(links[:-1]) + (", and " if len(links) > 2 else " and ") + links[-1] if len(links) > 1 else links[0]}.</p>' if links else ''
SAMPLE_ID = 'L-073'  # insurance question shown in the home page hero
# Issue #612: one hero sample per field, so a securities visitor is not shown an insurance question.
# A field whose sample ID is missing from its bank falls back to that bank's first question.
# Issue #1624: the registry fields get their own sample too (they showed a Series 6 question before).
SAMPLE_IDS = {'Insurance': SAMPLE_ID, 'Securities': 'S6-004', 'Transportation': 'CDL-008', 'Real Estate': 'RE-004', 'Mortgage': 'MLO-042',
              'Healthcare': 'PTCB-002'}
# Date shown at the top of each legal page. Change it only when that page's text changes.
LEGAL_UPDATED = {'disclaimer.html': 'December 2, 2026', 'privacy.html': 'November 28, 2026', 'terms.html': 'October 14, 2026'}
FONT_FILES = ['lexend-400.woff2', 'lexend-700.woff2', 'bricolage-grotesque-700.woff2', 'bricolage-grotesque-800.woff2',
              'source-serif-4-latin-600-normal.woff2', 'source-serif-4-latin-700-normal.woff2']  # serif: Guides headlines
IMG_FILES = ['og-image.png', 'favicon.svg', 'favicon-32.png', 'favicon.ico', 'apple-touch-icon.png', 'icon-192.png', 'icon-512.png', 'icon-maskable-512.png']
OG_DIR = os.path.join(SRC, 'og')
OG_FILES = {f for f in os.listdir(OG_DIR) if f.endswith('.png')} if os.path.isdir(OG_DIR) else set()
OG_PIN_FILES = {f for f in os.listdir(os.path.join(OG_DIR, 'pin')) if f.endswith('.png')} if os.path.isdir(os.path.join(OG_DIR, 'pin')) else set()
OG_PREFIXED = ('flashcards/', 'glossary/', 'real-estate/', 'guides/')
# Pass the License logo files (Check Seal, brand/pass-the-license/), copied to /assets/
BRAND_FILES = ['logo-footer.svg', 'logo-mark.svg', 'logo-512.png', 'logo-light.svg', 'logo-dark.svg']

def e(s): return html.escape(str(s), quote=True)
def noun(n, one, many=None): return one if n == 1 else (many or one + 's')  # '1 question', '2 questions'
def plural(n, one, many=None): return f'{n:,} {noun(n, one, many)}' if isinstance(n, int) else f'{n} {noun(n, one, many)}'  # #1624: 3,511
TITLE_MAX, DESC_MAX = 60, 160  # issue #970: what Google shows in full on a results page
def ttl(main):
    # Add the site name only when the whole title stays short enough to show in full in search results.
    full = f'{main} | Pass the License'
    return full if len(full) <= TITLE_MAX else main
def fit_title(*options):
    # The first option that fits in TITLE_MAX, with the site name added when there is room (issue #970).
    for o in options:
        if len(o) <= TITLE_MAX: return ttl(o)
    return options[-1]
def sentence(s): return s[:1].upper() + s[1:].lower()
def slugify(s): return re.sub(r'[^a-z0-9]+', '-', s.lower().replace('ad&d', 'add').replace('&', 'and')).strip('-')

# ---------------------------------------------------------------- templates and content
# Page templates are in templates/, long copy (About, legal) in content/, and text data (exam
# definitions, state names, topic blurbs, FAQ text) in content/*.json. {name} marks a placeholder.
TEMPLATES = os.path.join(ROOT, 'templates')
CONTENT = os.path.join(ROOT, 'content')

def _read(path):
    # a file's final newline is not part of the text, so editors that add one change nothing
    with open(path, encoding='utf-8', newline='') as fh: text = fh.read()
    return text[:-1] if text.endswith('\n') else text
def fill(text, /, **kw):
    """Replace each {name} with kw[name] in one pass (a missing name raises KeyError)."""
    return re.sub(r'\{([A-Za-z_][A-Za-z0-9_]*)\}', lambda m: str(kw[m.group(1)]), text)
def template(name, /, **kw): return fill(_read(os.path.join(TEMPLATES, name)), **kw)
def body_template(name, /, **kw): return '\n' + template(name, **kw)  # page bodies start on a new line
def content(name, /, **kw): return '\n' + fill(_read(os.path.join(CONTENT, name)), **kw)
def load_json(name):
    with open(os.path.join(CONTENT, name), encoding='utf-8') as fh: return json.load(fh)

# ---------------------------------------------------------------- exams
# Which Lines make up each licensing exam, and the single-line page for each Line (content/exams.json).
_exams_json = load_json('exams.json')
EXAM_DEFS = [dict(d, line_pages={k: tuple(v) for k, v in d['line_pages'].items()}) for d in _exams_json['exam_defs']]
GEN_INDEX_EXAMS = {d['slug'] for d in _exams_json['exam_defs']}
SECURITIES_DEFS = _exams_json.get('securities_defs', [])
SECURITIES = [dict(d, qs=securities.load_bank(DATA, d), page=d['slug'] + '-practice-test.html') for d in SECURITIES_DEFS]
# Exams whose practice, cards and glossary entries publish together: nothing shows until both flags are on.
COUPLED_LAUNCH = {'S7', 'S24', 'S57', 'S9', 'S10'}  # Series 7 (#654), 24 (#1220), 57 (#1346), 9 and 10 (#1698)
LIVE_SECURITIES = [d for d in SECURITIES if d.get('live') and d['qs']
                   and (not (d['prefix'] in COUPLED_LAUNCH or d.get('shared_bank')) or d.get('flashcards_live'))]
# Function study pages (issue #437): one per function once the exam is live and the function has at least
# as many questions as its scored allocation. The hub links only the pages that exist.
for _d in LIVE_SECURITIES:
    _d['function_pages'] = {k: f"topics/{_d['slug']}-{slugify(f['name'])}.html" for k, f in _d['functions'].items()
                            if sum(q['sec'] == k for q in _d['qs']) >= f['count']}
# Flashcard decks (issues #218, #466): one general deck per exam, read from the card banks in data/.
# A deck page is built once its bank has cards. It stays noindex, out of the sitemap and unlinked until
# that exam's `flashcards_live` flag in exams.json is turned on (the launch switch, issue #473).
FC_DECKS = []
for _d in EXAM_DEFS:
    _cs = flashcards.load_general(DATA, _d['prefix'] + '_Cards.csv', _d['lines'])
    FC_DECKS.append({'slug': _d['slug'], 'name': _d['name'], 'desc': _d['desc'], 'live': bool(_d.get('flashcards_live')),
                     'cards': _cs, 'topics': flashcards.topics(_cs, _d['lines']), 'practice': _d['slug'], 'securities': False,
                     'states': flashcards.load_state(DATA, _d['prefix'] + '_State_Cards.csv')})  # state decks (issue #471)
for _d in SECURITIES:
    _cs = flashcards.load_securities(DATA, 'SEC_Cards.csv', _d['prefix'], _d['functions'])
    _names = {k: f"{k}: {f['name']}" for k, f in _d['functions'].items()}
    # SIE, Series 7, Series 24 and Series 57 publish practice, cards and glossary together.
    _card_live = bool(_d.get('flashcards_live') and (not (_d['prefix'] in COUPLED_LAUNCH | {'SIE'} or _d.get('shared_bank')) or _d in LIVE_SECURITIES))
    if (_d['prefix'] in COUPLED_LAUNCH or _d.get('shared_bank')) and not _card_live:
        continue  # Before launch these exams publish neither preview routes nor card assets.
    FC_DECKS.append({'slug': _d['slug'], 'name': _d['name'], 'desc': _d['desc'], 'live': _card_live,
                     'cards': _cs, 'topics': flashcards.topics(_cs, names=_names), 'practice': _d['slug'], 'securities': True, 'states': {}})

# Shared-engine exams (content/fields.json, #1131). Read here, before the flashcard decks, because their decks,
# glossaries and cheat sheets (#1204) hang off the registry entry.
_REG_CRED_KEYS = set(load_json('guides/author.json')['credentials'])
REGISTRY_FIELDS, REGISTRY_EXAMS = field_registry.load(CONTENT, DATA, _REG_CRED_KEYS)
# Registry decks (#1204): <prefix>_Cards.csv and <prefix>_State_Cards.csv, if the bank has cards. A deck goes
# live with its exam (one `live` flag), so before launch it is a preview: built noindex, unlinked, out of the hubs.
for _x in REGISTRY_EXAMS:
    _bank = _x['prefix'] + '_Cards.csv'
    if not os.path.exists(os.path.join(DATA, _bank)): continue
    _lines = sorted({(r.get('Line') or '').strip() for r in csv.DictReader(open(os.path.join(DATA, _bank), encoding='utf-8-sig'))} - {''})
    if len(_lines) > 1: raise SystemExit(f'{_bank}: every card needs the same Line, found {_lines}')
    _cs = [dict(c, line=_x['name']) for c in flashcards.load_general(DATA, _bank, _lines)]  # the deck page heads it with the exam name
    _order = {v['name']: v['name'] for v in _x['functions'].values()}  # topics follow the exam's sections
    if _x.get('bank_section'):  # a shared deck (CDL #1348): each test keeps only the cards for its own test
        _sibs = {y['functions'][y['bank_section']]['name'] for y in REGISTRY_EXAMS if y['prefix'] == _x['prefix']}
        _cs = [c for c in _cs if c['topic'] in _order or c['topic'] not in _sibs]
    for c in _cs:
        if c['topic'] not in _order: raise SystemExit(f"{_bank}: card {c['id']} topic {c['topic']!r} must be one of the exam's sections {list(_order)}")
    FC_DECKS.append({'slug': _x['slug'], 'name': _x['name'], 'desc': _x['desc'], 'live': bool(_x['live']),
                     'cards': _cs, 'topics': flashcards.topics(_cs, names=_order), 'practice': _x['slug'], 'securities': False,
                     'registry': True, 'field': _x['field'], 'states': flashcards.load_state(DATA, _x['prefix'] + '_State_Cards.csv')})
FC_LIVE = [d for d in FC_DECKS if d['live'] and d['cards']]  # decks that are linked from nav, footer and hubs (issue #472)

def securities_pages(d):
    """Issue #438: the hub plus any function study pages (#437, `function_pages` in exams.json, F-key -> page),
    as (page, function key or None). Sitemap lastmod and resume routes read this so new pages wire in on their own."""
    return [(d['page'], None)] + [(pg, k) for k, pg in d.get('function_pages', {}).items()]
# Each coming_soon entry is [name, description, field]; the field groups it on the home and exams pages (issue #612).
COMING_SOON = [tuple(t[:2]) for t in _exams_json['coming_soon'] if t[0] not in {d['name'] for d in LIVE_SECURITIES}]
SOON_FIELD = {t[0]: (t[2] if len(t) > 2 else 'Other') for t in _exams_json['coming_soon']}
STATE_NAMES = load_json('state_names.json')
TOPIC_BLURB = {(b['line'], b['section']): b['text'] for b in load_json('topic_blurbs.json')}
FAQS = load_json('faqs.json')  # home, test page and state page FAQ text

# ---------------------------------------------------------------- load data
# Real estate exam definitions (#898): checked on every build so a bad edit fails early, even while hidden.
RE_DEFS = realestate.load_definitions()
RE_NAT, RE_ST, RE_DONE = [], {}, []  # national questions, state questions by code, states with a page (#918)
if RE_BUILD:
    RE_NAT = realestate.load_national(DATA)
    RE_ST = realestate.load_state(DATA, STATE_NAMES)
    RE_DONE = realestate.done_states(DATA, RE_DEFS, STATE_NAMES)
    _cs = flashcards.load_general(DATA, 'RE_Cards.csv', ['Real Estate'])
    FC_DECKS.append({'slug': 'real-estate', 'name': 'Real Estate', 'desc': 'Terms for the national portion of the entry-level real estate license exam.',
                     'live': True, 'cards': _cs, 'topics': flashcards.topics(_cs, ['Real Estate']), 'practice': 'real-estate',
                     'securities': False, 're': True, 'states': flashcards.load_state(DATA, 'RE_State_Cards.csv')})
    FC_LIVE = [d for d in FC_DECKS if d['live'] and d['cards']]
_FIELD_WORDS = ['insurance', 'securities'] + (['real estate'] if RE_NAT else []) + [
    f['name'].lower() for f in REGISTRY_FIELDS if any(x.get('live') and x.get('field') == f['slug'] for x in REGISTRY_EXAMS)]
_FIELD_WORDS = list(dict.fromkeys(_FIELD_WORDS))
# hub copy (#918); fields with a live registry exam join it (audit 2026-12-10: Transportation was left out)
FIELDS_TEXT = ', '.join(_FIELD_WORDS[:-1]) + ' and ' + _FIELD_WORDS[-1]
def fields_desc(fmt, fallback=None):
    """A meta description that names every field, or a shorter one once the list would push it past 160
    characters (search engines cut longer ones; test_seo_lengths). fmt holds {fields}; without a fallback the
    list becomes "every field". #1481, #1534."""
    d = fmt.format(fields=FIELDS_TEXT)
    return d if len(d) <= 160 else (fallback or fmt.format(fields='every field'))
def re_state_page(code): return f"real-estate/{slugify(STATE_NAMES[code])}.html"
def re_hidden(fd): return bool(fd.get('re')) and not REAL_ESTATE_LIVE  # RE deck and glossary stay noindex in a preview


def deck_field(x):
    """Issue #1137: the field slug of a flashcard deck, glossary or cheat sheet ('real-estate', 'securities' or
    'insurance'), so the hub pages can group by field in the registry's order."""
    if x.get('re'):
        return 'real-estate'
    if x.get('field'):
        return x['field']  # registry decks (#1204)
    return 'securities' if x.get('securities') else 'insurance'


def hub_by_field(items, field_of, render, grid='exams', tag='div'):
    """Issue #1137: hub pages grouped by field (registry order, content/fields.json), then by exam within it.
    Each field with items gets a heading with its icon; a field with nothing to show is left out."""
    out = ''
    for f in REGISTRY_FIELDS:
        mine = [x for x in items if field_of(x) == f['slug']]
        if mine:
            out += (f'<section class="block hub-field" id="field-{f["slug"]}" aria-labelledby="hub-{f["slug"]}">'
                    f'<h2 class="hub-field-h" id="hub-{f["slug"]}">{field_icon(f["icon"], 22)}{e(f["name"])}</h2>'
                    f'<{tag} class="{grid}">' + ''.join(render(x) for x in mine) + f'</{tag}></section>')
    return out
# Banks owned by registry exams (content/fields.json); never read as insurance rows.
_REGISTRY_BANKS = {x[k] for x in load_json('fields.json').get('exams', []) for k in ('bank', 'state_bank') if x.get(k)}
GEN, STATEQ, HIDDEN, SKIPPED = [], [], [], []
APPLICABILITY = json.load(open(os.path.join(DATA, 'state_applicability.json'), encoding='utf-8'))
STATE_ROWS = {}
for path in sorted(glob.glob(os.path.join(DATA, '*.csv'))):
    name = os.path.basename(path)
    if name in {d['bank'] for d in SECURITIES_DEFS}:
        continue  # sourced securities banks have their own definition and no state-law pages
    if name.endswith('_Cards.csv'):
        continue  # flashcard banks (#450) are not questions; the flashcard build reads them
    if name.startswith('RE_'):
        continue  # real estate banks (#898) are never read as insurance rows; the section stays hidden until launch #919
    if name in _REGISTRY_BANKS:
        continue  # shared-engine exam banks (content/fields.json, e.g. driver permit #1163) are read by fields.py
    if name in SKIP_FILES:
        SKIPPED.append(name); continue
    rows = list(csv.DictReader(open(path, encoding='utf-8-sig')))
    if not rows: continue
    cols = set(rows[0].keys())
    prefix = name.split('_')[0].upper()
    for r in rows:
        r = {k: (v or '').strip() for k, v in r.items()}
        if not r.get('ID') or r.get('Answer', '') not in ('A', 'B', 'C', 'D'): continue
        q = {'id': r['ID'], 'q': r['Question'], 'c': [r['Choice A'], r['Choice B'], r['Choice C'], r['Choice D']],
             'a': 'ABCD'.index(r['Answer']), 'e': r['Explanation']}
        if 'State' in cols:
            STATE_ROWS[r['ID']] = r
            if r.get('Source Type', '').lower().startswith('secondary'):
                HIDDEN.append(r['ID']); continue
            exam = next((x['slug'] for x in EXAM_DEFS if x['prefix'] == prefix), 'life-health')
            q.update({'st': r['State'].upper(), 'sec': r['Topic'], 'x': exam, 'src': r.get('Source', ''), 'url': r.get('Source URL', '')})
            q['lines'] = APPLICABILITY.get(r['ID'], {}).get('lines', [])
            STATEQ.append(q)
        elif 'Line' in cols:
            q.update({'line': r['Line'], 'sec': r['Section']})
            GEN.append(q)
validate_applicability(APPLICABILITY, STATE_ROWS, {x['prefix']: x['lines'] for x in EXAM_DEFS})
ids = [q['id'] for q in GEN + STATEQ]
# Performance optimization: use Counter (O(N)) instead of quadratic ids.count(i) across all IDs
dupes = sorted(i for i, cnt in collections.Counter(ids).items() if cnt > 1)
if dupes: raise SystemExit(f'Duplicate question IDs: {dupes[:10]}')

# State licensing facts and FAQs. data/state_facts.json is for the Life and Health exam; facts for
# another exam go in data/state_facts_<exam slug>.json (for example state_facts_property-casualty.json)
# with the same layout. Items whose status starts with "Secondary" are unverified and hidden, the same
# rule as the question banks. FACTS is keyed by (exam slug, state code).
FACTS, HIDDEN_FACTS = {}, []
for _fp in sorted(glob.glob(os.path.join(DATA, 'state_facts*.json'))):
    _fx = os.path.basename(_fp)[len('state_facts'):-len('.json')].lstrip('_-') or 'life-health'
    for code, st in json.load(open(_fp, encoding='utf-8'))['states'].items():
        keep = lambda items: [i for i in items if not i.get('status', '').lower().startswith('secondary')]
        HIDDEN_FACTS += [f"{code}: {i.get('label') or i.get('q')}" for i in st.get('facts', []) + st.get('faqs', [])
                         if i.get('status', '').lower().startswith('secondary')]
        try:
            if datetime.date.fromisoformat(st['verified']) > datetime.date.today():
                raise ValueError('date is in the future')
        except (KeyError, TypeError, ValueError) as ex:
            raise SystemExit(f"{os.path.basename(_fp)} {code}: missing or invalid 'verified' date (YYYY-MM-DD): {ex!r}")
        for i in st.get('facts', []) + st.get('faqs', []):
            if not i.get('url', '').startswith('https://'):
                raise SystemExit(f"{os.path.basename(_fp)} {code}: missing https source URL on {i.get('label') or i.get('q')}")
        FACTS[(_fx, code.upper())] = dict(st, facts=keep(st.get('facts', [])), faqs=keep(st.get('faqs', [])))

# #1760: the 51 how-to-get-licensed guides (#844) are merged into the state pages. Their extra sourced facts (how to
# apply, background check, renewal) join the Life and Health licensing facts, and every state page lists its facts
# in the order you do them. The old guide URLs 301 to the state page (see _redirects).
FACT_STEPS = [
    ['Pre-licensing education'],
    ['Exam provider', 'Exam fee', 'PSI convenience fee', 'Passing score', 'Exam length', 'Questions', 'Time limit', 'Exam format',
     'Exam scheduling', 'Exam timing', 'Where you test', 'Test day', 'Missed appointments', 'Retakes', 'After you pass',
     'Score valid for', 'Result valid for', 'Exam valid for'],
    ['Fingerprints', 'Background check', 'Background check fee', 'How to get fingerprinted'],
    ['License fee', 'License filing fee', 'Application fee', 'Application processing fee', 'Online application fees', 'How to apply',
     'Applying after the exam', 'Deadline'],
    ['License term', 'License term and renewal', 'License expiration', 'Continuing education', 'License renewal', 'How to renew',
     'License renewal fee', 'Renewal fee', 'Renewal requirement', 'Keeping the license active', 'Late renewal', 'Missed renewal'],
]
_FACT_RANK = {lb: i for i, lb in enumerate(lb for step in FACT_STEPS for lb in step)}
_APPLY_END = _FACT_RANK[FACT_STEPS[3][-1]] + 0.5  # a label not listed above sits with the application step, as in the guides
def in_step_order(facts): return sorted(facts, key=lambda f: _FACT_RANK.get(f['label'], _APPLY_END))
for code, _ex in json.load(open(os.path.join(DATA, 'state_license_guides.json'), encoding='utf-8'))['states'].items():
    _st = FACTS.get(('life-health', code))
    for f in _ex['extra'] if _st else []:
        if not f.get('url', '').startswith('https://') or not f.get('source'):
            raise SystemExit(f"state_license_guides.json {code}: {f['label']} needs a source and an https URL")
        if any(o['label'] == f['label'] for o in _st['facts']):
            raise SystemExit(f"state_license_guides.json {code}: '{f['label']}' is already in state_facts.json; merge the two or use another label")
        if not f.get('status', '').lower().startswith('secondary'): _st['facts'].append(f)

# The state page FAQ "How much of the exam is state law?" uses the state's own numbers when the
# licensing facts give an exact split (issue #133); otherwise the generic line.
def state_law_share(x_slug, code, nm):
    st = FACTS.get((x_slug, code))
    if st:
        for f in st.get('facts', []):
            if f.get('label') == 'Exam length':
                v = f.get('value', '')
                m = re.search(r'\(\s*(\d+)\s+general\s*,\s*(\d+)\s+[\w ]*?law\s*\)', v, re.I)
                if m:
                    total, state_n = int(m.group(1)) + int(m.group(2)), int(m.group(2))
                    pct = round(100 * state_n / total)
                    return (f"About {pct} percent: {state_n} of the {total} scored questions cover {nm} law. "
                            f"Check the {nm} candidate handbook from your testing provider for the exact content outline.")
                m = re.search(r'(\d+)-minute general section plus a (\d+)-minute (\w+) section', v, re.I)
                if m:
                    gen, state_m = int(m.group(1)), int(m.group(2))
                    pct = round(100 * state_m / (gen + state_m))
                    return (f"About {pct} percent of exam time: a {state_m}-minute {nm} section alongside the {gen}-minute general section. "
                            f"Check the {nm} candidate handbook from your testing provider for the exact content outline.")
    return (f"State law is usually around 20 to 30 percent of a state's producer exam. "
            f"Check the {nm} candidate handbook from your testing provider for the exact content outline.")

# Derive seconds per question only from a verified Exam length fact that names the
# matching license scope. A combined exam's allowance does not describe a single line.
_WORDS = {'one': 1, 'two': 2, 'three': 3, 'four': 4}
def exam_pace(text):
    t = text.lower().replace(',', '')
    m = re.search(r'(\d+)\s+(?:scored\s+|total\s+|multiple-choice\s+|exam\s+)?(?:questions|items)', t)
    if not m: m = re.search(r'(\d+)\s+(?:scored\s+)?plus\s+\d+\s+(?:unscored|pretest)', t)
    if not m: return None
    q = int(m.group(1))
    extra = re.search(r'(?:plus|and)\s+(\d+)\s+(?:unscored|pretest|non-scored|experimental)', t[m.end():m.end() + 120])
    if not extra and 'plus' in m.group(0):
        extra = re.search(r'plus\s+(\d+)\s+(?:unscored|pretest)', m.group(0))
    if extra: q += int(extra.group(1))
    rest = t[m.start():]
    h = re.search(r'(\d+(?:\.\d+)?|one|two|three|four)\s*-?\s*(?:hours?|hrs?)(?:\s*(?:and\s*)?(\d+)\s*min)?', rest)
    mn = re.search(r'(\d+)\s*min', rest)
    if h and (not mn or h.start() <= mn.start()):
        v = h.group(1); secs = float(_WORDS.get(v, v)) * 3600 + (int(h.group(2)) * 60 if h.group(2) else 0)
    elif mn: secs = int(mn.group(1)) * 60
    else: return None
    pace = round(secs / q)
    return pace if 30 <= pace <= 180 else None

def exam_paces(text, lines):
    found = {}
    for piece in re.split(r'\.\s+(?=[A-Z])|,\s+or\s+(?=\d)', text):
        t = piece.lower()
        if re.search(r'\bsections?\b|\bgeneral\s*\+|scored\s*\+', t): continue  # part of an exam, not the whole
        pace = exam_pace(piece)
        if not pace: continue
        if 'combined' in t:
            scopes = ['combined']
        else:
            a, b = lines
            has_a = a.lower() in t
            has_b = b.lower() in t or (b == 'Health' and ('accident' in t or 'disability' in t))
            if has_a and has_b:
                separate = (' or ' in t and ('alone' in t or 'only' in t)) or 'separate' in t or re.search(r'\beach\b', t)
                scopes = lines if separate else ['combined']
            elif has_a or has_b:
                scopes = [a if has_a else b]
            else:
                scopes = ['combined']  # No line named: each facts file is one exam family, so this is the whole exam (issue #390).
        for scope in scopes:
            if scope in found and found[scope] != pace: found[scope] = None
            elif scope not in found: found[scope] = pace
    return {scope: pace for scope, pace in found.items() if pace}

def exam_format_pace(text):
    # "general section (50 scored + 5 pretest questions) and a state section (18 scored + 4 pretest questions),
    # with 1 hour 45 minutes per exam": every question in both sections shares the one per-exam time limit.
    t = text.lower().replace(',', '')
    parts = re.findall(r'(\d+)\s+scored\s*\+\s*(\d+)\s+pretest', t)
    m = re.search(r'(?:(\d+)\s*hours?)?\s*(?:and\s*)?(?:(\d+)\s*min\w*)?\s+per\s+exam', t)
    if len(parts) != 2 or not m or not (m.group(1) or m.group(2)): return None
    secs = int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60
    pace = round(secs / sum(int(a) + int(b) for a, b in parts))
    return pace if 30 <= pace <= 180 else None

PACE = {}
for (slug, code), st in FACTS.items():
    lines = next(x['lines'] for x in EXAM_DEFS if x['slug'] == slug)
    for fact in st['facts']:
        if fact.get('label') == 'Exam length':
            for scope, pace in exam_paces(fact['value'], lines).items():
                PACE[(slug, code, scope)] = pace
    # Many states keep their timing in the Exam format fact instead (issue #390). Exam length wins when both exist.
    for fact in st['facts']:
        if fact.get('label') == 'Exam format':
            found = exam_paces(fact['value'], lines)
            tn = exam_format_pace(fact['value'])
            if tn: found.update({ln: tn for ln in lines})
            for scope, pace in found.items():
                PACE.setdefault((slug, code, scope), pace)

def pace_attr(x):
    by_state = {code: {scope: pace for (slug, c, scope), pace in PACE.items() if slug == x['slug'] and c == code}
                for code in x['states']}
    return f' data-paces="{e(json.dumps(by_state, separators=(",", ":")))}"'

# The quiz results screen shows an official passing score only when a state's "Passing score" fact states
# exactly one plain percentage (issue #233). Scaled scores, bare numbers, raw question counts and per-exam
# splits return None, and the quiz then shows a neutral score instead of guessing.
def official_pass_pct(text):
    t = (text or '').strip()
    pcts = re.findall(r'(\d{1,3}(?:\.\d+)?)\s*(?:percent|%)', t, re.I)
    if len(pcts) != 1 or not re.match(r'\d{1,3}(?:\.\d+)?\s*(?:percent|%)', t, re.I):
        return None
    if re.search(r'scaled|alone|only', t, re.I):
        return None
    v = float(pcts[0])
    return int(v) if v == int(v) and 50 <= v <= 95 else None
# keyed like FACTS: (exam slug, state code) -> (percent, source name, source URL); a fact is already
# license-specific because each exam has its own state facts file.
PASS = {}
for _k, _st in FACTS.items():
    for _f in _st['facts']:
        if _f.get('label') == 'Passing score':
            _p = official_pass_pct(_f.get('value', ''))
            if _p: PASS[_k] = (_p, _f.get('source', ''), _f.get('url', ''))

def pass_map_attr(x):
    # All entry routes receive the same verified, exam-family-specific facts.
    # Scope comparison remains a separate decision in the quiz results.
    by_state = {code: {'pct': PASS[(x['slug'], code)][0],
                       'src': PASS[(x['slug'], code)][1],
                       'url': PASS[(x['slug'], code)][2]}
                for code in x['states'] if (x['slug'], code) in PASS}
    return f' data-passes="{e(json.dumps(by_state, separators=(",", ":")))}"'

LINES = []
for q in GEN:
    if q['line'] not in LINES: LINES.append(q['line'])

# exams that have data; any Line not in a definition gets its own exam
EXAMS = []
for d in EXAM_DEFS:
    present = [l for l in d['lines'] if l in LINES]
    if present: EXAMS.append(dict(d, lines=present, all_lines=d['lines']))
for l in LINES:
    if not any(l in x['lines'] for x in EXAMS):
        s = slugify(l)
        EXAMS.append({'slug': s, 'name': l, 'prefix': '', 'lines': [l], 'all_lines': [l], 'desc': f'{l} producer exam.', 'line_pages': {},
                      'state_areas': 'licensing and continuing education and other state rules'})
for x in EXAMS:
    x['page'] = f"{x['slug']}-practice-test.html"
    x['n'] = sum(q['line'] in x['lines'] for q in GEN)
    x['states'] = sorted({q['st'] for q in STATEQ if q['x'] == x['slug']}, key=lambda c: STATE_NAMES.get(c, c))
    x['lp'] = {}
    if len(x['lines']) > 1:
        for l in x['lines']:
            slug, title, desc = x['line_pages'].get(l, (f'{slugify(l)}-insurance-practice-test', f'{l} Insurance', f'{l} producer exam.'))
            x['lp'][l] = {'page': slug + '.html', 'title': title, 'desc': desc, 'n': sum(q['line'] == l for q in GEN)}

TOPICS = []
for q in GEN:
    k = (q['line'], q['sec'])
    t = next((t for t in TOPICS if t['key'] == k), None)
    if not t:
        t = {'key': k, 'line': k[0], 'sec': k[1], 'slug': f'{slugify(k[0])}-{slugify(k[1])}'.replace('-and-', '-'), 'n': 0}
        TOPICS.append(t)
    t['n'] += 1

STATES = []  # one entry per (exam, state)
for x in EXAMS:
    for c in x['states']:
        nm = STATE_NAMES.get(c, c)
        qs = [q for q in STATEQ if q['st'] == c and q['x'] == x['slug']]
        STATES.append({'code': c, 'name': nm, 'exam': x, 'qs': qs, 'n': len(qs),
                       'page': f"states/{slugify(nm)}-{slugify(x['name'])}-practice-exam.html"})
STATE_PAGE = {(s['exam']['slug'], s['code']): s for s in STATES}

# Coverage wording follows the data: an exam with every jurisdiction says so, one still filling in
# says "N states so far", and the "not listed / more coming" notes show only while something is missing.
JURISDICTIONS = [c for c in STATE_NAMES if c != 'PR']  # 50 states plus DC
def complete(x): return set(JURISDICTIONS) <= set(x['states'])
def states_n(n): return 'all 50 states plus DC' if n == len(JURISDICTIONS) else plural(n, 'state')  # #1828: never "51 states"
def states_phrase(x): return states_n(len(x['states']))
ALL_LISTED = set(JURISDICTIONS) <= {s['code'] for s in STATES}  # every state has at least one exam's state law
INCOMPLETE = [x for x in EXAMS if not complete(x)]
N_GEN, N_STATE = len(GEN), len(STATEQ)

# ---------------------------------------------------------------- layout
FONTS = ('<link rel="preload" href="/assets/fonts/lexend-400.woff2" as="font" type="font/woff2" crossorigin>'
         '<link rel="preload" href="/assets/fonts/bricolage-grotesque-800.woff2" as="font" type="font/woff2" crossorigin>'
         # 700 weights too (#965): every page uses them, and a late swap shifts the page.
         '<link rel="preload" href="/assets/fonts/bricolage-grotesque-700.woff2" as="font" type="font/woff2" crossorigin>'
         '<link rel="preload" href="/assets/fonts/lexend-700.woff2" as="font" type="font/woff2" crossorigin>')
FAVICON = ('<link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">'
           '<link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest">')
MARK = ('<svg class="mark" width="32" height="32" viewBox="0 0 64 64" aria-hidden="true"><circle class="bg" cx="32" cy="32" r="30" fill="#1d2b6b"/>'
        '<circle cx="32" cy="32" r="25" fill="none" stroke="#ffe14d" stroke-width="1.6"/>'
        '<path d="M19.5 33l8.5 8.5 16.5-17.5" stroke="#ffe14d" stroke-width="6.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>')
COST = load_json('license_costs.json')  # license cost calculator (#1754): checked amounts and its launch switch
COST_PAGE = 'license-cost.html'
def cost_link(p, x, code, facts):
    """Link from a state page to the calculator, opened on that state. A # address, not ?, so search engines see one page."""
    if not COST['live'] or x['slug'] not in COST['amounts']: return ''
    r, nm = license_cost.state(facts, COST['amounts'][x['slug']].get(code)), STATE_NAMES[code]
    a = f'<a href="{p}{COST_PAGE}#exam={x["slug"]}&amp;state={code}">'
    if r['uncounted']: return f'<p class="cost-link">{a}See what a {e(x["name"].lower())} license costs in {e(nm)}, fee by fee</a></p>'
    lo, hi = license_cost.money(r['lo']), license_cost.money(r['hi'])
    tot = f'come to <strong>{lo}</strong>' if lo == hi else f'come to between <strong>{lo} and {hi}</strong>'
    return (f'<p class="cost-link">In {e(nm)}, the exam, license and any fingerprint fees for a {e(x["name"].lower())} license {tot} '
            f'if you get both lines and pass on the first try. {a}See each cost and its source</a></p>')
def study_nav():
    # built at page time: CHEAT_SHEETS is filled further down the file
    return ([('topics.html', 'Study topics'), ('study-plan.html', 'Study plan')] +
            ([('flashcards/index.html', 'Flashcards'), ('glossary/index.html', 'Glossary')] if FC_LIVE else []) +
            ([('cheat-sheets/index.html', 'Cheat sheets')] if CHEAT_SHEETS else []) +
            ([('guides/index.html', 'Guides'), (LICENSED_PAGE, 'Get licensed'),
              (RETAKE_PAGE, 'Retake rules'), (PASS_RATES_PAGE, 'Pass rates')] if GUIDES_LIVE else []) +
            ([(COST_PAGE, 'License costs')] if COST['live'] else []))
MAIN = EXAMS[0]

def bw_credit(p, big=False, on_dark=False):
    if os.path.exists(os.path.join(SRC, BW_LOGO)):
        h = 84 if big else 22
        img = lambda f: f'<img src="{p}assets/{f}" alt="Blackwater Digital Solutions" width="{round(h*5.2)}" height="{h}" style="height:{h}px;width:auto;vertical-align:middle">'
        if on_dark: return img(BW_LOGO_DARK)
        return f'<span class="theme-logo"><span class="for-light">{img(BW_LOGO)}</span><span class="for-dark">{img(BW_LOGO_DARK)}</span></span>'
    return '<strong>Blackwater Digital Solutions</strong>'

def _quiz_scripts(body, p):
    """Question-data <script> tags for a page (issue #145). The bank is split at build time:
    q-meta.js (states + topic URLs), q-<exam>.js (general bank), q-topic-<slug>.js (one topic), q-state-<CODE>.js (state law).
    Every file appends to window.QUESTIONS, so quiz.js reads it unchanged. Pages with a fixed
    state get that state's file; the exam test pages load state files on demand in quiz.js.
    The home page inlines its sample questions (one per field, issue #612) and loads no question files."""
    sids = re.findall(r'data-sample="([^"]+)"', body)
    if sids and 'data-quiz' not in body:
        bank = {q['id']: dict(q, tag=f"{q['line']} / {q['sec']}") for q in GEN}
        for d in LIVE_SECURITIES:
            bank.update({q['id']: dict(q, tag=f"{d['name']} / {d['functions'][q['sec']]['name']}") for q in d['qs']})
        bank.update({q['id']: dict(q, tag=f"Real estate / {q['sec']}") for q in RE_NAT})
        for x in REGISTRY_EXAMS:
            if x['live']:
                bank.update({q['id']: dict(q, tag=f"{x['name']} / {x['functions'][q['sec']]['name']}") for q in x['qs']
                             if q['id'] not in bank})
        # src/url ride along only when the row has an https source, so the sample shows it like the quiz (#1627)
        sq = {i: {k: bank[i][k] for k in ('id', 'q', 'c', 'a', 'e', 'tag', 'src', 'url')
                  if k in bank[i] and (k not in ('src', 'url') or bank[i].get('url', '').startswith('https://'))}
              for i in sids if i in bank}
        if sq:
            return '<script>window.SAMPLE_QUESTIONS=' + json.dumps(sq, ensure_ascii=True).replace('</', '<\\/') + ';</script>\n'
        return ''
    m = re.search(r'data-exam="([^"]+)"', body)
    if not m:
        return ''
    mf = re.search(r'data-re-files="([a-z0-9.,-]+)"', body)  # real estate state pages (#918): shared national file + the state's file
    if 'data-re' in body:
        files = mf.group(1).split(',') if mf else [f'q-{m.group(1)}.js']
        return (f'<script defer src="{p}assets/q-meta.js"></script>\n' +
                ''.join(f'<script defer src="{p}assets/{f}"></script>\n' for f in files) +
                f'<script defer src="{p}assets/re-vendor.js"></script>\n')
    mfiles = re.search(r'data-files="([a-z0-9.,-]+)"', body)  # shared exam pages (#1132): the files they name
    if mfiles:
        return (f'<script defer src="{p}assets/q-meta.js"></script>\n' +
                ''.join(f'<script defer src="{p}assets/{f}"></script>\n' for f in mfiles.group(1).split(',')) +
                '')
    # Topic pages (data-topic) load only that topic's questions (issue #302); quiz.js fetches the
    # whole-exam file on demand if a saved run needs questions from other topics.
    mt = re.search(r'data-topic="([a-z0-9-]+)"', body)
    ms = re.search(r'data-state="([A-Z]{2})"', body)
    # State pages (issue #402) load a small ID index of the general bank; quiz.js fetches the full
    # q-<exam>.js only when a test starts or a saved run needs it.
    data_file = (f'q-topic-{mt.group(1)}.js' if mt else
                 f'q-{m.group(1)}-index.js' if ms and m.group(1) in GEN_INDEX_EXAMS else f'q-{m.group(1)}.js')
    tags = (f'<script defer src="{p}assets/q-meta.js"></script>\n'
            f'<script defer src="{p}assets/{data_file}"></script>\n')
    if ms:
        tags += f'<script defer src="{p}assets/q-state-{ms.group(1)}.js"></script>\n'
    return tags


_STATE_SLUGS = sorted(((slugify(n), c) for c, n in STATE_NAMES.items()), key=lambda t: -len(t[0]))
def page_state(path):
    """Issue #1133: the state a page is about, or ''. State exam pages (states/texas-...), real estate
    state pages (real-estate/texas.html)."""
    for sl, c in _STATE_SLUGS:
        if (path.startswith(f'states/{sl}-') or path == f'real-estate/{sl}.html'):
            return c
    return ''


# Issue #1760 (phase 3, step 3): thin templated families stay live and linked for visitors but leave Google's index.
# GA4 (Oct 23-Dec 22, 2026) showed real entrances on a few pages, so those are exempt: the flashcards hub and the decks
# with 3+ landing sessions, the career paths hub and the mortgage loan originator path. Undo a family by deleting its rule.
THIN_KEEP_INDEXED = {'flashcards/index.html', 'paths/index.html', 'paths/mortgage-loan-originator.html'} | {
    f'flashcards/{s}.html' for s in ('property-casualty', 'life-health', 'series-66', 'series-63', 'series-7', 'series-6', 'sie')}
THIN_NOINDEX = [
    ('flashcard decks', lambda u: u.startswith('flashcards/') and u.endswith('.html')),
    ('CDL, NMLS and PTCB state requirements', lambda u: u.startswith('states/') and u.endswith('-requirements.html')),
    ('career paths', lambda u: u.startswith('paths/')),
]
def thin_family(u):
    return None if u in THIN_KEEP_INDEXED else next((n for n, rule in THIN_NOINDEX if rule(u)), None)


def page(path, title, desc, body, active='', schema=None, noindex=False):
    p = '../' * path.count('/')
    # Issue #970: drop the site name from any title it would push past what search results show in full.
    if len(title) > TITLE_MAX and title.endswith(' | Pass the License'): title = title[:-len(' | Pass the License')]
    if len(desc) > DESC_MAX:  # keep the whole sentences that fit; scripts/test_seo_lengths.py fails on anything still over
        _head = desc[:DESC_MAX + 1]
        if '. ' in _head and len(_head.rsplit('. ', 1)[0]) >= 99: desc = _head.rsplit('. ', 1)[0] + '.'
    # Issue #306: state pages share a picture of their own (site/src/og/<page name>.png, made by
    # scripts/make_og_images.py and committed); every other page, or a state page without one, uses og-image.png.
    # Issue #1074: real estate state pages and guides get their own too (named like flashcards, e.g. guides-<slug>.png).
    og_name = posixpath.basename(path)[:-5] + '.png'
    if path.startswith(OG_PREFIXED): og_name = path.replace('/', '-')[:-5] + '.png'  # issue #472
    og_image = (f'{SITE}/assets/og/{og_name}' if path.startswith(('states/',) + OG_PREFIXED) and og_name in OG_FILES
                else f'{SITE}/assets/og-image.png')
    canon = SITE + '/' + ('' if path == 'index.html' else path[:-10] if path.endswith('/index.html') else path[:-5])
    def nav_link(h, t):
        return f'<a href="{p}{h}"' + (' aria-current="page"' if h == active or h == path else '') + f'>{t}</a>'
    # Issue #1414: Exams, Career paths, Study tools, Guides (plus the state button); States lives in the footer.
    _sn = [(h, t) for h, t in study_nav() if h != 'guides/index.html']
    guides_current = path.startswith('guides/') and path != LICENSED_PAGE
    study_current = (active in dict(_sn) or path in (RETAKE_PAGE, PASS_RATES_PAGE) or path == LICENSED_PAGE
                     or path.startswith(('flashcards/', 'glossary/', 'cheat-sheets/')))
    nav = nav_link('exams.html', 'Exams') + (nav_link(PATHS_INDEX, 'Career paths') if PATHS else '')
    nav += ('<details class="nav-group study-nav"><summary' + (' class="section-current"' if study_current else '') +
            '>Study tools</summary><div class="nav-panel">' + ''.join(nav_link(h, t) for h, t in _sn) + '</div></details>')
    if GUIDES_LIVE:
        nav += f'<a href="{p}guides/index.html"' + (' aria-current="page"' if path == 'guides/index.html' else
                                                     ' class="section-current"' if guides_current else '') + '>Guides</a>'
    # "Back to practice" shows only for a returning visitor with a test to go back to (theme.js fills it in, #1414);
    # new visitors start from the homepage exam directory or Exams.
    nav += f'<a class="cta" href="{p}index.html#start" hidden>Back to practice</a>'
    ld = ''.join(f'<script type="application/ld+json">{json.dumps(s, ensure_ascii=True)}</script>' for s in (schema or []))
    # Issue #1418: a shorter footer. Exams link to each field's page (which lists its exams) instead of every exam,
    # state and topic page; Study matches the header's Study tools menu plus Guides.
    col_exams = ''.join(f'<a href="{p}{FIELD_PAGES[f["slug"]]}">{e(f["name"])}</a>' for f in FIELDS if f['slug'] in FIELD_PAGES)
    col_exams += f'<a href="{p}exams.html">All exams</a><a href="{p}states.html">Exams by state</a>'
    col_study = ''.join(f'<a href="{p}{h}">{e(t)}</a>' for h, t in study_nav())
    if RESOURCES_LIVE: col_study += f'<a href="{p}resources.html">Recommended courses</a>'
    qjs = _quiz_scripts(body, p) if ('data-quiz' in body or 'data-sample' in body) else ''
    if 'data-quiz' in body or 'data-ngn-sim' in body:  # share your score on the results screen (#1747)
        qjs += f'<script defer src="{p}assets/share.js"></script>\n'
    if 'data-progress' in body:  # Your progress / weak spots (#1132, #1138): before quiz.js so ?topic= reaches the quiz
        qjs += f'<script defer src="{p}assets/progress.js"></script>\n'
    if 'data-study-layout' in body:
        qjs += f'<script defer src="{p}assets/study-layout.js"></script>\n'
    if 'data-planner' in body:  # study plan generator (issue #848); the plan data loads from the page itself
        qjs += f'<script defer src="{p}assets/plan-data.js"></script>\n<script defer src="{p}assets/planner.js"></script>\n'
    if 'data-license-cost' in body:  # license cost calculator (#1754)
        qjs += f'<script defer src="{p}assets/license-cost-data.js"></script>\n<script defer src="{p}assets/license-cost.js"></script>\n'
    if 'data-states-page' in body:  # state picker on /states (issue #1791)
        qjs += f'<script defer src="{p}assets/states.js"></script>\n'
    if 'data-guides-hub' in body:  # guides hub track toggle (issue #1064)
        qjs += f'<script defer src="{p}assets/guides-hub.js"></script>\n'
    if 'data-glossary' in body:  # search, exam filter and the A-Z / By topic switch (issue #467)
        qjs += f'<script defer src="{p}assets/glossary.js"></script>\n'
    if 'data-ngn' in body:  # NCLEX item screens (#1565): legal notices (#1571), the scoring library, then the renderer
        qjs += (f'<script defer src="{p}assets/ngn-legal.js"></script>\n'
                f'<script defer src="{p}assets/ngn-score.js"></script>\n<script defer src="{p}assets/ngn-render.js"></script>\n')
        if 'data-ngn-case' in body or 'data-ngn-sim' in body:  # case study player (#1568)
            qjs += f'<script defer src="{p}assets/ngn-case.js"></script>\n'
        if 'data-ngn-sim' in body:  # practice exam and topic quizzes (#1569), after the exam's bank (#1604)
            _src = re.search(r'data-ngn-src="([a-z0-9-]+\.js)"', body)
            if _src: qjs += f'<script defer src="{p}assets/{_src.group(1)}"></script>\n'
            qjs += f'<script defer src="{p}assets/ngn-sim.js"></script>\n'
    if 'data-flashcards' in body:  # study tool (issue #466); its card data loads from the tool itself
        qjs += f'<script defer src="{p}assets/flashcards.js"></script>\n'
    if 'data-quiz' in body:  # flashcard terms in explanations and a flashcards line on the results (issue #468), live exams only
        _m = re.search(r'data-deck="([^"]+)"', body) or re.search(r'data-exam="([^"]+)"', body)  # data-deck: real estate state pages (#918)
        _fd = next((d for d in FC_DECKS if _m and d['slug'] == _m.group(1) and d['cards'] and (d['live'] or (noindex and d.get('registry')))), None)  # preview #1204
        if _fd:
            _cfg = {'deck': _fd['slug'], 'src': f"/assets/q-fc-{_fd['slug']}.js", 'study': f"/flashcards/{_fd['slug']}"}
            qjs += f'<script>window.PTL_TERMS_CFG={json.dumps(_cfg)};</script>\n<script defer src="{p}assets/termlinks.js"></script>\n'
    if 'data-quiz' in body:  # results-screen ad unit, filled when results open (issue #1117)
        qjs += f'<script>window.PTL_AD={json.dumps({"client": ADSENSE_CLIENT, "slot": ADSENSE_UNIT})};</script>\n'
    # Quiet results-screen link (issue #211). #1624: only on exams that guide is about (insurance, securities);
    # CDL, NMLS, PTCB and the rest have no score-report guide, so they show no link.
    _xm = re.search(r'data-exam="([^"]+)"', body) if 'data-quiz' in body else None
    _gf = None if not _xm else (GUIDE_FAILED if _xm.group(1) in {d['slug'] for d in EXAM_DEFS} else
                                GUIDE_FAILED_SEC if _xm.group(1) in {d['slug'] for d in SECURITIES_DEFS} else None)
    if _gf and guide_page(_gf):
        qjs += f'<script>window.PTL_GUIDE_FAILED="/guides/{_gf}";</script>\n'
    body = fill_ad_slots(place_ad_slots(body, path))
    pst = page_state(path)  # issue #1133: a state's page remembers that state for the visitor
    return template('page.html', title=e(title), desc=e(desc), body_attr=f' data-page-state="{pst}"' if pst else '',
                    robots_or_canonical='<meta name="robots" content="noindex">' if noindex or thin_family(path) else f'<link rel="canonical" href="{canon}">',
                    canon=canon, SITE=SITE, FAVICON=FAVICON, FONTS=FONTS, p=p, ld=ld, ADSENSE_SCRIPT=ADSENSE_SCRIPT,
                    CONSENT_HEAD=CONSENT_HEAD, GA_SCRIPT=GA_SCRIPT, POSTHOG_SCRIPT=POSTHOG_SCRIPT, MARK=MARK, nav=nav, og_image=og_image, body=body, col_exams=col_exams, col_study=col_study,
                    year=TODAY.year,
                    bw_credit_footer='Blackwater Digital Solutions', qjs=qjs,
                    EMAIL_ENDPOINT=EMAIL_ENDPOINT, FEEDBACK_ENDPOINT=FEEDBACK_ENDPOINT,
                    ATTEMPTS_FLAG='window.PTL_ATTEMPTS=1;' if ATTEMPTS_SINCE else '')

GUIDE_AUTHOR = load_json('guides/author.json')  # one author record for guides, Home and About

def _avatar(p, size):
    a = GUIDE_AUTHOR
    if os.path.exists(os.path.join(SRC, 'img', a['headshot'])):
        return f'<img class="avatar" src="{p}assets/{a["headshot"]}" alt="{e(a["name"])}" width="{size}" height="{size}">'
    initials = ''.join(w[0] for w in a['name'].replace('.', '').split() if len(w) > 1)[:2]
    return f'<span class="avatar" style="width:{size}px;height:{size}px" aria-hidden="true">{initials}</span>'

def author_box(p, size, label, text, link='', cred=None):
    """Issue #304: photo, name, a credential line and a short line. Empty until AUTHOR_LIVE.
    Issue #1130: cred is a key in author.json 'credentials' ('insurance', 'securities', 'both'); None shows the name only."""
    if not AUTHOR_LIVE:
        return ''
    a = guide_format.author_for(GUIDE_AUTHOR, cred)
    more = f' <a href="{p}{link}">More about {e(a["name"].split()[0])}</a>' if link else ''
    line = f'<p class="cred">{e(a["line"])}</p>' if a['line'] else ''
    return (f'<div class="trust"{" id=\"author\"" if not link else ""}>{_avatar(p, size)}<div><p class="lbl">{e(label)}</p>'
            f'<p class="author-name">{e(a["name"])}</p>{line}<p>{e(text)}{more}</p></div></div>')

def crumbs(p, items):
    out = [f'<a href="{p}index.html">Home</a>']
    for href, label in items:
        out.append(f'<a href="{p}{href}">{e(label)}</a>' if href else e(label))
    return '<div class="crumbs">' + ' / '.join(out) + '</div>'

def crumb_schema(items):
    lst = [{'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': SITE + '/'}]
    for i, (href, label) in enumerate(items, 2):
        lst.append({'@type': 'ListItem', 'position': i, 'name': label, 'item': SITE + '/' + re.sub(r'(^|/)index$', r'\1', href.split('#')[0][:-5])})
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': lst}

def faq_html(faqs):
    # Each FAQ is (question, answer) or (question, answer, source name, source URL).
    out = ''
    for f in faqs:
        cite = (f'<span class="cite">Source: <a href="{e(f[3])}" target="_blank" rel="nofollow noopener">{e(f[2])}</a></span>'
                if len(f) > 3 and f[3] else '')
        out += f'<details class="faq"><summary>{e(f[0])}</summary><p>{e(f[1])}{cite}</p></details>'
    return out

def faq_schema(faqs):
    return {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': f[0], 'acceptedAnswer': {'@type': 'Answer', 'text': f[1]}} for f in faqs]}

def topic_grid(p, x, h='h3'):
    """One exam's topics, grouped by Line. A Line the exam is defined with but that has no questions yet
    (for example Casualty before its bank is published) shows as coming soon."""
    out = ''
    for line in x['all_lines']:
        ts = [t for t in TOPICS if t['line'] == line]
        if ts:
            out += f'<div class="tgroup" id="{slugify(line)}"><{h}>{e(line)}</{h}><div class="tlist">'
            out += ''.join(f'<a href="{p}topics/{t["slug"]}.html">{e(t["sec"])}<span>{plural(t["n"], "question")}</span></a>' for t in ts)
            out += '</div></div>'
        else:
            out += (f'<div class="tgroup" id="{slugify(line)}"><{h}>{e(line)} <span class="pill soon">Coming soon</span></{h}>'
                    f'<p class="note">{e(line)} topics are being written now.</p></div>')
    return out

def exam_jump(exams, label='Jump to an exam'):
    """Jump links to the per-exam sections on the same page (ids are the exam slugs)."""
    if len(exams) < 2: return ''
    return f'<nav class="jump" aria-label="{e(label)}">' + ''.join(f'<a href="#{x["slug"]}">{e(x["name"])}</a>' for x in exams) + '</nav>'

def state_soon(p, x, nm=''):
    """Shown where an exam has no state law questions yet."""
    where = f'{e(nm)} ' if nm else ''
    return (f'<div class="soon-box"><span class="pill soon">Coming soon</span>'
            f'<p>{where}{e(x["name"])} state law questions are being written now. Until they are ready, the '
            f'<a href="{p}{x["page"]}">general {e(x["name"].lower())} practice test</a> covers what every state\'s exam has in common.</p></div>')

def state_law(p, x, az=True):
    """State picker for one exam, or the coming-soon note when it has no state questions yet."""
    return state_quick(p, x, az) if x['states'] else state_soon(p, x)

POPULAR = ['CA', 'TX', 'FL', 'NY', 'PA', 'IL', 'OH', 'GA']  # largest states first

def state_quick(p, exam=None, az=True):
    """Compact picker (test and topic pages): big-state cards, then one-tap A-Z state buttons.
    az=False (home) keeps only the big-state cards and a link to the full list, to keep the page short."""
    ss = sorted([s for s in STATES if not exam or s['exam'] is exam], key=lambda s: s['name'])
    by_code = {s['code']: s for s in ss}
    pop = [by_code[c] for c in POPULAR if c in by_code]
    cards = ''.join(f'<a href="{p}{s["page"]}"><b>{e(s["name"])}</b><span>{plural(s["n"], "state question")}</span></a>' for s in pop)
    btns = ''.join(f'<a href="{p}{s["page"]}" title="{e(s["name"])}" aria-label="{e(s["name"])} practice exam">{s["code"]}</a>' for s in ss)
    if not az:
        label = 'all 50 states plus DC' if exam and complete(exam) else f'all {plural(len(ss), "state")}'
        return (f'<div class="spop">{cards}</div>'
                f'<p class="note"><a href="{p}states.html">See {label}</a></p>')
    return (f'<div class="spop">{cards}</div>'
            f'<p class="az-label">{"All 50 states plus DC" if exam and complete(exam) else plural(len(ss), "state")}, A-Z</p><div class="az">{btns}</div>'
            f'<p class="note"><a href="{p}states.html">See every state with question counts</a></p>')

HOME_STATE_CHIPS = 5  # big states shown per exam on the home page; the rest are one click away
def home_state_strip(p=''):
    """Issue #1056: compact state links for the home page. One short row per insurance exam (the big states as
    small text chips plus a link to every state) instead of a grid of 16 cards, so state law does not outweigh
    the securities exams. The full pickers stay on the exam, test and States pages."""
    rows = ''
    for x in EXAMS:
        ss = {s['code']: s for s in STATES if s['exam'] is x}
        if not ss:
            rows += f'<div class="hstate"><b>{e(x["name"])}</b><span class="muted">State law questions coming soon.</span></div>'
            continue
        chips = ''.join(f'<a href="{p}{ss[c]["page"]}">{e(ss[c]["name"])}</a>' for c in POPULAR[:HOME_STATE_CHIPS] if c in ss)
        label = 'All 50 states plus DC' if complete(x) else f'All {plural(len(ss), "state")}'
        rows += (f'<div class="hstate"><b>{e(x["name"])}</b><div class="hstate-links">{chips}'
                 f'<a class="hstate-all" href="{p}states.html">{label}</a></div></div>')
    return f'<div class="hstates">{rows}</div>'

# ---------------------------------------------------------------- exam fields (issue #612)
# Every exam, grouped by field (Insurance, Securities, and any field added later) for the home page
# hero picker, the home page exam cards and the exams page. Insurance exams have a state step;
# securities exams are national and go straight to their practice test. Coming-soon exams take their
# field from the third item of their exams.json `coming_soon` entry.
def _coverage(x):
    if complete(x): return f"{plural(x['n'], 'question')}, state law for all 50 states plus DC"
    return (f"{plural(x['n'], 'question')}, state law for {plural(len(x['states']), 'state')} so far"
            if x['states'] else f"{plural(x['n'], 'question')}, state law coming soon")
def _sec_unit(d): return 'outline section' if d.get('section_label') == 'section' else 'job function'
def _fc_page(slug): return next((f"flashcards/{fd['slug']}.html" for fd in FC_LIVE if fd['slug'] == slug), '')
# Printable cheat sheets (issue #850): one page per live exam, listed by flashcard ID in content/cheat_sheets.json.
# Each entry prints that card's term and definition word for word, so a sheet can only carry facts already in the
# bank. An ID that is not a visible card in that exam's live deck stops the build. Exams not live yet get no sheet.
_LIVE_EXAM_PAGES = {x['slug']: x['page'] for x in EXAMS} | {d['slug']: d['page'] for d in LIVE_SECURITIES}
if RE_BUILD and RE_NAT: _LIVE_EXAM_PAGES['real-estate'] = RE_TEST  # #1019: real estate launches with its sheet (preview pages stay noindex)
_LIVE_EXAM_PAGES.update({x['slug']: x['page'] for x in REGISTRY_EXAMS if x['live'] and (x['qs'] or x.get('engine') == 'ngn')})  # shared-engine exams (#1204)
# A registry exam not live yet still gets its sheets as a preview (#1204): noindex, unlinked, out of the hub.
_PREVIEW_EXAM_PAGES = {x['slug']: x['page'] for x in REGISTRY_EXAMS if not x['live'] and (x['qs'] or x.get('engine') == 'ngn')}
def _cs_hidden(fd): return re_hidden(fd) or (bool(fd.get('registry')) and not fd['live'])
CHEAT_SHEETS = {}
def _cheat_sections(_slug, _fd, _secs):
    _by, _seen, _out = {c['id']: c for c in _fd['cards']}, set(), []
    for _h, _ids in _secs:
        _cards = []
        for _ent in _ids:
            # An entry is a card ID, or [card ID, short wording]. The short wording is a condensed restatement of
            # that card's definition for the printed page; it must not add facts the card does not state.
            _i, _short = (_ent, '') if isinstance(_ent, str) else (_ent[0], _ent[1])
            if _i not in _by: raise ValueError(f'Cheat sheet {_slug}: {_i} is not a visible card in the {_fd["name"]} deck')
            if _i in _seen: raise ValueError(f'Cheat sheet {_slug}: {_i} is listed twice')
            if _short and (not _short.isascii() or len(_short) >= len(_by[_i]['definition'])):
                raise ValueError(f'Cheat sheet {_slug}: short wording for {_i} must be plain ASCII and shorter than the card')
            _seen.add(_i)
            _cards.append(dict(_by[_i], definition=_short) if _short else _by[_i])
        _out.append((_h, _cards))
    return _out
for _slug, _secs in load_json('cheat_sheets.json').items():
    if _slug.startswith('_'): continue
    _fd = next((fd for fd in FC_LIVE if fd['slug'] == _slug), None)
    if not _fd and _slug in _PREVIEW_EXAM_PAGES:
        _fd = next((fd for fd in FC_DECKS if fd.get('registry') and fd['slug'] == _slug and fd['cards']), None)
        try:
            _cheat_sections(_slug, _fd, _secs) if _fd else None
        except ValueError as _err:  # a preview sheet can list cards still waiting in incoming/; it is skipped, not fatal
            print(f'Cheat sheet preview {_slug} skipped: {_err}'); _fd = None
        if _fd:
            CHEAT_SHEETS[_slug] = {'deck': _fd, 'sections': _cheat_sections(_slug, _fd, _secs), 'page': f'cheat-sheets/{_slug}.html',
                                   'exam_page': _PREVIEW_EXAM_PAGES[_slug]}
        continue
    if not _fd or _slug not in _LIVE_EXAM_PAGES: continue
    CHEAT_SHEETS[_slug] = {'deck': _fd, 'sections': _cheat_sections(_slug, _fd, _secs), 'page': f'cheat-sheets/{_slug}.html', 'exam_page': _LIVE_EXAM_PAGES[_slug]}
# Topic cheat sheets (issues #1009, #1014): one printable page on one subject, with charts and tables drawn by
# cheat_visuals.py. Entries follow the same card rules as above. Each figure names the cards it illustrates and,
# for a worked example, the published question it follows; an ID that is not visible in that exam stops the build.
# A topic sheet is built only while its exam has a main sheet.
CHEAT_TOPICS = {}
def _qtext(q): return ' '.join([q['q']] + list(q['c']) + [q.get('e', '')])
_EXAM_QS = {x['slug']: {q['id']: _qtext(q) for q in GEN if q['line'] in x['lines']} for x in EXAMS} | \
           {d['slug']: {q['id']: _qtext(q) for q in d['qs']} for d in LIVE_SECURITIES} | {'real-estate': {q['id']: _qtext(q) for q in RE_NAT}} | \
           {x['slug']: {q['id']: _qtext(q) for q in x['qs']} for x in REGISTRY_EXAMS}  # shared-engine exams (#1204): general questions
_EXAM_QIDS = {k: set(v) for k, v in _EXAM_QS.items()}
_topics_src = []
for _slug, _t in load_json('cheat_topics.json').items():
    if _slug.startswith('_'): continue
    _topics_src.append((_slug, _t))
    for _x in _t.get('also', []):  # the same sheet for another exam with the same cards, such as Series 65 and 66
        if not _slug.startswith(_t['exam'] + '-'): raise ValueError(f'Topic cheat sheet {_slug}: slug must start with its exam')
        _topics_src.append((_x + _slug[len(_t['exam']):], dict(_t, exam=_x, also=[])))
for _slug, _t in _topics_src:
    if _t['exam'] not in CHEAT_SHEETS: continue
    if _slug in CHEAT_SHEETS: raise ValueError(f'Topic cheat sheet {_slug} uses a main sheet slug')
    _fd = CHEAT_SHEETS[_t['exam']]['deck']
    _by = {c['id']: c for c in _fd['cards']}
    _figs = []
    for _v in _t['figures']:
        if _v['type'] not in cheat_visuals.RENDER: raise ValueError(f'Topic cheat sheet {_slug}: unknown figure type {_v["type"]}')
        if not _v.get('cards'): raise ValueError(f'Topic cheat sheet {_slug}: figure {_v["title"]!r} must list the cards it illustrates')
        _src, _corpus = [], []
        for _i in _v['cards']:
            if _i not in _by: raise ValueError(f'Topic cheat sheet {_slug}: {_i} is not a visible card in the {_fd["name"]} deck')
            _src.append((_by[_i]['term'], _by[_i]['url'])); _corpus += [_by[_i]['term'], _by[_i]['definition']]
        for _q in _v.get('questions', []):
            if _q not in _EXAM_QIDS[_t['exam']]: raise ValueError(f'Topic cheat sheet {_slug}: {_q} is not a published {_fd["name"]} question')
            _src.append((f'Practice question {_q}', '')); _corpus.append(_EXAM_QS[_t['exam']][_q])
        if _v['type'] not in cheat_visuals.COMPUTED:  # typed numbers must come from the cited cards or questions
            _bad = cheat_visuals.unsourced_numbers(_v, ' '.join(_corpus))
            if _bad: raise ValueError(f'Topic cheat sheet {_slug}: figure {_v["title"]!r} states {_bad}, which its cited cards and questions do not')
        if _v['type'] == 'card_images':  # #1376: each cited card's own picture and term; a card without one stops the build
            _bare = [_i for _i in _v['cards'] if not _by[_i].get('img')]
            if _bare: raise ValueError(f'Topic cheat sheet {_slug}: figure {_v["title"]!r} cites cards with no image: {_bare}')
            _v = dict(_v, items=[[_by[_i]['img'], _by[_i]['alt'], _by[_i]['term']] for _i in _v['cards']])
        _figs.append(cheat_visuals.figure(_v, _src))
    CHEAT_TOPICS[_slug] = dict(_t, deck=_fd, sections=_cheat_sections(_slug, _fd, _t['sections']), figs=_figs,
                               page=f'cheat-sheets/{_slug}.html', exam_page=CHEAT_SHEETS[_t['exam']]['exam_page'])
def cheat_topics(exam): return [t for t in CHEAT_TOPICS.values() if t['exam'] == exam]
# Launch rule (#1009): every live exam has a main cheat sheet. scripts/test_cheat_topics.py fails on a non-empty list.
CHEAT_MISSING = sorted(s for s in _LIVE_EXAM_PAGES if s not in CHEAT_SHEETS)
print(f'Cheat sheets: {len(CHEAT_SHEETS)} main, {len(CHEAT_TOPICS)} topic; live exams missing a sheet: {CHEAT_MISSING}')
CHEAT_PRED = {}
PRINT_FONT_W = json.load(open(os.path.join(DATA, 'print_font_widths.json')))  # scripts/gen_print_font_widths.py


def _print_lines(runs, width):
    """Lines a run of text wraps to at `width` px. runs: [(font key, size px, text)], laid out inline one after
    another. Breaks at spaces and after hyphens, like Chrome."""
    lines, x = 1, 0.0
    for key, size, text in runs:
        w = PRINT_FONT_W[key]
        for tok in re.findall(r'[^ -]*-|[^ -]+| ', text):
            tw = sum(w.get(ch, 0.6) for ch in tok) * size
            if tok == ' ':
                x += tw
            elif x > 0 and x + tw > width:
                lines, x = lines + 1, tw
            else:
                x += tw
    return lines


def cheat_print_cols(sections):
    """Issue #999: the printed sheet's three columns, split here instead of by CSS multi-column balancing.

    Chrome's balanced columns could clip an entry at a column's right edge in some print setups (a reader's
    printout cut off the Medigap open enrollment period entry), and column-fill:auto pushes the footer onto a
    second page. So the build wraps each entry the way the browser will, using the print fonts' character
    widths, and picks the two split points that make the tallest column as short as possible. A section
    that continues into the next column repeats its heading with "(cont.)". The screen view is unchanged.
    The numbers mirror the print CSS: Letter page minus 9 mm side margins and the 18px .wrap padding, three
    columns, 8.3pt text. scripts/test_cheat_sheets_browser.cjs checks every sheet still prints on one page."""
    PX = 96 / 72
    BODY, LINE, GAP = 8.3 * PX, 8.3 * PX * 1.26, 3.5
    HSIZE, HLINE, HBOX = 9.4 * PX, 13.0, 5 + 4 + 6               # heading text, line, padding + margins
    COLS = 3
    colw = (8.5 * 96 - 2 * 9 * 96 / 25.4 - 2 * 18) / COLS          # page width minus margins and .wrap padding
    widths = [colw - 8, colw - 16 - 0.7, colw - 8 - 0.7]          # text width after column padding and rules
    cards = [(si, h, c) for si, (h, cs_) in enumerate(sections) for c in cs_]
    def head_h(h, cont, w): return HBOX + HLINE * _print_lines([('bricolage-800', HSIZE, h + (' (cont.)' if cont else ''))], w - 17)
    def item_h(c, w): return LINE * _print_lines([('lexend-700', BODY, c['term'] + ': '), ('lexend-400', BODY, c['definition'])], w) + GAP
    def col_height(a, b, w):
        hgt = 0.0
        for i in range(a, b):
            if i == a or cards[i - 1][0] != cards[i][0]:
                hgt += head_h(cards[i][1], i == a and i > 0 and cards[i - 1][0] == cards[i][0], w)
            hgt += item_h(cards[i][2], w)
        return hgt
    n, best = len(cards), None
    for x in range(1, n):
        for y in range(x + 1, n):
            m = max(col_height(0, x, widths[0]), col_height(x, y, widths[1]), col_height(y, n, widths[2]))
            if best is None or m < best[0]: best = (m, x, y)
    _, x, y = best
    def render(a, b):
        out, cur = [], None
        for i in range(a, b):
            si, h, c = cards[i]
            if si != cur:
                if cur is not None: out.append('</dl></section>')
                cont = i == a and i > 0 and cards[i - 1][0] == si
                out.append(f'<section class="cs-sec"><h2>{e(h)}{" (cont.)" if cont else ""}</h2><dl>')
                cur = si
            out.append(f'<div class="cs-item"><dt>{e(c["term"])}</dt><dd>{e(c["definition"])}</dd></div>')
        if cur is not None: out.append('</dl></section>')
        return '<div class="cs-pcol">' + ''.join(out) + '</div>'
    cheat_print_cols.last = [round(col_height(0, x, widths[0])), round(col_height(x, y, widths[1])), round(col_height(y, n, widths[2]))]
    return render(0, x) + render(x, y) + render(y, n)


def cheat_page(slug): return CHEAT_SHEETS[slug]['page'] if slug in CHEAT_SHEETS else ''
def _ins_entry(x):
    links = [('topics.html#' + x['slug'], 'Topics')]
    if x['states']: links.append(('states.html', 'By state'))
    if _fc_page(x['slug']): links.append((_fc_page(x['slug']), 'Flashcards'))
    if cheat_page(x['slug']): links.append((cheat_page(x['slug']), 'Cheat sheet'))
    return {'slug': x['slug'], 'name': x['name'], 'desc': x['desc'], 'page': x['page'], 'n': x['n'],
            'sub': _coverage(x), 'pick': plural(x['n'], 'question') + (' + state law' if x['states'] else ''),
            'state_step': True, 'links': links,
            'parts': [(v['page'], f'{l} only') for l, v in x['lp'].items()]}  # single-part tests were footer-only before
def _sec_entry(d):
    links = [('topics.html#' + d['slug'], 'Topics')] if d.get('function_pages') else []
    if _fc_page(d['slug']): links.append((_fc_page(d['slug']), 'Flashcards'))
    if cheat_page(d['slug']): links.append((cheat_page(d['slug']), 'Cheat sheet'))
    n = len(d['qs'])
    return {'slug': d['slug'], 'name': d['name'], 'desc': d['desc'], 'page': d['page'], 'n': n,
            'sub': f"{plural(n, 'question')} across {plural(len(d['functions']), _sec_unit(d))}, no state step",
            'pick': plural(n, 'question'), 'state_step': False, 'links': links}
# Fields come from the registry (content/fields.json, issue #1131) in its order. Insurance, securities and
# real estate still build their exam cards from their own code (legacy) until they move onto the shared exam
# page (#1138-#1140); a new field lists the live exams it declares in the registry.
def _reg_entry(x):  # exam card for a live registry exam (#1132)
    if x.get('engine') == 'ngn':  # NCLEX (#1604): practice items and case studies, no state step
        _ni, _nc = sum(1 for it in x['ngn']['items'] if not it['case_id']), len(x['ngn']['cases'])
        return {'slug': x['slug'], 'name': x['name'], 'desc': x['desc'], 'page': x['page'], 'n': _ni + 6 * _nc,
                'sub': f"{plural(_ni, 'practice item')} and {plural(_nc, 'case study', 'case studies')}",
                'pick': plural(_ni + 6 * _nc, 'practice item'), 'state_step': False, 'links': _reg_links(x)}
    n = len(x['qs']) + sum(len(v) for v in x['states'].values())
    return {'slug': x['slug'], 'name': x['name'], 'desc': x['desc'], 'page': x['page'], 'n': n,
            'sub': (f"{plural(len(x['qs']), 'question')} plus state law for {states_n(len(x['states']))}" if x['kind'] == 'state-run'
                    else f"{plural(n, 'question')}, no state step"),
            'pick': (f"{plural(len(x['qs']), 'general question')} + state law" if x['kind'] == 'state-run' else plural(n, 'question')),
            'state_step': x['kind'] == 'state-run', 'links': _reg_links(x)}
def _reg_links(x):
    """Exam card links for a registry exam (#1204): its states, flashcards and cheat sheet. A deck and sheet go
    live with their exam, so a preview card links only preview pages."""
    out = [(x['page'] + '#states', 'By state')] if x['kind'] == 'state-run' and x['states'] else []
    fd = next((d for d in FC_DECKS if d.get('registry') and d['slug'] == x['slug'] and d['cards']), None)
    if fd: out.append((f"flashcards/{fd['slug']}.html", 'Flashcards'))
    if cheat_page(x['slug']): out.append((cheat_page(x['slug']), 'Cheat sheet'))
    return out
# Exam families (CDL site section #1364): a hub page for the family and one requirements page per state.
REGISTRY_FAMILIES = [fam for _f in REGISTRY_FIELDS for fam in _f.get('families', [])]
def _fam_hub(fam): return f"{fam['slug']}-practice-tests.html"
def _fam_state_page(fam, c): return f"states/{slugify(STATE_NAMES[c])}-{fam['slug']}-requirements.html"
def _fam_of(x): return next((fam for fam in REGISTRY_FAMILIES if fam['slug'] == x.get('family')), None)
def _reg_meta(x):
    """Meta description for a registry exam page. A short exam name (CDL Tank, CDL HazMat) leaves the plain sentence
    under the 70-character minimum (#970), so it then carries the question count too (#1377)."""
    d = f"Free {x['name']} practice test with explanations and official sources."
    return d if len(d) >= 70 else f"Free {x['name']} practice test: {plural(len(x['qs']), 'question')} with explanations and official sources."
def _fam_members(fam): return [x for x in REGISTRY_EXAMS if x['slug'] in fam['exams']]
def _fam_ready(fam, x):
    """A member test that family pages may link (CDL launch 1, #1365): it has questions and, once the family is live,
    is live itself. Before launch the hidden family previews every test with questions; after a partial launch the
    tests still waiting (endorsements, #1377) show as coming soon instead of linking a hidden page."""
    return bool(x['qs']) and (x['live'] or not fam['live'])
def _fam_soon(fam):
    soon = [x['name'] for x in _fam_members(fam) if not _fam_ready(fam, x)]
    if not soon: return ''
    return f'<p class="xsoon"><span class="pill soon">Coming soon</span> {e(", ".join(soon))}</p>'
def _fam_entry(fam):
    """One exam card for a live family (#1364): it stands in for the family's own exams on field, exams and home pages."""
    xs = [x for x in _fam_members(fam) if _fam_ready(fam, x)]  # only tests a visitor can open (#1365)
    n = sum(len(x['qs']) for x in xs)
    return {'slug': fam['slug'], 'name': fam.get('short') or fam['name'], 'desc': fam.get('desc', ''), 'page': _fam_hub(fam), 'n': n,
            'sub': ((fam.get('page') or {}).get('entry_sub') or "{n} across {tests}, plus state rules").format(
                n=plural(n, 'question'), tests=plural(len(xs), 'knowledge test')),
            'pick': plural(n, 'question'), 'state_step': False, 'links': [(_fam_hub(fam) + '#states', 'By state')]}
# real estate (#918): one exam card that opens the section hub
_RE_LIVE_ENTRIES = [] if not (RE_BUILD and RE_NAT) else [{
        'slug': 'real-estate', 'name': 'Real Estate', 'page': RE_HUB, 'n': len(RE_NAT) + sum(len(v) for v in RE_ST.values()),
        'desc': 'Entry-level real estate license exam: the national portion plus your state\'s law.',
        'sub': f"{plural(len(RE_NAT), 'national question')} plus state law for " + states_n(len(RE_DONE)),
        'pick': f"{plural(len(RE_NAT), 'question')} + state law", 'state_step': True,
        'links': [(RE_HUB + '#states', 'By state')] +  # national test: from the hub (#919 keeps the phone row compact)
                 ([('flashcards/real-estate.html', 'Flashcards')] if any(d.get('re') and d['cards'] for d in FC_DECKS) else []) +  # glossary: from the hub (#919 keeps the phone row compact)
                 ([(cheat_page('real-estate'), 'Cheat sheet')] if cheat_page('real-estate') else [])}]
_taken = {d['slug'] for d in EXAM_DEFS} | {d['slug'] for d in SECURITIES_DEFS} | {'real-estate'}
for _x in REGISTRY_EXAMS:  # a registry exam must not reuse a legacy exam's slug (its pages and data files would collide)
    if _x['slug'] in _taken or _x['slug'].startswith('real-estate'):
        raise SystemExit(f"fields.json: exam slug {_x['slug']!r} is already used by an existing exam")
_LEGACY_LIVE = {'insurance': [_ins_entry(x) for x in EXAMS], 'securities': [_sec_entry(d) for d in LIVE_SECURITIES],
                'real-estate': _RE_LIVE_ENTRIES}
FIELDS = []
for _f in REGISTRY_FIELDS:
    _live = _LEGACY_LIVE[_f['legacy']] if _f['legacy'] else ([_reg_entry(x) for x in _f['exams'] if x['live'] and not x.get('family')] +
                                                             [_fam_entry(fam) for fam in _f.get('families', []) if fam['live']])
    _soon = ([(d['name'], d['desc']) for d in EXAM_DEFS if d['slug'] not in [x['slug'] for x in EXAMS]] if _f['legacy'] == 'insurance' else []) + \
            [t for t in COMING_SOON if SOON_FIELD.get(t[0]) == _f['name']]
    if _live or _soon:
        FIELDS.append({'name': _f['name'], 'slug': _f['slug'], 'live': _live, 'soon': _soon, 'title': _f.get('title'),
                       'icon': _f['icon'], 'credential': _f['credential'], 'note': _f['note'], 'legacy': _f['legacy']})
# Preview field pages (#1204): a registry field whose exams are all still hidden gets its field page built
# noindex and unlinked, so the drill-down (field -> exam -> state) can be reviewed before launch. It is left out
# of FIELDS, so no hub, nav, home page or sitemap lists it; launch (the exam's `live` flag) moves it into FIELDS.
PREVIEW_FIELDS = []
for _f in REGISTRY_FIELDS:
    if _f['legacy'] or any(f['slug'] == _f['slug'] and f['live'] for f in FIELDS): continue
    _pv = [_reg_entry(x) for x in _f['exams'] if not x['live'] and x['qs']]
    if _pv:
        PREVIEW_FIELDS.append({'name': _f['name'], 'slug': _f['slug'], 'live': _pv, 'soon': [], 'preview': True, 'title': _f.get('title'),
                               'icon': _f['icon'], 'credential': _f['credential'], 'note': _f['note'], 'legacy': None})
# Field icons (issues #1132, #1135), drawn inline so they need no image files.
ICON_SVG = {
    'shield': '<path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z"/><path d="M9 12l2 2 4-4"/>',
    'chart': '<path d="M4 19h16"/><path d="M5 15l4-4 3 3 7-7"/><path d="M15 7h4v4"/>',
    'house': '<path d="M4 11l8-7 8 7"/><path d="M6 10v10h12V10"/><path d="M10 20v-5h4v5"/>',
    'truck': '<path d="M3 6h11v10H3z"/><path d="M14 10h4l3 3v3h-7"/><circle cx="7" cy="18" r="2"/><circle cx="17" cy="18" r="2"/>',
    'plane': '<path d="M2 13l20-8-6 16-4-7z"/><path d="M12 14l4-4"/>',
    'calculator': '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 7h8M8 12h2M12 12h2M16 12v5M8 16h2M12 16h2"/>',
    'briefcase': '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5h6v2M3 13h18"/>',
    'scale': '<path d="M12 4v16M6 20h12M5 8h14"/><path d="M5 8l-3 6h6zM19 8l-3 6h6z"/>',
    'cross': '<rect x="3" y="3" width="18" height="18" rx="4"/><path d="M12 7v10M7 12h10"/>',  # Healthcare (PTCB #1518)
}
def field_icon(name, size=28):
    return (f'<span class="field-icon" aria-hidden="true"><svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICON_SVG[name]}</svg></span>')


def field_byline(field_slug, p=''):
    """Byline for an exam page: the author's name plus only that field's credential line (#1130)."""
    if not AUTHOR_LIVE:
        return ''
    f = next((f for f in REGISTRY_FIELDS if f['slug'] == field_slug), None)
    a = guide_format.author_for(GUIDE_AUTHOR, f['credential'] if f else None)
    return f'<p class="path-byline">Written by <b>{e(a["name"])}</b>' + (f' - {e(a["line"])}' if a['line'] else '') + '</p>'


def exam_shell(p, crumb_items, icon, h1, lede, byline, exam_key, passing, topics, quiz, blocks, rail='', pre_quiz='', ad='test-below',
               layout='test', empty_rail=False, hero_side='', outlines=None, outline_note=''):
    """The shared exam page (templates/exam.html, issues #1132 and #1138): head with the field icon and byline, Your
    progress and Your weak spots (assets/progress.js), the quiz, an ad slot, then the page's own sections and an
    optional side column. Registry exams and the fields that have moved onto it all build through here.
    outlines: [{topic key: weight}] for the practice check (#1753), one per exam vendor; without it topics count the same."""
    # empty_rail keeps an empty side column that study-layout.js fills on the page (insurance state pages)
    rail_skip = '<a class="rail-skip" href="#study-shortcuts">Skip to study shortcuts</a>' if rail or empty_rail else ''
    rail = (f'<aside class="study-rail" id="study-shortcuts" tabindex="-1" data-study-rail aria-label="Study shortcuts" hidden>'
            f'<div class="study-rail-inner">{rail}</div></aside>') if rail or empty_rail else ''
    return body_template('exam.html', crumbs=crumbs(p, crumb_items), icon=icon, h1=e(h1), lede=e(lede), byline=byline,
        exam=e(exam_key), passing=e(passing), topics=e(json.dumps(topics, separators=(',', ':'))),
        outline=e(json.dumps(outlines or [{k: 1 for k in topics}], separators=(',', ':'))),
        outline_note=f' data-outline-note="{e(outline_note)}"' if outline_note else '',
        pre_quiz=pre_quiz, quiz=quiz, ad=ad, blocks=blocks, rail=rail, rail_skip=rail_skip, layout=layout,
        hero_side=hero_side if rail else '')

def hero_side(stats):
    """Issue #1625: a small key-numbers card in the empty right half of the exam title band. It sits above the side
    column, so it shows only on wide screens with that column (CSS and study-layout.js); the same facts are on the
    page in words, so screen readers skip it. stats is a list of (number, label); empty numbers drop out and
    'Free, no sign-up' fills the third spot."""
    stats = [(v, l) for v, l in stats if v not in ('', None, 0)][:3]
    if len(stats) < 3: stats.append(('Free', 'no sign-up'))
    lis = ''.join(f'<li><b>{e(f"{v:,}" if isinstance(v, int) else str(v))}</b>{e(l)}</li>' for v, l in stats)
    return f'<div class="hero-side" aria-hidden="true"><ul class="hero-stats">{lis}</ul></div>'

# Homepage Top exams (issue #1134): ranked by outside numbers in content/top_exams.json, live exams only.
TOP_EXAMS = field_registry.load_top(CONTENT, {
    'live': {x['slug']: x for _f in FIELDS for x in _f['live']},
    'all': {d['slug'] for d in EXAM_DEFS} | {d['slug'] for d in SECURITIES_DEFS} | {'real-estate'} | {x['slug'] for x in REGISTRY_EXAMS}})
_other_soon = [t for t in COMING_SOON if SOON_FIELD.get(t[0]) not in {f['name'] for f in FIELDS}]
if _other_soon: FIELDS.append({'name': 'More exams', 'slug': 'more-exams', 'live': [], 'soon': _other_soon})
LIVE_ENTRIES = [x for f in FIELDS for x in f['live']]
# Field pages (issue #1136): one page per field that has a live exam, at /insurance, /securities and so on.
# Real estate keeps its existing URL (real-estate.html), which becomes its field page.
FIELD_PAGES = {f['slug']: (RE_HUB if f['slug'] == 'real-estate' else f['slug'] + '.html') for f in FIELDS if f['live']}
PREVIEW_FIELD_PAGES = {f['slug']: f['slug'] + '.html' for f in PREVIEW_FIELDS}  # hidden until launch (#1204)
def field_crumb(slug):
    """Breadcrumb step for a field: its field page, or the all-exams page when the field has none. Only a
    hidden exam's pages sit under a preview field page, so a live page never links a preview."""
    f = next((f for f in FIELDS + PREVIEW_FIELDS if f['slug'] == slug), None)
    pg = FIELD_PAGES.get(slug) or PREVIEW_FIELD_PAGES.get(slug)
    return [(pg, f['name'])] if f and pg else [('exams.html', 'Exams')]

def _reg_byline(f):
    if not AUTHOR_LIVE: return ''
    a = guide_format.author_for(GUIDE_AUTHOR, f['credential'])
    return f'<p class="path-byline">Written by <b>{e(a["name"])}</b>' + (f' - {e(a["line"])}' if a['line'] else '') + '</p>'

def _reg_state_page(x, c): return f"states/{slugify(STATE_NAMES[c])}-{x['slug']}-practice-exam.html"
def _entry_state_urls(f, x):
    """{state code: clean URL} for a live exam entry of a state-run field, or {} when it has no state pages."""
    if x['slug'] in _routes and _routes[x['slug']].get('states'): return _routes[x['slug']]['states']
    rx = next((r for r in REGISTRY_EXAMS if r['slug'] == x['slug'] and r['kind'] == 'state-run'), None)
    return {c: '/' + _reg_state_page(rx, c)[:-5] for c in rx['states']} if rx else {}
def field_state_line(f):
    """Remembered-state line for a state-run field (issue #1136). state.js shows it once the visitor has a
    state: links open that state's page for each exam, and Change state opens the same dialog as the header."""
    ents = [x for x in f['live'] if x.get('state_step')]
    if not ents: return ''
    multi = len(ents) > 1
    links = ', '.join(
        f'<a href="{x["page"]}" data-state-href=\'{json.dumps(_entry_state_urls(f, x), separators=(",", ":"))}\'>'
        f'{e(x["name"]) if multi else "your state&#39;s practice exam"}</a>' for x in ents)
    return (f'<p class="field-state" data-field-state hidden>Your state: <b data-state-show></b>. Open {links}. '
            '<button type="button" class="linklike" data-state-open>Change state</button></p>'
            f'<p class="field-state" data-field-nostate>State law is part of this {"test" if "test" in (f.get("title") or "") else "exam"}. '
            '<button type="button" class="linklike" data-state-open>Pick your state</button> to open its practice tests first.</p>')

def exam_cards(p, include_soon=True, field_h='h3', h='h4', compact_soon=False, home=False, only=None, heading=True, fields=None):
    """Exam cards, one group per field. Each live card links its practice test, then its topics,
    state pages and flashcards where they exist. Coming-soon exams sit in their field as dashed cards,
    or as one short line under the field with compact_soon (home page, to keep it short on phones).
    home=True marks the groups so phones show each live exam as a compact row: name, then its links (issue #701)."""
    out = ''
    for f in (FIELDS if fields is None else fields):  # fields: a preview field page's own entry (#1204)
        if only and f['slug'] != only: continue
        # Issue #1415: one flat list per field, a row per exam (name, a short line, the count, study links, Practice test)
        # instead of a card each that repeated "Independent practice for..." and the same links.
        cards = ''
        for x in f['live']:
            links = ''.join(f'<a href="{p}{u}">{t}</a>' for u, t in x['links'])
            parts = (f'<p class="exam-parts">Just one part: ' + ' '.join(f'<a href="{p}{u}">{t}</a>' for u, t in x['parts']) + '</p>'
                     if x.get('parts') else '')
            _st = ' '.join(STATE_NAMES[c] for c in _entry_state_urls(f, x))  # #1792: state-name search matches
            cards += (f'<div class="xrow" data-states="{e(_st)}"><div class="xrow-main"><{h}><a href="{p}{x["page"]}">{e(x["name"])}</a></{h}>'
                      f'<p class="xrow-desc">{e(_short_desc(x["desc"]))}</p><p class="exam-meta">{e(x["sub"])}.</p>{parts}</div>'
                      f'<div class="exam-links">{links}</div>'
                      f'<a class="btn small" href="{p}{x["page"]}">Practice test<span class="sr-only"> for the {e(x["name"])}</span></a></div>')  # #1760: descriptive anchor
        if include_soon and compact_soon and f['soon']:
            soon = f'<p class="xsoon"><span class="pill soon">Coming soon</span> {e(', '.join(n for n, _ in f["soon"]))}</p>'
        else: soon = ''
        if include_soon and not compact_soon:
            for name, d in f['soon']:
                cards += (f'<div class="xrow dim"><div class="xrow-main"><{h}>{e(name)}</{h}><p class="xrow-desc">{e(_short_desc(d))}</p></div>'
                          f'<span class="pill soon">Coming soon</span></div>')
        if cards or soon:
            out += (f'<div class="xfield" id="{f["slug"]}-exams">' + (f'<{field_h} class="xfield-h">{e(f["name"])}</{field_h}>' if heading else '') +
                    (f'<div class="xlist">{cards}</div>' if cards else '') + soon + '</div>')
    return out

def _short_desc(d):
    """Drop the "Independent practice for the" lead-in the exam descriptions share (#1415)."""
    d = re.sub(r'^(Independent practice for|Practice for)( the)? ', '', d.strip())
    return d[:1].upper() + d[1:]

def study_list(qs):
    """Answer-key list; every row with an https source gets its Source line, on every exam (#1627)."""
    out = ''
    for i, q in enumerate(qs, 1):
        choices = ''.join(f'<li>{e(c)}</li>' for c in q['c'])
        cite = (f'<div class="cite">Source: <a href="{e(q["url"])}" target="_blank" rel="nofollow noopener">{e(q.get("src") or "Official source")}</a></div>'
                if q.get('url', '').startswith('https://') else '')
        out += (f'<div class="sq"><p class="qt">{i}. {e(q["q"])}</p><ol>{choices}</ol>'
                f'<details><summary>Show answer</summary><div><b>{"ABCD"[q["a"]]}. {e(q["c"][q["a"]])}</b><br>{e(q["e"])}{cite}</div></details></div>')
    return out

def fc_study_links(p):
    """Issue #472: links to the live flashcard decks and glossaries. Empty until an exam's `flashcards_live` flag is on."""
    if not FC_LIVE: return ''
    items = ''.join(f'<li><a href="{p}flashcards/{d["slug"]}.html">{e(d["name"])} flashcards</a> '
                    f'<span class="muted">{plural(len(d["cards"]), "card")}</span></li>' for d in FC_LIVE)
    return ('<ul class="fc-links">' + items + '</ul><p class="note">Looking up a word? Browse the '
            f'<a href="{p}glossary/index.html">plain-English glossary</a>.</p>')

FILES = {}

# Home page guide links: the guides were only reachable from the Study menu and the footer.
# Issue #1056: the list was all insurance. It is now two equal groups, Insurance and Securities, each capped
# at HOME_GUIDES_PER so neither side sets the tone. A group shows the first live items in its order, so the
# securities guides planned in #1058-#1060 take their slots on their own once their files land under these
# slugs (use them when those guides ship). Items whose page is not built yet are skipped.
HOME_GUIDES_PER = 4
HOME_GUIDES = [
    ('Insurance', [('which-insurance-license-first', 'Which insurance license should you get first?'),
                   ('how-to-get-insurance-license', 'How to get your insurance license, step by step'),
                   ('@states', 'How to get licensed in your state'),
                   ('@retake', 'Retake rules by state'),
                   ('life-health-vs-property-casualty', 'Life and Health vs Property and Casualty')]),
    ('Securities', [('how-to-get-securities-registered', 'How to get registered for securities, step by step'),  # #1058
                    ('which-securities-exam', 'Which securities exam do you need?'),                          # #1059
                    ('sie-vs-series-6', 'SIE vs Series 6'),
                    ('series-63-vs-series-65-vs-series-66', 'Series 63 vs 65 vs 66'),  # #1760: merged the 65 vs 66 guide and the 66-or-63-and-65 page
                    ('securities-exam-week-before', 'The week before your securities exam')]),             # #1060
]
def _family_by_slug(slug): return next((fam for fam in REGISTRY_FAMILIES if fam['slug'] == slug), None)
def _home_guide_href(sl):
    if sl.startswith('@family:'):  # #1480: a live family's state-by-state list, such as @family:nmls
        fam = _family_by_slug(sl.split(':', 1)[1])
        return _fam_hub(fam) + '#states' if fam and fam['live'] else ''
    if sl == '@states': return LICENSED_PAGE + '#insurance' if GUIDES_LIVE else ''
    if sl == '@retake': return RETAKE_PAGE + '#insurance' if GUIDES_LIVE else ''
    if sl == '@nasaa':  # #1760: the 63/65/66 comparison guide replaced the separate paths page
        return guide_page('series-63-vs-series-65-vs-series-66')
    return guide_page(sl)
def home_guides_block():
    groups = [(g, [(h, t) for sl, t in items for h in [_home_guide_href(sl)] if h][:HOME_GUIDES_PER]) for g, items in HOME_GUIDES]
    groups = [(g, items) for g, items in groups if items]
    if not groups: return ''
    return ('<section class="block home-guides-col"><h2>Guides for every step</h2><p class="sub">Plain-English help from picking an exam '
            'to getting licensed, and what to do after.</p>' +
            ''.join(f'<h3 class="home-guides-h">{e(g)}</h3><ul class="home-guides">' +
                    ''.join(f'<li><a href="{h}">{e(t)}</a></li>' for h, t in items) + '</ul>' for g, items in groups) +
            '<p class="note"><a href="guides/index.html">See all licensing exam guides</a></p></section>')

# ---------------------------------------------------------------- home
# Issue #612: the home page covers every field (insurance, securities, and fields added later). The hero
# picker, exam cards, study rows and FAQ answers are all built from FIELDS, so a new live exam in
# exams.json shows up here without template changes.
def _and(names): return names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]
def _or(names): return names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' or ' + names[-1]
def _state_law_status(x):
    if complete(x): return f"{x['name']} state law questions are available for all 50 states plus DC"
    return (f"{x['name']} state law questions are available for {plural(len(x['states']), 'state')} so far, and more are being added"
            if x['states'] else f"{x['name']} state law questions are coming soon")
_field_names = [f['name'].lower() for f in FIELDS if f['live']]
_soon_all = [n for f in FIELDS for n, _ in f['soon']]
_sec_names = [d['name'] for d in LIVE_SECURITIES]
home_faqs = [(f['q'], fill(f['a'],
    state_law_status='. '.join(_state_law_status(x) for x in EXAMS),
    exam_list='. '.join(f"{f['name']}: {', '.join(x['name'] for x in f['live'])}" for f in FIELDS if f['live']),
    soon_list=f"Coming next: {', '.join(_soon_all)}. " if _soon_all else '',
    securities_state_note=(f" The {_and(_sec_names)} {'has' if len(_sec_names) == 1 else 'have'} no state-selection step, so you go straight to the practice test."
                           if _sec_names else ''))) for f in FAQS['home']]
# "Study by topic": one row per insurance Line (Life, Health, Property, Casualty) pointing at that Line's
# section of the topics page, then one row per securities exam pointing at its function list.
home_topic_links = ''.join(
    f'<a href="topics.html#{slugify(line)}">{e(line)}<span>{plural(len(ts), "topic")}, {plural(sum(t["n"] for t in ts), "question")}</span></a>'
    for x in EXAMS for line in x['all_lines'] for ts in [[t for t in TOPICS if t['line'] == line]] if ts) + ''.join(
    f'<a href="topics.html#{d["slug"]}">{e(d["name"])}<span>{plural(len(d["function_pages"]), _sec_unit(d))}, {plural(len(d["qs"]), "question")}</span></a>'
    for d in LIVE_SECURITIES if d['function_pages'])
# ---------------------------------------------------------------- career paths (issue #1066)
# Trevor approved 2026-12-02: the homepage hero asks "What do you want to do?" and offers four career paths,
# each with a hub page at paths/<slug>.html listing its exams in order, practice links, guides and the
# other paths. Content lives in content/paths.json. An exam that is not live is skipped, and a path with no
# live exam is not built. "soon" entries (NMLS, #847) show as a dashed "coming later" line.
PATHS_DATA = load_json('paths.json')
_LIVE_BY_SLUG = {x['slug']: x for x in LIVE_ENTRIES}
# #1480: a live exam inside a live family (NMLS SAFE MLO) is listed by its family on field pages, but a path step
# names the exam itself, so paths can find it too, with the family's state list as its "By state" link.
for _fam in REGISTRY_FAMILIES:
    if not _fam['live']: continue
    for _x in _fam_members(_fam):
        if _fam_ready(_fam, _x) and _x['slug'] not in _LIVE_BY_SLUG:
            _ent = _reg_entry(_x)
            _LIVE_BY_SLUG[_x['slug']] = dict(_ent, links=[(_fam_hub(_fam) + '#states', 'By state')] + _ent['links'])
PATHS_INDEX = 'paths/index.html'
PATH_ICONS = {
    'shield': '<path d="M12 3l8 3v6c0 4.5-3.4 8-8 9-4.6-1-8-4.5-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
    'chart': '<path d="M4 19V5"/><path d="M4 19h16"/><path d="M7 15l4-4 3 3 5-6"/>',
    'clock': '<circle cx="12" cy="12" r="8"/><path d="M12 4v8l5 3"/>',
    'house': '<path d="M4 11l8-6 8 6"/><path d="M6 10v9h12v-9"/><path d="M10 19v-5h4v5"/>',
    'key': '<circle cx="8" cy="15" r="4"/><path d="M11 12l8-8"/><path d="M16 7l3 3"/>',
    'pill': '<rect x="3" y="9" width="18" height="6" rx="3" transform="rotate(-45 12 12)"/><path d="M9.5 9.5l5 5"/>'}
def _path_exams(slugs): return [_LIVE_BY_SLUG[s] for s in slugs if s in _LIVE_BY_SLUG]
PATHS = [dict(pd, page=f"paths/{pd['slug']}.html") for pd in PATHS_DATA['paths']
         if any(_path_exams(st.get('exams', [])) for st in pd['steps'])]
PATH_BY_SLUG = {pd['slug']: pd for pd in PATHS}
PATHS_SOON = [s for s in PATHS_DATA.get('soon', []) if s.get('path') not in PATH_BY_SLUG]  # #1480: gone once the path is built
_GUIDE_TITLES = {sl: t for _, items in HOME_GUIDES for sl, t in items}
def _guide_title(sl):
    if sl in _GUIDE_TITLES: return _GUIDE_TITLES[sl]
    if sl.startswith('@family:'):
        fam = _family_by_slug(sl.split(':', 1)[1])
        return f'{fam.get("short") or fam["name"]} rules by state' if fam else sl
    m = re.search(r'^h1:\s*(.+)$', _read(os.path.join(CONTENT, 'guides', sl + '.txt')), re.M) if guide_page(sl) else None
    return m.group(1).strip() if m else sl.replace('-', ' ').capitalize()
def _path_guides(slugs, p):
    return [(p + h, _guide_title(sl)) for sl in slugs for h in [_home_guide_href(sl)] if h]
def _path_card_note(pd):
    n = pd.get('card_note', '')
    if n == '@insurance-states':
        return ('State exam, all 50 states plus DC' if EXAMS and all(complete(x) for x in EXAMS)
                else 'State exam, state law for ' + plural(len({s['code'] for s in STATES}), 'state'))
    if n == '@re-states':
        return 'State law for ' + states_n(len(RE_DONE))
    return n
_ARROW = '<svg class="path-arrow" width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8h10M9 4l4 4-4 4"/></svg>'
def _path_seq(pd):
    out = ''
    for row in pd.get('chips', []):
        out += '<span class="path-seq">' + ''.join(
            (_ARROW + '<span class="sr-only"> then </span>') if c == '>' else
            f'<span class="path-join">{e(c)}</span>' if c in ('or', 'and/or', '=', '+') else f'<span class="chip-x">{e(c)}</span>'
            for c in row) + '</span>'
    return out
def path_cards(p, h='h2'):
    """The path cards: homepage hero and the paths index."""
    cards = ''.join(
        f'<a class="path-card" href="{p}{pd["page"]}"><span class="path-top"><span class="path-ico" aria-hidden="true">'
        f'<svg width="24" height="24" viewBox="0 0 24 24">{PATH_ICONS.get(pd.get("icon"), "")}</svg></span>'
        f'<{h} class="path-h">{e(pd["title"])}</{h}></span><span class="path-blurb">{e(pd["card"])}</span>{_path_seq(pd)}'
        f'<span class="path-note">{e(_path_card_note(pd))}</span><span class="path-go">{e(pd["link"])}</span></a>' for pd in PATHS)
    soon = ''.join(f'<span><b>{e(s["title"])}</b> - path coming later</span>' for s in PATHS_SOON)
    more = (f'<div class="paths-more">{soon}<a href="{p}exams.html">Not sure which path fits? See every exam</a></div>')
    return f'<div class="paths">{cards}</div>{more}'
def _path_tests(x, p):
    test = RE_TEST if x['slug'] == 'real-estate' else x['page']
    label = 'National practice test' if x['slug'] == 'real-estate' else f'{x["name"]} practice test'
    extra = ''.join(f'<a class="btn small ghost" href="{p}{u}">{e(t if t != "By state" else "Pick your state")}</a>'
                    for u, t in x['links'] if t in ('By state', 'Flashcards', 'Cheat sheet'))
    return (f'<div class="path-test"><a class="btn small" href="{p}{test}">{e(label)} <span class="path-n">({plural(x["n"], "question")})</span></a>'
            f'{extra}</div>')
def path_hub(pd):
    p = '../'
    steps = ''
    for i, st in enumerate(pd['steps'], 1):
        xs = _path_exams(st.get('exams', []))
        gl = _path_guides(st.get('guides', []), p)
        steps += (f'<li class="path-step"><span class="path-num" aria-hidden="true">{i}</span><div class="path-step-body">'
                  f'<h3>{e(st["title"])}</h3><p>{e(st["body"])}</p>' + ''.join(_path_tests(x, p) for x in xs) +
                  (('<p class="path-glinks">' + ' '.join(f'<a href="{h}">Guide: {e(t)}</a>' for h, t in gl) + '</p>') if gl else '') +
                  '</div></li>')
    cross = ''
    if pd.get('cross') and pd['cross'][1] in PATH_BY_SLUG:
        o = PATH_BY_SLUG[pd['cross'][1]]
        cross = f'<div class="path-cross"><p>{e(pd["cross"][0])} <a href="{p}{o["page"]}">{e(o["title"])}: see that path</a></p></div>'
    side_guides = _path_guides(pd.get('guides') or [g for st in pd['steps'] for g in st.get('guides', [])], p)
    side = ((f'<section class="path-side-box"><h2>Guides for this path</h2><ul>' +
             ''.join(f'<li><a href="{h}">{e(t)}</a></li>' for h, t in dict.fromkeys(side_guides)) + '</ul></section>') if side_guides else '')
    side += ('<section class="path-side-box"><h2>Other paths</h2><ul>' +
             ''.join(f'<li><a href="{p}{o["page"]}">{e(o["title"])}</a></li>' for o in PATHS if o is not pd) +
             ''.join(f'<li class="muted">{e(s["title"])} (coming later)</li>' for s in PATHS_SOON) + '</ul></section>')
    _by = guide_format.author_for(GUIDE_AUTHOR, pd.get('credential'))  # issue #1130: the path's own field only
    byline = (f'<p class="path-byline">Written by <b>{e(_by["name"])}</b>' + (f' - {e(_by["line"])}' if _by['line'] else '') + '</p>'
              if AUTHOR_LIVE else '')
    return (f'\n<section class="path-hero"><div class="wrap">{crumbs(p, [(PATHS_INDEX, "Paths"), (None, pd["title"])])}'
            f'<h1>{e(pd["h1"])}</h1><p class="lede">{e(pd["lede"])}</p>{byline}</div></section>'
            f'<div class="wrap path-body"><div class="path-main"><h2>Your exams, in order</h2><ol class="path-steps">{steps}</ol>{cross}'
            '<div class="ad-slot" data-ad="path-below"></div></div>'
            f'<aside class="path-side">{side}</aside></div>')

# Hero picker (issue #243, grouped by field in #612): choose the exam, then the state for exams with a
# state step. quiz.js sends you to that exam's state page, or to the exam's general test when that state
# (or that exam's state law) is not live yet. Exams without a state step go straight to their test and
# quiz.js hides the state question. Routes are clean URLs.
def _clean(page): return '/' + page[:-5]
_routes = {x['slug']: {'name': x['name'], 'test': _clean(x['page']),
                       'states': {s['code']: _clean(s['page']) for s in STATES if s['exam'] is x}} for x in EXAMS}
_routes.update({d['slug']: {'name': d['name'], 'test': _clean(d['page']), 'nostate': 1} for d in LIVE_SECURITIES})
if RE_BUILD and RE_NAT:
    _routes['real-estate'] = {'name': 'Real Estate', 'test': _clean(RE_TEST), 'states': {c: _clean(re_state_page(c)) for c in RE_DONE}}
for _f in FIELDS:  # issue #1071: the sample question follows the field of the visitor's last-used exam
    for _x in _f['live']:
        if _x['slug'] in _routes: _routes[_x['slug']]['field'] = _f['name']
_pick_codes = sorted({s['code'] for s in STATES}, key=lambda c: STATE_NAMES.get(c, c))
state_opts = ''.join(f'<option value="{c}">{e(STATE_NAMES.get(c, c))}</option>' for c in _pick_codes)
# Issue #1071: nothing is picked by default (quiz.js picks the visitor's last-used exam when one is saved),
# and the radios are required, so Start with nothing picked asks for an exam.
def _pick_opt(x): return (f'<label><input type="radio" name="exam" value="{x["slug"]}" required>'
                          f'<span><b>{e(x["name"])}</b><small>{e(x["pick"])}</small></span></label>')
_multi_field = sum(1 for f in FIELDS if f['live']) > 1
exam_pick = ('<fieldset class="xpick"><legend><span class="stepn" aria-hidden="true">1</span>Which exam?</legend>' +
             ''.join((f'<div class="xgroup"><p class="xgroup-h" aria-hidden="true">{e(f["name"])}</p>' if _multi_field else '') +
                     '<div class="opts">' + ''.join(_pick_opt(x) for x in f['live']) + '</div>' + ('</div>' if _multi_field else '')
                     for f in FIELDS if f['live']) +
             '</fieldset>') if len(LIVE_ENTRIES) > 1 else f'<input type="hidden" name="exam" value="{MAIN["slug"]}">'
# Hero samples: one question per field with a toggle between them. Each sample's "keep going" link
# goes to the practice test of the exam the question belongs to.
def _sample_for(field):
    if field == 'Insurance':
        q = next((q for q in GEN if q['id'] == SAMPLE_IDS['Insurance']), GEN[0] if GEN else None)
        return q and (q['id'], next((x['page'] for x in EXAMS if q['line'] in x['lines']), MAIN['page']))
    if field == 'Real Estate':
        q = next((q for q in RE_NAT if q['id'] == SAMPLE_IDS['Real Estate']), RE_NAT[0])
        return q['id'], RE_TEST
    slug = next((f['slug'] for f in REGISTRY_FIELDS if f['name'] == field and not f['legacy']), None)
    reg = [x for x in REGISTRY_EXAMS if x['live'] and x['qs'] and x['field'] == slug]
    if reg:  # a registry field (#1624): its own sample, else its first live exam's first question
        hit = next(((q['id'], x['page']) for x in reg for q in x['qs'] if q['id'] == SAMPLE_IDS.get(field)), None)
        return hit or (reg[0]['qs'][0]['id'], reg[0]['page'])
    for d in LIVE_SECURITIES:
        q = next((q for q in d['qs'] if q['id'] == SAMPLE_IDS.get(field)), None)
        if q: return q['id'], d['page']
    d = LIVE_SECURITIES[0] if LIVE_SECURITIES else None
    return d and (d['qs'][0]['id'], d['page'])
_samples = [(f['name'], s) for f in FIELDS if f['live'] for s in [_sample_for(f['name'])] if s]
sample_tabs = ('<div class="sample-tabs" role="group" aria-label="Sample question topic">' +
               ''.join(f'<button type="button" class="chip" data-sample-tab="{i}" data-field="{e(n)}" aria-pressed="{"true" if i == 0 else "false"}">{e(n)}</button>'
                       for i, (n, _) in enumerate(_samples)) + '</div>') if len(_samples) > 1 else ''
samples_html = ''.join(f'<div class="sample" data-sample="{sid}" data-next="{nxt}"{" hidden" if i else ""}></div>'
                       for i, (_, (sid, nxt)) in enumerate(_samples))
_sec_ids = {q['id'] for d in LIVE_SECURITIES for q in d['qs']}  # 63/65/66 share rows: count each once (#1800)
_reg_n = sum((sum(1 for it in x['ngn']['items'] if not it['case_id']) + 6 * len(x['ngn']['cases'])) if x.get('engine') == 'ngn'
             else len(x['qs']) + sum(len(v) for v in x['states'].values()) for x in REGISTRY_EXAMS if x['live'])
_n_questions = N_GEN + N_STATE + len(_sec_ids) + _reg_n
if RE_BUILD: _n_questions += len(RE_NAT) + sum(len(v) for v in RE_ST.values())
hero_stats = (f'<ul class="hero-stats"><li><b>{_n_questions:,}</b> practice questions</li>'
              f'<li><b>{len(LIVE_ENTRIES)}</b> {noun(len(LIVE_ENTRIES), "exam")}</li>' +
              (f'<li><b>{len(_pick_codes)}</b> state law {noun(len(_pick_codes), "jurisdiction")}</li>' if _pick_codes else '') + '</ul>')
_fields_phrase = _and(_field_names) if _field_names else 'licensing'
# Homepage version 2 (issue #1135): free strip, exam search with quick picks, top exams, field cards.
_CHECK = ('<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M5 12.5l4.5 4.5L19 7.5" '
          'fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>')
_free_strip = ''.join(f'<li>{_CHECK}{t}</li>' for t in ('Free', 'No sign-up', 'An explanation for every question'))
# #1629: phones hide the side card, so the same promises show as one line under the search box
_hero_mini = f'Free &middot; No sign-up &middot; {_n_questions:,} questions, each explained'
_field_of = {x['slug']: _f for _f in FIELDS for x in _f['live']}
_all_live = [x for _f in FIELDS for x in _f['live']]
_exam_options = ''.join(f'<option value="{e(x["name"])}" data-href="./{e(x["page"])}"></option>' for x in _all_live)
# Home exam search (audit 2026-12-09): each live exam with its other names (content/search_aliases.json), its
# single-part tests ("life insurance" opens Life only) and the field pages ("securities", "insurance"), plus the
# state names, so "texas real estate" opens that state's page. quiz.js matches against this list; anything it
# cannot place goes to exams.html?q=, which filters the list and says when nothing matched.
_SEARCH_ALIASES = {k: v for k, v in load_json('search_aliases.json').items() if not k.startswith('_')}
_search = [{'h': _clean(x['page']), 'e': 1, 'k': [x['name']] + _SEARCH_ALIASES.get(x['slug'], []),
            'st': _entry_state_urls(_field_of[x['slug']], x)} for x in _all_live]
for _x in _all_live:
    for _u, _t in _x.get('parts') or []:
        _b = _t[:-5].lower() if _t.endswith(' only') else _t.lower()
        _search.append({'h': _clean(_u), 'k': [f'{_b} insurance', f'{_b} only', f'{_b} insurance only']})
for _fam in REGISTRY_FAMILIES:  # #1792: endorsement tests (hazmat, tank...) are searchable by name
    if _fam['live']:
        for _x in _fam_members(_fam):
            if _fam_ready(_fam, _x):
                _search.append({'h': _clean(_x['page']), 'e': 1, 'k': [_x['name']] + _SEARCH_ALIASES.get(_x['slug'], []), 'st': {}})
for _f in FIELDS:
    if _f['slug'] in FIELD_PAGES and _f['slug'] in _SEARCH_ALIASES:
        _search.append({'h': _clean(FIELD_PAGES[_f['slug']]), 'k': [_f['name']] + _SEARCH_ALIASES[_f['slug']]})
search_attr = e(json.dumps({'x': _search, 'st': STATE_NAMES}, ensure_ascii=True, separators=(',', ':')))
_quick_picks = ''.join(f'<a class="chip" href="{e(x["page"])}">{e(x["name"])}</a>' for x in TOP_EXAMS[:4])
_top_cards = ''.join(
    f'<a class="top-card" href="{e(x["page"])}"><span class="top-field">{e(_field_of[x["slug"]]["name"])}</span>'
    f'<span class="top-name">{e(x["name"])}</span><span class="top-desc">{e(x["desc"])}</span>'
    f'<span class="top-go">Start practice test</span></a>' for x in TOP_EXAMS)
def _field_card(f):
    n = len(f['live'])
    names = ', '.join(x['name'] for x in f['live'])
    return (f'<a class="field-card" href="exams.html#{f["slug"]}-exams"><span class="field-card-top">{field_icon(f["icon"])}'
            f'<span class="field-count">{plural(n, "exam")}</span></span><span class="field-name">{e(f["name"])}</span>'
            f'<span class="field-exams">{e(names)}</span><span class="field-note">{e(f["note"])}</span>'
            f'<span class="field-go">See {e(f["name"])} exams</span></a>')
_field_cards = ''.join(_field_card(f) for f in FIELDS if f['live'])
# Homepage version 3 (issue #1393, Trevor approved the design 2026-12-07): one exam directory (a card per
# field, a row per exam) replaces Top exams, Browse by field, the exam + state picker and the insurance
# state table. Rows of state exams carry data-state-href, so state.js opens the remembered state's page.
_TOP_RANK = {x['slug']: i for i, x in enumerate(TOP_EXAMS)}
DIR_ROWS_MAX = 3  # a field with more live exams shows its top three, then one "N more" row
_ROW_GO = '<span class="dir-go" aria-hidden="true">&#8594;</span>'
def _dir_row(f, x):
    count = re.sub(r' \+ state law$', '', x['pick'])
    law = (' + <span data-state-show hidden></span><span data-field-nostate>state</span> law' if x.get('state_step') else '')
    urls = _routes.get(x['slug'], {}).get('states') or {}
    rx = next((r for r in REGISTRY_EXAMS if r['slug'] == x['slug'] and r['kind'] == 'state-run'), None)
    if not urls and rx:  # same page names as _reg_state_page further down
        urls = {c: f"/states/{slugify(STATE_NAMES[c])}-{rx['slug']}-practice-exam" for c in rx['states']}
    sh = f" data-state-href='{e(json.dumps(urls, separators=(',', ':')))}'" if urls else ''
    # #1629: a field whose only exam has the field's own name (Real Estate / Real Estate) gets a short row label
    label = 'Practice test' if len(f['live']) == 1 and x['name'].lower() == f['name'].lower() else x['name']
    return (f'<a class="dir-row" href="{e(x["page"])}"{sh}><span><span class="dir-name">{e(label)}</span>'
            f'<span class="dir-meta">{count}{law}</span></span>{_ROW_GO}</a>')
def _dir_card(f):
    xs = sorted(f['live'], key=lambda x: _TOP_RANK.get(x['slug'], 99))
    shown, rest = (xs, []) if len(xs) <= DIR_ROWS_MAX + 1 else (xs[:DIR_ROWS_MAX], xs[DIR_ROWS_MAX:])
    more = (f'<a class="dir-row" href="{e(FIELD_PAGES.get(f["slug"], "exams.html"))}"><span>'
            f'<span class="dir-name">{plural(len(rest), "more exam")}</span>'
            f'<span class="dir-meta">{e(", ".join(x["name"] for x in rest))}</span></span>{_ROW_GO}</a>') if rest else ''
    head = (f'<a class="dir-head" href="{e(FIELD_PAGES.get(f["slug"], "exams.html"))}">{field_icon(f["icon"], 20)}'
            f'<h3>{e(f["name"])}</h3></a>')
    return f'<div class="dir-card">{head}' + ''.join(_dir_row(f, x) for x in shown) + more + '</div>'
_dir_cards = ''.join(_dir_card(f) for f in FIELDS if f['live'])
# #1534: past five fields the cards no longer fit one laptop row, so they split into even rows (six: three and three)
# rather than leaving one card alone on a second row.
_dir_n = sum(1 for f in FIELDS if f['live'])
_dir_grid_attr = f' style="--dir-cols:{-(-_dir_n // 2)}"' if _dir_n > 5 else ''
_dir_state_note = ('<p class="dir-note"><span data-field-state hidden>Testing somewhere else? '
                   '<button type="button" class="linklike" data-state-open>Change your state</button> or </span>'
                   '<span data-field-nostate>Testing in a state? <button type="button" class="linklike" data-state-open>Pick your state</button> or </span>'
                   '<a href="states.html">browse exams by state</a>.</p>') if any(x.get('state_step') for x in LIVE_ENTRIES) else ''
def _path_line(pd):
    words = {'>': 'then', '=': ':', '+': 'plus'}
    return ' '.join(words.get(c, c) for row in pd.get('chips', [])[:1] for c in row).replace(' :', ':')
_path_tiles = ''.join(
    f'<a class="hpath" href="{pd["page"]}"><span class="hpath-h">{e(pd["title"])}</span>'
    f'<span class="hpath-seq">{e(_path_line(pd))}</span><span class="hpath-go"><span class="hpath-gt">See the path </span>&#8594;</span></a>' for pd in PATHS)
_paths_soon = (('<p class="dir-note">' + ' '.join(f'{e(sp["title"])}: path coming later.' for sp in PATHS_SOON) + '</p>') if PATHS_SOON else '')
_TOOL_SVG = {
    'cards': '<rect x="3" y="6" width="14" height="12" rx="2"/><path d="M7 3h12a2 2 0 0 1 2 2v10"/>',
    'sheet': '<path d="M6 3h9l4 4v14H6z"/><path d="M9 12h7M9 16h7"/>',
    'plan': '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    'book': '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 21V5"/>',
    'clock': '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    'chart': '<path d="M4 20V10M10 20V4M16 20v-8M22 20H2"/>'}
_tools = ([('flashcards/index.html', 'cards', 'Flashcards', 'Key terms for every exam')] if FC_LIVE else []) + \
         ([('cheat-sheets/index.html', 'sheet', 'Cheat sheets', 'One printable page each')] if CHEAT_SHEETS else []) + \
         [('study-plan.html', 'plan', 'Study plan', 'Day by day to your test date')] + \
         ([('glossary/index.html', 'book', 'Glossary', 'Look up any term')] if FC_LIVE else []) + \
         ([(PASS_RATES_PAGE, 'chart', 'Pass rates', 'How many people pass each exam')] if GUIDES_LIVE else []) + \
         ([(RETAKE_PAGE, 'clock', 'Retake rules', 'Wait times if you need a second try')] if GUIDES_LIVE else [])
_tool_tiles = ''.join(
    f'<a class="tool-tile" href="{h}"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{_TOOL_SVG[i]}</svg>'
    f'<span class="tool-name">{e(t)}</span><span class="tool-desc">{e(d)}</span></a>' for h, i, t, d in _tools)
def home_guides_list():
    rows = [(g, h, t) for g, items in HOME_GUIDES for h, t in
            [(h, t) for sl, t in items for h in [_home_guide_href(sl)] if h][:2]]
    if not rows: return ''
    return ('<div class="home-guides-col"><h2>Guides</h2><p class="sub">Plain-English help from picking an exam to getting licensed.</p>'
            '<ul class="hguides">' + ''.join(f'<li><a href="{h}"><span class="hguide-f">{e(g)}</span><span class="hguide-t">{e(t)}</span></a></li>'
                                             for g, h, t in rows) +
            '</ul><p class="hsec-foot"><a class="hsec-more" href="guides/index.html">See all licensing exam guides</a></p></div>')
HOME_FAQS_SHOWN = 6
_faq_top, _faq_rest = home_faqs[:HOME_FAQS_SHOWN], home_faqs[HOME_FAQS_SHOWN:]
body = body_template('home.html',
    routes_attr=e(json.dumps(_routes, ensure_ascii=True, separators=(',', ':'))),
    hero_eyebrow=e(f'Free practice for {_fields_phrase} licenses'),
    hero_stats=hero_stats, hero_mini=_hero_mini, free_strip=_free_strip, exam_options=_exam_options, search_attr=search_attr, quick_picks=_quick_picks,
    dir_cards=_dir_cards, dir_grid_attr=_dir_grid_attr, dir_state_note=_dir_state_note, path_tiles=_path_tiles, paths_soon=_paths_soon,
    tool_tiles=_tool_tiles, sample_tabs=sample_tabs, samples_html=samples_html,
    home_guides=home_guides_list(),
    home_faqs_top=faq_html(_faq_top),
    home_faqs_more=(f'<details class="faq-more"><summary>More questions ({len(_faq_rest)})</summary>'
                    f'<div class="faq-grid">{faq_html(_faq_rest)}</div></details>') if _faq_rest else '',
    home_author=('<section class="hsec home-author">' + author_box('', 64, 'Who built this',
        'I built Pass the License because good, free practice questions were hard to find when I was studying.', 'about.html#author') + '</section>') if AUTHOR_LIVE else '')
_all_names = [x['name'] for x in LIVE_ENTRIES]
FILES['index.html'] = page('index.html', ttl('Free Licensing Exam Practice Tests'),
    # Issue #970: written by hand to fit in search results; the exam names are on the page itself.
    (lambda d: d if len(d) <= DESC_MAX else f'Free license and permit practice tests: {_n_questions:,} questions with explanations, '
               'state law, timed exams, flashcards and cheat sheets.')(  # four fields no longer fit (#1205)
        f'Free {_fields_phrase} license practice tests: {_n_questions:,} questions with explanations, '
        'state law, timed exams, flashcards and cheat sheets.'),
    body, 'index.html', [
        {'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'Pass the License', 'url': SITE + '/'},
        {'@context': 'https://schema.org', '@type': 'Organization', 'name': 'Pass the License', 'url': SITE + '/',
         'logo': SITE + '/assets/logo-512.png',
         'parentOrganization': {'@type': 'Organization', 'name': 'Blackwater Digital Solutions'}},
        faq_schema(home_faqs)])

# ---------------------------------------------------------------- career path hubs (issue #1066)
for _pd in PATHS:
    _xs = [x['name'] for st in _pd['steps'] for x in _path_exams(st.get('exams', []))]
    FILES[_pd['page']] = page(_pd['page'], fit_title(f"{_pd['h1']}: Exams in Order and Free Practice", f"{_pd['h1']}: Exams and Practice"),
        f"{_pd['lede']} Free practice for the {_and(list(dict.fromkeys(_xs)))}.", path_hub(_pd), PATHS_INDEX,
        [crumb_schema([(PATHS_INDEX, 'Paths'), (_pd['page'], _pd['title'])])])
if PATHS:
    FILES[PATHS_INDEX] = page(PATHS_INDEX, ttl('Licensing Career Paths: Which Exams You Need'),
        'Pick a career, from insurance agent to financial advisor, investment adviser or real estate agent, and see which licensing exams you need and in what order.',
        '\n<section class="path-hero"><div class="wrap">' + crumbs('../', [(None, 'Paths')]) +
        '<h1>Pick your career path</h1><p class="lede">Each path lists the exams you need, in the usual order, with free practice and guides for each one.</p>'
        '</div></section><div class="wrap path-index">' + path_cards('../') + '<div class="ad-slot" data-ad="paths-below"></div></div>', PATHS_INDEX, [crumb_schema([(PATHS_INDEX, 'Paths')])])

# ---------------------------------------------------------------- exam + line practice tests
def test_faqs(x):
    f = FAQS['test']
    fk = dict(exam_name=x['name'], exam_name_lower=x['name'].lower())
    return [(f[0]['q'], f[0]['a']),
            (f[1]['q'], fill(f[1]['a_with_states'] if x['states'] else f[1]['a_no_states'], **fk)),
            (f[2]['q'], f[2]['a']),
            (f[3]['q'], f[3]['a'])]
def study_rail(p, x, lines=None):
    """Desktop shortcuts use the same published state/topic registry as the page."""
    states = sorted([s for s in STATES if s['exam'] is x], key=lambda s: s['name'])
    picker = ''
    if states:
        options = ''.join(f'<option value="{p}{st["page"]}" data-state-code="{st["code"]}">{e(st["name"])}</option>' for st in states)
        picker = (f'<form data-rail-state-form><label for="rail-state">Practice for your state</label>'
                  f'<select id="rail-state" required><option value="">Choose your state</option>{options}</select>'
                  '<button class="btn ghost" type="submit">Go to state practice</button></form>')
    topics = ''.join(f'<li><a href="{p}topics/{t["slug"]}.html">{e(t["sec"])}</a></li>'
                     for t in TOPICS if t['line'] in (lines or x['lines']))
    plan = f'<p class="rail-plan"><a href="/study-plan?exam={x["slug"]}">Build a study plan</a></p>'
    return picker + f'<nav aria-label="Study topics"><h2>Study topics</h2><ul>{topics}</ul></nav>' + plan


def securities_rail(d, p=''):
    links = ''.join(f'<li><a href="{p}{path}">{e(k)}: {e(d["functions"][k]["name"])}</a></li>'
                    for k, path in d['function_pages'].items())
    plan = f'<p class="rail-plan"><a href="/study-plan?exam={d["slug"]}">Build a study plan</a></p>'
    return f'<nav aria-label="Exam sections"><h2>Study sections</h2><ul>{links}</ul></nav>' + plan + tax_rail(d['slug'], p)


INS_ICON = field_icon(next(f['icon'] for f in REGISTRY_FIELDS if f['slug'] == 'insurance'))
def ins_topics(lines):
    """Weak spot names for an insurance page: its general topics. The insurance quiz can practice one general topic
    (data-sec) but not one state law topic, so state topics are left out of weak spots rather than offer a Practice
    link that cannot narrow the test."""
    return {q['sec']: q['sec'] for q in GEN if q['line'] in lines and q.get('sec')}


# Issue #1760 phase 3: the life, health, property and casualty pages repeated the combined page almost word for word.
# Each now has its own intro, exam facts by state (from the sourced state facts) and questions.
SINGLE_LINE = load_json('single_line_tests.json')
SINGLE_NOUN = {'Life': 'life', 'Health': 'health', 'Property': 'property', 'Casualty': 'casualty'}

def single_line_parts(x, line, tops):
    """(lede, blocks before the topic list, blocks after it, faqs) for one single-line insurance test."""
    d, noun, lp = SINGLE_LINE[line], SINGLE_NOUN[line], x['lp']
    cnt = {t['sec']: t['n'] for t in tops}
    big = max(tops, key=lambda t: t['n'])
    states = {c: v for c, v in d['states'].items() if (x['slug'], c) in FACTS}
    fk = dict(n=lp[line]['n'], top=big['sec'], topn=big['n'], k=len(states),
              annuities=cnt.get('Annuities', 0), medicare=cnt.get('Medicare, Medicaid, and LTC', 0),
              homeowners=cnt.get('Homeowners Policies', 0), endorse=cnt.get('Homeowners Endorsements', 0),
              auto=sum(cnt.get(s, 0) for s in ('Personal Auto Policy', 'Auto Physical Damage', 'Commercial Auto', 'Uninsured Motorists')))
    faqs = [(f['q'], f['a'].format(**fk)) for f in d['faqs']]
    other = next(l for l in x['lines'] if l != line)
    before = (f'<section class="block narrow prose" id="who-for"><h2>Who this {noun} test is for</h2><p>{e(d["lead"].format(**fk))}</p>'
              f'<p>Need the other half? Take the <a href="{lp[other]["page"]}">{e(SINGLE_NOUN[other])} practice test</a>, or the '
              f'<a href="{x["page"]}">combined {e(x["name"].lower())} test</a>.</p></section>')
    page_of = {s['code']: s for s in STATES if s['exam'] is x}
    rows = ''
    for c in sorted(states, key=lambda c: STATE_NAMES[c]):
        q, t = states[c]
        srcs = {}  # the fact each column comes from; a few states give questions and time in two facts
        for col in filter(None, (q, t)):
            nums = set(re.findall(r'\d+(?:\.\d+)?', col))
            f = next((f for f in FACTS[(x['slug'], c)]['facts'] if f['label'] in ('Exam length', 'Exam format', 'Questions', 'Passing score')
                      and nums <= set(re.findall(r'\d+(?:\.\d+)?', f['value']))), None)
            if not f:
                raise SystemExit(f'single_line_tests.json {line} {c}: "{col}" is not in the state facts')
            srcs[f['url']] = f['source']
        name = f'<a href="{page_of[c]["page"]}">{e(STATE_NAMES[c])}</a>' if c in page_of else e(STATE_NAMES[c])
        rows += (f'<tr><th scope="row">{name}</th><td data-label="Questions">{e(q or "Not listed")}</td><td data-label="Time">{e(t or "Not listed")}</td>'
                 f'<td data-label="Source">' + '; '.join(f'<a href="{e(u)}" target="_blank" rel="nofollow noopener">{e(n)}</a>' for u, n in srcs.items()) + '</td></tr>')
    after = (f'<section class="block" id="exam-length"><h2>How long the {noun} exam is when you take it alone</h2>'
             f'<p class="sub">{len(states)} states whose official exam pages or handbooks give {noun}-only details. A state that is not listed may still offer '
             f'a {noun}-only exam: we list only what we could confirm.</p>'
             f'<table class="rtable prt"><caption>{e(line)}-only producer exam by state.</caption><thead><tr><th scope="col">State</th><th scope="col">Questions</th>'
             f'<th scope="col">Time</th><th scope="col">Source</th></tr></thead><tbody>{rows}</tbody></table>'
             '<p class="note">Most exams also add a few unscored questions. Passing scores and fees are on each state page. Confirm with your exam provider before you book.</p></section>')
    return d['lede'].format(**fk), before, after, faqs


def test_page(fname, x, lines, label, h1, title, desc, intro):
    tops = [t for t in TOPICS if t['line'] in lines]
    link = lambda t: f'<a href="topics/{t["slug"]}.html">{e(t["sec"])}<span>{plural(t["n"], "question")}</span></a>'
    if len(lines) > 1:  # issue #244: combined pages keep their Life/Health or Property/Casualty grouping
        tlinks = ''.join(f'<div class="tgroup"><h3>{e(l)}</h3><div class="tlist">{"".join(link(t) for t in tops if t["line"] == l)}</div></div>'
                         for l in lines if any(t['line'] == l for t in tops))
    else:
        tlinks = '<div class="tlist">' + ''.join(link(t) for t in tops) + '</div>'

    states_block = (f'''<section class="block"><h2>Practice for your state</h2><p class="sub">State pages mix these questions with that state's insurance laws.</p>{state_quick('', x)}</section>''' if x['states'] else
                    f'''<section class="block"><h2>State law</h2>{state_soon('', x)}</section>''')
    base_faqs, _before, _after = test_faqs(x), '', ''
    if len(lines) == 1 and lines[0] in x['lp']:
        intro, _before, _after, base_faqs = single_line_parts(x, lines[0], tops)
    fc = _fc_page(x['slug'])  # flashcards from the exam page itself, like the securities hubs
    # #1643: link the exam's own glossary (glossary/<deck slug>), not only the glossary index
    _gl = f"glossary/{fc[len('flashcards/'):]}" if fc else ''
    fc_note = (f'<p class="note">Prefer short cards? <a href="{fc}">Study {e(x["name"])} flashcards</a> or look a word up in the '
               f'<a href="{_gl}">{e(x["name"])} glossary</a>.</p>') if fc else ''
    if len(lines) > 1 and x['lp']:  # #1643: the combined hub links its single-line tests in the page, not only the footer
        _pl = [f'<a href="{v["page"]}">{e(l)} only</a>' for l, v in x['lp'].items()]
        fc_note = (f'<p class="note">Taking only one part of the exam? Practice {" or ".join(_pl)}.</p>') + fc_note
    fc_rail = (f'<nav aria-label="Flashcards"><h2>Flashcards</h2><ul><li><a href="{fc}">{e(x["name"])} flashcards</a></li></ul></nav>') if fc else ''
    cs = cheat_page(x['slug'])  # issue #850
    if cs:
        _tp = cheat_topics(x['slug'])  # topic sheets (#1014)
        fc_note += (f'<p class="note cs-link">Want the key facts on paper? <a href="{cs}">Print cheat sheet</a>' +
                    (' or a topic sheet: ' + ', '.join(f'<a href="{t["page"]}">{e(t["title"])}</a>' for t in _tp) if _tp else '') + '</p>')
        fc_rail += (f'<nav aria-label="Cheat sheet"><h2>Cheat sheet</h2><ul><li><a href="{cs}">Print cheat sheet</a></li>' +
                    ''.join(f'<li><a href="{t["page"]}">{e(t["title"])}</a></li>' for t in _tp) + '</ul></nav>')
    # Issue #1140: insurance builds on the shared exam page (exam_shell): shield icon, the insurance byline, Your
    # progress and Your weak spots, then its own sections and side column, unchanged.
    _quiz = (f'<div class="quiz" id="practice" data-quiz data-exam="{x["slug"]}" data-lines="{e(",".join(lines))}" data-states="{",".join(x["states"])}"'
             f'{pace_attr(x)}{pass_map_attr(x)} data-title="Build your {e(label.lower())} test"><p class="quiz-loading" role="status">Loading practice test... '
             'If it does not open, <a href="">reload this page</a>.</p><noscript><p class="note">Turn on JavaScript to take the practice test, or scroll '
             'down to study the questions.</p></noscript></div>')
    _blocks = (_before + states_block + '<section class="block"><h2>Study one topic at a time</h2><p class="sub">Each topic page has every question with its '
               f'answer, plus a quiz for just that section.</p>{tlinks}{fc_note}{compare_note(x["slug"])}</section>' + _after +
               f'<section class="block narrow"><h2>{"About this practice test" if not _before else e(lines[0]) + " exam questions"}</h2>{faq_html(base_faqs)}</section>')
    body = exam_shell('', field_crumb('insurance') + [(None, label)], INS_ICON, h1, intro, field_byline('insurance'), x['slug'], '',
        ins_topics(lines), _quiz, _blocks, rail=study_rail('', x, lines) + fc_rail + tax_rail(x['slug'] if 'Life' in lines else ''),
        hero_side=hero_side([(sum(t['n'] for t in tops), 'general questions'), (len(x['states']), 'state exams')]))
    FILES[fname] = page(fname, title, desc, body, '', [crumb_schema(field_crumb('insurance') + [(fname, label)]), faq_schema(base_faqs)])

for x in EXAMS:
    test_page(x['page'], x, x['lines'], x['name'], f"{sentence(x['name'])} insurance practice test",
              ttl(f"Free {x['name']} Insurance Practice Test"),
              f"Free {x['name'].lower()} insurance license practice test with {plural(x['n'], 'exam-style question')} and explanations{', plus state law questions' if x['states'] else ''}. Practice mode, timed exams, and score by topic.",
              f"{plural(x['n'], 'exam-style question')} across every {x['name'].lower()} topic, each with an explanation." +
              (" Add your state's law questions to practice the way the real exam is built." if x['states'] else f" {x['name']} state law questions are coming soon."))
    for l, v in x['lp'].items():
        test_page(v['page'], x, [l], v['title'], f"{v['title'].lower().capitalize()} practice test",
                  ttl(f"Free {v['title']} Exam Practice Test"),
                  f"Free {v['title'].lower()} license practice test. {plural(v['n'], 'exam-style question')} with answers and explanations.",
                  '')  # the intro comes from single_line_tests.json

# Securities use the existing quiz engine without insurance-only state and topic flows.
# NASAA_PATHS_PAGE is defined near RETAKE_PAGE (the home page links to it before it is built).
# Hub page (issue #436): exam facts, function breakdown and FAQs come from content/exams.json.
def securities_function_links(d):
    out = ''
    for k, f in d['functions'].items():
        n = sum(q['sec'] == k for q in d['qs'])
        inner = f'{e(k)}: {e(f["name"])}<span>{f["count"]} on the exam, {plural(n, "practice question")}</span>'
        href = d.get('function_pages', {}).get(k)
        if not href and d.get('shared_bank'):
            inner += f'<span>Section practice opens at {plural(f["count"], "verified question")}.</span>'
        out += f'<a href="{href}">{inner}</a>' if href else f'<div class="fn">{inner}</div>'
    return out

def securities_facts(d):
    rows = [('Questions', f"{d['questions']} scored plus {d['unscored']} unscored"),
            ('Time', f"{d['minutes'] // 60} hour {d['minutes'] % 60} minutes" if d['minutes'] % 60 else f"{d['minutes'] // 60} hours"),
            ('Passing score', f"{d['passing_count']} of {d['questions']} scored questions" if d.get('passing_count') else str(d['passing_score'])),
            ('Fee', d.get('fee', '')),
            ('Corequisite', f"{d['corequisite']} (pass both to be registered)" if d.get('corequisite') else ''),
            ('Sponsorship', d.get('sponsorship', 'Required. You must be associated with a FINRA member firm.')),
            ('Registration', d.get('registration_note', ''))]
    out = ''.join(f'<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>' for k, v in rows if v)
    if d.get('permits'):
        out += '<div><dt>What it lets you sell</dt><dd><ul>' + ''.join(f'<li>{e(x)}</li>' for x in d['permits']) + '</ul></dd></div>'
    return out

def securities_study_links(d, p='', section=None):
    """Link only published decks; numeric section keys match shared card topics."""
    fd = next((fd for fd in FC_LIVE if fd['slug'] == d['slug']), None)
    if not fd:
        return ''
    topic = next((t for t in fd['topics'] if t['key'] == slugify(section or '')), None)
    card_link = (f'<a class="btn ghost" href="{p}flashcards/{d["slug"]}.html'
                 f'{"#topic=" + topic["key"] if topic else ""}">'
                 f'{"Flashcards for this section" if section and topic else d["name"] + " flashcards"}</a>')
    if section and not topic:
        card_link = ''
    glossary_url = (f"/glossary/securities?exam={d['prefix']}" if d.get('shared_bank')
                    else f'{p}glossary/securities.html')
    cs = cheat_page(d['slug']) if section is None else ''  # issue #850: the exam hub only
    cs_link = f'<a class="btn ghost" href="{p}{cs}">Print cheat sheet</a>' if cs else ''
    _tp = cheat_topics(d['slug']) if cs else []  # topic sheets (#1014)
    tp_note = ('<p class="note cs-link">Topic cheat sheets: ' + ', '.join(f'<a href="{p}{t["page"]}">{e(t["title"])}</a>' for t in _tp) + '</p>') if _tp else ''
    return (f'<div class="actions">{card_link}'
            f'<a class="btn ghost" href="{glossary_url}">Securities glossary</a>{cs_link}</div>{tp_note}')

for d in LIVE_SECURITIES:
    spec = {k: d[k] for k in ('name', 'questions', 'minutes', 'passing_score', 'functions', 'source_url')}
    spec['section_label'] = d.get('section_label', 'function')
    if d.get('passing_count'):
        spec['passing_count'] = d['passing_count']
    faqs = [(f['q'], f['a'], f.get('source', ''), f.get('url', '')) for f in d.get('faqs', [])]
    vd = datetime.date.fromisoformat(d['verified'])
    # Issue #1139: securities builds on the shared exam page (exam_shell, templates/exam.html): chart icon, the
    # securities byline, Your progress and Your weak spots, then its own sections and side column, unchanged.
    vd_iso, vd_label = vd.isoformat(), f"{vd.strftime('%B')} {vd.day}, {vd.year}"
    _sl = d.get('section_label', 'function')
    _sd = 'outline sections' if d.get('section_label') == 'section' else 'job functions'
    _score_note = ('A practice result is not an official exam result or a guarantee of passing.' if d.get('passing_count')
                   else "Our raw percentage is not the same as FINRA's scaled score.")
    _enroll = ('Check the official enrollment instructions before registering.' if d.get('section_label') == 'section'
               else 'Confirm with your firm before you register.')
    _path_guide = compare_note(d['prefix'])  # #1760: the 63/65/66 guide covers the old paths page
    _s24 = next((x for x in LIVE_SECURITIES if x['prefix'] == 'S24'), None)
    if d['prefix'] == 'S7' and _s24:  # #1220: the next step for reps moving into supervision
        _path_guide += (f'<p class="note">Moving into supervision? The <a href="{_s24["page"]}">Series 24</a> general securities principal exam '
                        'pairs with the SIE and Series 7 for the General Securities Principal registration.</p>')
    _s57 = next((x for x in LIVE_SECURITIES if x['prefix'] == 'S57'), None)
    if d['prefix'] == 'S57' and _s24:  # #1346: the principal path for traders
        _path_guide += (f'<p class="note">Moving into supervision? The <a href="{_s24["page"]}">Series 24</a> exam '
                        'pairs with the SIE and Series 57 for the Securities Trader Principal registration.</p>')
    if d['prefix'] == 'S24' and _s57:  # #1346: the trader path to the Series 24
        _path_guide += (f'<p class="note">Supervising traders? The Securities Trader Principal registration pairs the Series 24 '
                        f'with the SIE and the <a href="{_s57["page"]}">Series 57</a>.</p>')
    if d['prefix'] in ('S9', 'S10'):  # #1683: the two halves of one registration; link the other once it is live
        _pair = next((x for x in LIVE_SECURITIES if x['prefix'] == ('S10' if d['prefix'] == 'S9' else 'S9')), None)
        if _pair:
            _path_guide += (f'<p class="note">The General Securities Sales Supervisor registration needs both the Series 9 and the '
                            f'Series 10. Practice the other half: <a href="{_pair["page"]}">{e(_pair["name"])}</a>.</p>')
    _nm = e(d['name'])
    _quiz = (f'<div class="quiz" id="practice" data-quiz data-exam="{d["slug"]}" data-lines="{_nm}" data-securities="{e(json.dumps(spec, separators=(",", ":")))}" '
             f'data-title="Build your {_nm} test"><p class="quiz-loading" role="status">Loading practice test... If it does not open, <a href="">reload this page</a>.</p>'
             '<noscript><p class="note">Turn on JavaScript to take the practice test.</p></noscript></div>')
    # #1760 phase 4: an exam with an `intro` in exams.json answers "what is this exam" directly, above the facts table.
    _blocks = (f'<section class="block narrow" id="exam-facts"><h2>The {_nm} exam at a glance</h2>'
               + (f'<p class="lead">{e(d["intro"])}</p>' if d.get('intro') else '') + f'<dl class="facts">{securities_facts(d)}</dl>'
               f'<p class="note">Exam facts checked on <time datetime="{vd_iso}">{vd_label}</time> against the <a href="{e(d["source_url"])}" target="_blank" rel="noopener">official exam page</a> '
               f'and <a href="{e(d["outline_url"])}" target="_blank" rel="noopener">content outline</a>. {_enroll}</p>{_path_guide}</section>'
               f'<section class="block narrow" id="sections"><h2>What the exam covers</h2><p class="sub">The exam is split into {len(d["functions"])} {_sd}. '
               'Our full practice exam takes as many questions from each one as the real exam does.</p>'
               f'<div class="tlist fnlist">{securities_function_links(d)}</div>{securities_study_links(d)}</section>'
               '<section class="block narrow prose" id="how-to-use"><h2>How to use this practice</h2><p>Start with short sets to learn the material. '
               'Every question has an explanation and a link to the rule or official page it comes from. When you are scoring well, take the full '
               f'{d["questions"]}-question exam with the {d["minutes"]}-minute timer. Your results break down by {e(_sl)} so you can see where to study next.</p>'
               f'<p>The real exam also has {d["unscored"]} unscored questions mixed in. Our full set leaves those out. {_score_note}</p>'
               '<p>Independent study material. Pass the License is not affiliated with FINRA.</p></section>'
               f'<section class="block narrow" id="faqs"><h2>{_nm} FAQs</h2>{faq_html(faqs)}</section>')
    _topics = {k: v['name'] for k, v in d['functions'].items()}
    _pass = round(d['passing_score']) if isinstance(d.get('passing_score'), (int, float)) else ''
    body = exam_shell('', field_crumb('securities') + [(None, d['name'])],
        field_icon(next(f['icon'] for f in REGISTRY_FIELDS if f['slug'] == 'securities')), f"{d['name']} practice test",
        f"{len(d['qs'])} independent practice questions with explanations and sources. Take a full exam weighted like the real one, or a short set to warm up.",
        field_byline('securities'), d['slug'], _pass, _topics, _quiz, _blocks, rail=securities_rail(d),
        outlines=[{k: v['count'] for k, v in d['functions'].items()}],
        hero_side=hero_side([(d['questions'], 'questions on the exam'), (d['minutes'], 'minutes'), (len(d['qs']), 'practice questions')]))
    FILES[d['page']] = page(d['page'], ttl(f"Free {d['name']} Practice Test"),
        f"Free {d['name']} practice test: full {d['questions']}-question exams weighted like the real one, a {d['minutes']}-minute timer, "
        f"scores by {d.get('section_label', 'function')} and an explanation for every answer.",
        body, 'exams.html', [crumb_schema(field_crumb('securities') + [(d['page'], d['name'])]), faq_schema(faqs)])

# NASAA paths page (issue #770) merged into guides/series-63-vs-series-65-vs-series-66 by #1760; the old URL 301s there.

# Securities function pages (issue #437) reuse the topic-page layout with sources shown on every question.
for d in LIVE_SECURITIES:
    pages = list(d['function_pages'].items())
    spec = {k: d[k] for k in ('name', 'questions', 'minutes', 'passing_score', 'functions', 'source_url')}
    spec['section_label'] = d.get('section_label', 'function')
    if d.get('shared_bank'):
        spec['shared_bank'] = True
    if d.get('passing_count'):
        spec['passing_count'] = d['passing_count']
    for i, (k, fname) in enumerate(pages):
        f = d['functions'][k]
        next_link = ''
        if len(pages) > 1 or not d.get('shared_bank'):
            nk, nf = pages[(i + 1) % len(pages)]
            next_label = e(f"{nk}: {d['functions'][nk]['name']}")
            next_link = f'<a class="btn" href="../{nf}">Next: {next_label}</a>'
        qs = [q for q in d['qs'] if q['sec'] == k]
        label = f"{k}: {f['name']}"
        body = body_template('securities_function.html', p='../',
            crumbs=crumbs('../', field_crumb('securities') + [(d['page'], d['name']), (None, label)]),
            name=e(d['name']), section_prefix=' section' if d.get('section_label') == 'section' else '',
            section_label=e(d.get('section_label', 'function')), key=e(k), fname=e(f['name']), fname_lower=e(f['name'].lower()), blurb=e(f.get('blurb', '')), slug=d['slug'],
            spec=e(json.dumps(spec, separators=(',', ':'))), count=len(qs), scored=f['count'], total=d['questions'],
            study_list=study_list(qs), next_link=next_link,
            hub=d['page'], study_links=securities_study_links(d, '../', k), rail=securities_rail(d, '../'))
        _short = f.get('short', f['name'])  # issue #970: a shorter outline label for the title and description
        _desc = f"{len(qs)} free {d['name']} practice questions on {f['name'].lower()}, with answers, explanations and official sources."
        if len(_desc) > DESC_MAX: _desc = f"{len(qs)} free {d['name']} practice questions on {_short.lower()}, with answers, explanations and official sources."
        FILES[fname] = page(fname, fit_title(f"{d['name']} {k} Practice Questions: {f['name']}", f"{d['name']} {k} Practice Questions: {_short}"),
            _desc,
            body, 'topics.html', [crumb_schema(field_crumb('securities') + [(d['page'], d['name']), (fname, label)])])

# ---------------------------------------------------------------- real estate section (#918)
# Built only when REAL_ESTATE_LIVE is on, or for a local preview (PTL_PREVIEW_RE=1). Shared copy says
# "entry-level license"; each state page uses the state's own license name and exam shape from
# content/real_estate_exams.json. National questions carry both vendor outlines; site/src/re-vendor.js
# picks the reader's. Preview pages are noindex and stay out of the sitemap.
RE_PAGES = []
def _re_outline_lists():
    out = ''
    for vendor, table in (('Pearson VUE', realestate.PEARSON), ('PSI', realestate.PSI)):
        mix = realestate.section_mix(vendor)
        rows = ''.join(f'<div class="fn">{e(k)}. {e(nm)}<span>{plural(mix[k], "question")} of 80</span></div>' for k, (nm, _) in table.items())
        out += f'<h3>{vendor} outline</h3><div class="tlist fnlist">{rows}</div>'
    return out

def _re_minutes(m):
    if not m: return ''
    h, r = divmod(int(m), 60)
    return (f'{h} hour{"s" if h != 1 else ""}' if h else '') + (f' {r} minutes' if r else '') if h else f'{r} minutes'

def _re_exam_line(d):
    if d['shape'] == 'Single state exam':
        by = 'the state' if d['vendor'] == 'State-run' else d['vendor']
        return f"Single state exam given by {by}"
    return f"National + state, given by {d['vendor']}"

def _re_study_buttons(p):
    fd = next((d for d in FC_DECKS if d.get('re') and d['cards']), None)
    if not fd: return ''
    return (f'<a class="btn ghost" href="{p}flashcards/real-estate.html">Real estate flashcards</a>'
            f'<a class="btn ghost" href="{p}glossary/real-estate.html">Real estate glossary</a>' +
            (f'<a class="btn ghost" href="{p}{cheat_page("real-estate")}">Print cheat sheet</a>' if cheat_page('real-estate') else ''))

def _re_source_label(url):
    host = re.sub(r'^https://(www\d?\.)?', '', url).split('/')[0]
    if 'pearsonvue' in host: return 'Pearson VUE candidate handbook'
    if 'psiexams' in host: return 'PSI candidate bulletin'
    return f'licensing page ({host})'

if RE_BUILD and RE_NAT:
    _hide = not REAL_ESTATE_LIVE
    _fc_ok = any(d.get('re') and d['cards'] for d in FC_DECKS)
    def _re_add(path, title, desc, body, crumbs_list, faqs=None):
        sch = [crumb_schema(crumbs_list)] + ([faq_schema(faqs)] if faqs else [])
        FILES[path] = page(path, title, desc, body, 'exams.html', sch, noindex=_hide)
        RE_PAGES.append(path)

    # ---- hub
    # Issue #1794: big-state cards and one-tap A-Z buttons, like the insurance test pages. The license title and test
    # vendor that used to sit here in a 51-row table are on each state page.
    _re_nm = sorted(RE_DONE, key=STATE_NAMES.get)
    _re_cards = ''.join(f'<a href="{re_state_page(c)}"><b>{e(STATE_NAMES[c])}</b><span>{plural(len(RE_ST[c]), "state question")}</span></a>'
                        for c in POPULAR if c in RE_DONE)
    _re_az = ''.join(f'<a href="{re_state_page(c)}" title="{e(STATE_NAMES[c])}" aria-label="{e(STATE_NAMES[c])} real estate practice exam">{c}</a>' for c in _re_nm)
    _state_picker = (f'<div class="spop">{_re_cards}</div><p class="az-label">'
                     f'{"All 50 states plus DC" if len(RE_DONE) == 51 else plural(len(RE_DONE), "state")}, A-Z</p><div class="az">{_re_az}</div>')
    _hub_faqs = [
        ('Are these practice exams free?', 'Yes. Every question, explanation and practice exam is free, with no account. Your progress saves on your device.', '', ''),
        ('Is this the broker exam?', 'No. These exams cover the entry-level license, which most states call a salesperson license. Some states license brokers only, and their pages cover the entry-level broker exam those states give new licensees.', '', ''),
        ('Who gives the real estate exam in my state?', 'Most states use Pearson VUE or PSI. California and New York run their own exams. Each state page names the vendor and links the official candidate handbook or licensing page.', '', ''),
        ('How many questions are on the national portion?', 'Both Pearson VUE and PSI score 80 national questions in most states, plus a few unscored pretest questions. A few broker-only states give a longer national portion, which their state pages follow.', '', ''),
    ]
    _re_f = next(f for f in FIELDS if f['slug'] == 'real-estate')
    body = body_template('re_hub.html', crumbs=crumbs('', [(None, 'Real Estate')]),
        icon=field_icon(_re_f['icon']), byline=_reg_byline(_re_f), state_line=field_state_line(_re_f),
        n_national=len(RE_NAT), n_states=states_n(len(RE_DONE)), test=RE_TEST, study_buttons=_re_study_buttons(''),
        state_picker=_state_picker, outlines=_re_outline_lists(), faqs_html=faq_html(_hub_faqs))
    _re_add(RE_HUB, ttl('Free Real Estate License Practice Exams'),
        f'Free real estate license practice exams: {len(RE_NAT)} national questions plus state law for {states_n(len(RE_DONE))}, with answers, explanations and sources.',
        body, [(RE_HUB, 'Real Estate')], _hub_faqs)

    # ---- national practice exam
    _specs = {v: realestate.national_spec(v) for v in ('Pearson VUE', 'PSI')}
    _info = {}
    for c, d in RE_DEFS['states'].items():
        if d.get('vendor_status') != 'confirmed' or not d.get('vendor') or c not in STATE_NAMES: continue
        nm, v = STATE_NAMES[c], d['vendor']
        pg = ('/' + re_state_page(c)[:-5]) if c in RE_DONE else ''
        if d.get('shape') == 'Single state exam':
            note = f"{nm} gives a single state exam instead of a national portion, so practice on its state page."
            if not pg: note = f"{nm} gives a single state exam instead of a national portion. This test follows the standard Pearson VUE national outline."
            v = 'Pearson VUE' if v == 'State-run' else v
        elif not d.get('shape'):
            note = f"{nm} uses {v}. Its exam details are not verified yet, so this follows the {v} national outline."
        else:
            note = f"{nm} uses {v}, so this test follows the {v} national outline."
            if d.get('national_scored') and d['national_scored'] != realestate.SCORED:
                note += f" The {nm} national portion has {d['national_scored']} scored questions; its state page has the full-length version."
            elif pg:
                note += f" Add {nm} law on its state page."
        _info[c] = {'n': nm, 'v': v, 'page': pg, 'note': note}
    _opts = ''.join(f'<option value="{c}">{e(_info[c]["n"])}</option>' for c in sorted(_info, key=lambda c: _info[c]['n']))
    _state_links = ''.join(f'<a href="{re_state_page(c)}">{e(STATE_NAMES[c])}<span>{e(RE_DEFS["states"][c]["license_name"])}</span></a>' for c in RE_DONE)
    _nat_faqs = [
        ('Why does the section mix change when I pick my state?', 'Pearson VUE and PSI both score 80 national questions but group them into different outline sections. Your state decides the vendor, so the full practice exam follows that vendor\'s outline. The questions are the same pool either way.', '', ''),
        ('Does this include my state\'s law?', 'No. This page is the national portion only. State pages add that state\'s own law questions in its exam format.', '', ''),
        ('What score do I need to pass?', 'Each state sets its own passing score, often 70 or 75 percent per portion. Check your state page or your candidate handbook.', '', ''),
    ]
    _stl = (f'<p class="note">Prefer short cards? <a href="flashcards/real-estate.html">Study real estate flashcards</a> or look a word up in the '
            f'<a href="glossary/real-estate.html">real estate glossary</a>.</p>') if _fc_ok else ''
    if cheat_page('real-estate'):  # #1019
        _stl += (f'<p class="note cs-link">Want the key facts on paper? <a href="{cheat_page("real-estate")}">Print cheat sheet</a>' +
                 ''.join(f' or <a href="{t["page"]}">{e(t["title"])}</a>' for t in cheat_topics('real-estate')) + '</p>')
    def _re_pass_pct(t):
        """A single passing percentage for the progress box, only when the state's rule is one plain percent
        ("70%", "75 percent on each portion"); scaled scores and counts show no passing figure."""
        m = re.fullmatch(r'\D*?(\d{2})\s*(?:%|percent\b)[^\d]*', str(t or ''))
        return m.group(1) if m else ''
    # Issue #1138: real estate builds on the shared exam page (templates/exam.html via exam_shell): field icon, byline,
    # Your progress and Your weak spots, then its own sections, unchanged.
    _re_icon = field_icon(next(f['icon'] for f in REGISTRY_FIELDS if f['slug'] == 'real-estate'))
    _re_outlines = [{tbl[k][0]: w for k, w in realestate.section_mix(v).items()}
                    for v, tbl in (('Pearson VUE', realestate.PEARSON), ('PSI', realestate.PSI))]  # practice check (#1753)
    _re_nat_topics = {n: n for tbl in (realestate.PEARSON, realestate.PSI) for (n, _) in tbl.values()}
    _quiz = ('<div class="quiz" id="practice" data-quiz data-re data-exam="real-estate" data-lines="National" '
             f'data-securities="{e(json.dumps(_specs["Pearson VUE"], separators=(",", ":")))}" data-re-specs="{e(json.dumps(_specs, separators=(",", ":")))}" '
             f'data-re-states="{e(json.dumps(_info, separators=(",", ":")))}" data-title="Build your real estate practice test">'
             '<p class="quiz-loading" role="status">Loading practice test... If it does not open, <a href="">reload this page</a>.</p>'
             '<noscript><p class="note">Turn on JavaScript to take the practice test.</p></noscript></div>')
    _picker = ('<div class="card re-picker" data-re-picker hidden><label class="l" for="re-state">Which state are you testing in?</label>'
               f'<select class="select" id="re-state"><option value="">My state is not listed</option>{_opts}</select>'
               '<p class="note" data-re-note role="status" aria-live="polite"></p></div>')
    _blocks = ('<section class="block narrow" id="sections"><h2>What the national portion covers</h2>'
               '<p class="sub">The full practice exam takes as many questions from each section as your vendor\'s outline lists for 80 scored questions. '
               'Right now it follows the <b data-re-vendor-label>Pearson VUE</b> outline.</p>' + _re_outline_lists() + _stl + '</section>'
               '<section class="block" id="states"><h2>Add your state\'s law</h2><p class="sub">State pages combine these national questions with that '
               f'state\'s own law questions, in that state\'s exam format.</p><div class="tlist">{_state_links}</div></section>'
               '<section class="block narrow prose" id="how-to-use"><h2>How to use this practice</h2><p>Start with short sets in practice mode to learn '
               'the material. When you are scoring well, take the full 80-question set in exam mode. Your results break down by outline section so you '
               'can see where to study next.</p><p>The real exam may add a few unscored pretest questions, and states set their own time limits and '
               f'passing scores. The timer here is a practice allowance of {realestate.PRACTICE_MINUTES} minutes for 80 questions. A practice score is '
               'not an official result.</p><p>Independent study material. Pass the License is not affiliated with any state real estate commission, '
               'Pearson VUE or PSI.</p></section>'
               f'<section class="block narrow" id="faqs"><h2>National exam FAQs</h2>{faq_html(_nat_faqs)}</section>')
    body = exam_shell('', [(RE_HUB, 'Real Estate'), (None, 'National practice exam')], _re_icon,
        'Real estate national practice exam',
        f'{len(RE_NAT)} exam-style questions for the national portion of the entry-level real estate license exam, each with an explanation '
        'and source. Take a full 80-question exam in your vendor\'s section mix, or a short set to warm up.',
        field_byline('real-estate'), 'real-estate', '', _re_nat_topics, _quiz, _blocks, pre_quiz=_picker,
        outlines=_re_outlines)
    _re_add(RE_TEST, ttl('Free Real Estate National Practice Exam'),
        f'Free real estate national practice exam: {len(RE_NAT)} questions with explanations, full 80-question tests in the Pearson VUE or PSI section mix, and scores by section.',
        body, [(RE_HUB, 'Real Estate'), (RE_TEST, 'National practice exam')], _nat_faqs)

    # ---- state pages
    for c in RE_DONE:
        d, nm, qs = RE_DEFS['states'][c], STATE_NAMES[c], RE_ST[c]
        lic, path = d['license_name'], re_state_page(c)
        lic_l = lic.lower()  # names are sentence case in real_estate_exams.json; mid-sentence they are all lower case
        single = d['shape'] == 'Single state exam'
        spec = realestate.state_spec(c, d, qs, nm)
        topics = realestate.topic_order(qs)
        nat = d.get('national_scored') or realestate.SCORED
        sections = ''
        for tp in topics:
            tq = [q for q in qs if q['sec'] == tp]
            sections += (f'<details class="sect"{" open" if not sections else ""}><summary><h3>{e(tp)}</h3><span>{plural(len(tq), "question")}</span></summary>'
                         f'<div class="study">{study_list(tq)}</div></details>')
        facts = [('Entry-level license', lic), ('Exam', _re_exam_line(d))]
        if not single:
            facts.append(('National portion', f"{d['national_scored']} scored questions" if d.get('national_scored') else 'Count not stated in the bulletin'))
        if d.get('state_scored'):
            facts.append(('State portion' if not single else 'Questions', f"{d['state_scored']} scored questions"))
        facts += [('Time', _re_minutes(d.get('time_minutes'))), ('Passing score', d.get('passing', '')), ('Exam fee', d.get('fee', ''))]
        if d.get('notes'): facts.append(('Good to know', d['notes']))
        facts_html = ''.join(f'<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>' for k, v in facts if v)
        if single:
            fn = ''.join(f'<div class="fn">{e(tp)}<span>{plural(sum(q["sec"] == tp for q in qs), "practice question")}</span></div>' for tp in topics)
            cover = (f'{nm} writes its own exam, so this page has no national portion. Our questions are grouped by the {nm} exam\'s content areas.' +
                     (f' A full practice exam draws {spec["questions"]} questions from all of them.' if spec else
                      ' The scored question count is not on the official pages we checked, so this page offers practice sets instead of a full-length exam.'))
            files, lines, vendor_attr = f'q-real-estate-{c.lower()}.js', f'{nm} law', ''
        else:
            table = realestate.PEARSON if d['vendor'] == 'Pearson VUE' else realestate.PSI
            mix = realestate.section_mix(d['vendor'], nat)
            fn = ''.join(f'<div class="fn">National {k}. {e(n)}<span>{plural(mix[k], "question")}</span></div>' for k, (n, _) in table.items())
            fn += f'<div class="fn">{e(nm)} state portion<span>{plural(d["state_scored"], "question")} across {plural(len(topics), "topic")}</span></div>'
            cover = (f'The national portion follows the {d["vendor"]} outline' +
                     (f' ({nat} questions)' if nat != realestate.SCORED else '') +
                     (' (the bulletin does not state the national count, so practice uses the standard 80)' if not d.get('national_scored') else '') +
                     f'. The state portion covers {nm} license law and rules. A full practice exam takes as many questions from each part as the real exam scores.')
            files, lines, vendor_attr = f'q-real-estate.js,q-real-estate-{c.lower()}.js', f'National,{nm} law', d['vendor']
        if single:
            lede = (f'Free practice for the {nm} {lic_l} exam: {plural(len(qs), "question")} on {nm} real estate law and practice, '
                    f'each with an explanation and the law it comes from.')
        else:
            lede = (f'Free practice for the {nm} {lic_l} exam: {plural(len(RE_NAT), "national question")} plus {plural(len(qs), nm + " law question")}, '
                    f'each with an explanation and source, in the {nm} exam format.')
        keep = (f'<a href="../{RE_TEST}">National practice exam<span>{plural(len(RE_NAT), "question")}</span></a>' if not single else '') + \
               (f'<a href="../flashcards/real-estate.html">Real estate flashcards<span>National terms</span></a>'
                f'<a href="../glossary/real-estate.html">Real estate glossary<span>Plain-English definitions</span></a>' if _fc_ok else '') + \
               f'<a href="../{RE_HUB}">All real estate states<span>{states_n(len(RE_DONE)).capitalize().replace(" dc", " DC")}</span></a>'
        faqs = []
        if spec:
            faqs.append((f'How many questions are on the {nm} {lic_l} exam?',
                         (f"{d['state_scored']} scored questions. Our full practice exam uses the same count." if single else
                          f"{nat} scored national questions plus {d['state_scored']} scored {nm} questions. Our full practice exam uses the same count." if d.get('national_scored') else
                          f"{d['state_scored']} scored {nm} questions plus a national portion. The bulletin does not state the national count, so our full practice exam uses the standard 80."),
                         _re_source_label(d['source']), d['source']))
        if d.get('passing'):
            faqs.append((f'What score do I need to pass the {nm} exam?', f"{d['passing']}. Confirm in the current candidate handbook before you test.", _re_source_label(d['source']), d['source']))
        faqs.append(('Are these the real exam questions?', 'No. They are original practice questions written from the state law, commission rules and national outline topics, each linked to its source.', '', ''))
        _spec_attr = f' data-securities="{e(json.dumps(spec, separators=(",", ":")))}"' if spec else ''
        _quiz = (f'<div class="quiz" id="practice" data-quiz data-re data-exam="real-estate-{c.lower()}" data-deck="real-estate" data-lines="{e(lines)}" '
                 f'data-re-vendor="{e(vendor_attr)}" data-re-files="{files}"{_spec_attr} data-title="Build your {e(nm)} practice exam">'
                 '<p class="quiz-loading" role="status">Loading practice test... If it does not open, <a href="">reload this page</a>.</p>'
                 '<noscript><p class="note">Turn on JavaScript to take the practice test, or scroll down to study the questions.</p></noscript></div>')
        _blocks = (f'<section class="block narrow" id="exam-facts"><h2>The {e(nm)} {e(lic_l)} exam at a glance</h2><dl class="facts">{facts_html}</dl>'
                   f'<p class="note">Checked against the <a href="{e(d["source"])}" target="_blank" rel="noopener">official {e(_re_source_label(d["source"]))}</a>. '
                   'Fees, times and passing rules change, so confirm before you book.</p></section>'
                   f'<section class="block narrow" id="sections"><h2>What the {e(nm)} exam covers</h2><p class="sub">{e(cover)}</p>'
                   f'<div class="tlist fnlist">{fn}</div></section>'
                   f'<section class="block narrow" id="state-law"><h2>{e(nm)} real estate law questions</h2>'
                   f'<p class="sub">Every {e(nm)} question with its answer, explanation and the law or rule it comes from.</p>'
                   f'<div class="callout">State laws change. Always confirm details with the {e(nm)} real estate regulator and your exam\'s candidate handbook.</div>'
                   f'{sections}</section>'
                   f'<section class="block" id="keep-studying"><h2>Keep studying</h2><div class="tlist">{keep}</div></section>'
                   f'<section class="block narrow" id="faqs"><h2>{e(nm)} {e(lic_l)} exam questions</h2>{faq_html(faqs)}'
                   '<p class="note">Independent study material. Pass the License is not affiliated with any state real estate commission, Pearson VUE or PSI.</p></section>')
        _topics = dict({} if single else _re_nat_topics, **{t: t for t in topics})
        body = exam_shell('../', [(RE_HUB, 'Real Estate'), (None, nm)], _re_icon,
            f'{nm} {lic_l} practice exam', lede, field_byline('real-estate'), f'real-estate-{c.lower()}', _re_pass_pct(d.get('passing', '')),
            _topics, _quiz, _blocks, ad='state-mid',
            outlines=[{t: 1 for t in topics}] if single else [{t: 1 for t in [*o, *topics]} for o in _re_outlines])
        _desc = (f'Free {nm} real estate {lic_l} practice exam: {plural(len(qs), "state law question")}' + ('' if single else ' plus national questions') +
                 ', with answers, explanations and official sources.')
        if len(_desc) > 160: _desc = _desc.replace(', with answers, explanations and official sources.', ', with explanations and official sources.')
        _re_add(path, fit_title(f'Free {nm} Real Estate {lic} Practice Exam', f'{nm} Real Estate {lic} Practice Exam', f'{nm} Real Estate Practice Exam'),
            _desc,
            body, [(RE_HUB, 'Real Estate'), (path, nm)], faqs)

# ---------------------------------------------------------------- topic pages
def _fc_topic_link(x, t, p):
    """Button to the flashcards for one topic (issue #472): only when that exam's deck is live and has cards for the topic."""
    fd = next((d for d in FC_LIVE if d['slug'] == x['slug']), None)
    ft = fd and next((c for c in fd['topics'] if c['line'] == t['line'] and c['name'] == t['sec']), None)
    return f'<a class="btn ghost" href="{p}flashcards/{fd["slug"]}.html#topic={ft["key"]}">Flashcards for this topic</a>' if ft else ''

for t in TOPICS:
    fname = f"topics/{t['slug']}.html"
    p = '../'
    x = next(x for x in EXAMS if t['line'] in x['lines'])
    qs = [q for q in GEN if q['line'] == t['line'] and q['sec'] == t['sec']]
    same = [s for s in TOPICS if s['line'] == t['line']]
    nxt = same[(same.index(t) + 1) % len(same)]
    full, full_label = ((x['lp'][t['line']]['page'], t['line']) if t['line'] in x['lp'] else (x['page'], x['name']))
    blurb = TOPIC_BLURB.get(t['key'], f"Practice questions on {t['sec'].lower()} for the {t['line'].lower()} exam, each with an answer and explanation.")
    body = body_template('topic.html',
        crumbs=crumbs(p, [('topics.html', 'Study topics'), (f"topics.html#{x['slug']}", x['name']), (None, t['sec'])]),
        sec=e(t['sec']), slug=t['slug'], blurb=e(blurb), exam_slug=x['slug'], line=e(t['line']), sec_lower=e(t['sec'].lower()),
        study_list=study_list(qs), p=p, next_slug=nxt['slug'], next_sec=e(nxt['sec']), full=full,
        full_label_lower=e(full_label.lower()), fc_link=_fc_topic_link(x, t, p), rail=study_rail(p, x, [t['line']]))
    FILES[fname] = page(fname, fit_title(f"{t['sec']} Practice Questions | {t['line']} Exam", f"{t['line']} Exam: {t['sec']} Questions", f"{t['sec']} Practice Questions"),
        f"{t['n']} free {t['line'].lower()} insurance exam practice {noun(t['n'], 'question')} on {t['sec'].lower()}, with answers and explanations.",
        body, 'topics.html', [crumb_schema([('topics.html', 'Study topics'), (fname, t['sec'])])])

def topic_filter(exams):
    """Issue #244: a text filter for the Study topics page, with an exam scope when more than one exam is live.
    Hidden in the HTML and shown by quiz.js, so without JavaScript the page is the full list of plain links."""
    scope = ('<label class="tf-scope"><span>Exam</span><select data-tf-exam><option value="">All exams</option>' +
             ''.join(f'<option value="{x["slug"]}">{e(x["name"])}</option>' for x in exams) + '</select></label>') if len(exams) > 1 else ''
    return ('<form class="tfilter" data-topic-filter role="search" aria-label="Find a study topic" hidden>'
            '<label class="tf-q"><span>Find a topic</span><input type="search" data-tf-q autocomplete="off" placeholder="For example: annuities, options, flood"></label>'
            f'{scope}<button type="reset" class="btn ghost" data-tf-reset>Clear</button>'
            '<p class="tf-status" data-tf-status role="status" aria-live="polite"></p></form>')

def exam_section(p, x):
    """One exam's part of the Study topics page: its topics, then its state law."""
    n_top = sum(t['line'] in x['lines'] for t in TOPICS)
    return body_template('topics_exam_section.html', exam_slug=x['slug'], name=e(x['name']),
        n_questions=plural(x['n'], 'question'), n_topics=plural(n_top, 'topic'), p=p, exam_page=x['page'],
        name_lower=e(x['name'].lower()), topic_grid=topic_grid(p, x),
        state_count=('Pick your state: all 50 states plus DC' if complete(x) else f"Pick your state: {plural(len(x['states']), 'state')}") if x['states'] else 'Coming soon',
        state_note='<p class="note">State law questions live on each state page, mixed with these general questions the way the real exam is built.</p>' if x['states'] else '',
        state_law=state_law(p, x))

def securities_topics(p):
    """Study topics page: one group per live securities exam that has function pages (issue #437)."""
    out = ''
    for d in LIVE_SECURITIES:
        if not d['function_pages']:
            continue
        links = ''.join(f'<a href="{p}{fp}">{e(k)}: {e(d["functions"][k]["name"])}<span>{plural(sum(q["sec"] == k for q in d["qs"]), "question")}</span></a>'
                        for k, fp in d['function_pages'].items())
        out += (f'<section class="block exam-sec" id="{d["slug"]}"><h2>{e(d["name"])}</h2>'
                f'<p class="sub">{plural(len(d["qs"]), "question")} across the exam\'s {e(d.get('section_label', 'function'))}s. Or take the <a href="{p}{d["page"]}">full {e(d["name"])} practice test</a>.</p>'
                f'<div class="tgroup" id="{d["slug"]}-functions"><h3>{'Outline sections' if d.get('section_label') == 'section' else 'Job functions'}</h3><div class="tlist">{links}</div></div></section>')
    return out

_TOPIC_EXAMS = EXAMS + [d for d in LIVE_SECURITIES if d['function_pages']]  # every exam with a section on the page (#1415)
body = body_template('topics.html', crumbs=crumbs('', [(None, 'Study topics')]),
    scope='the insurance and securities exams. For real estate, driver permit, CDL, NMLS, pharmacy and NCLEX topics, start from <a href="exams.html">the exam list</a>', exam_jump=exam_jump(_TOPIC_EXAMS), topic_filter=topic_filter(_TOPIC_EXAMS),
    exam_sections=''.join(exam_section('', x) for x in EXAMS) + securities_topics(''))
FILES['topics.html'] = page('topics.html', 'Licensing Exam Study Topics | Pass the License',
    'Study every topic on the insurance and securities licensing exams, with free practice questions, answers, and explanations.',
    body, 'topics.html', [crumb_schema([('topics.html', 'Study topics')])])

# ---------------------------------------------------------------- state pages
def other_exams(p, s):
    """On a state page, one line for each other exam: that state's page for it, or a coming-soon note
    that points to the exam's general test until that state's questions are live."""
    out = ''
    for ox in EXAMS:
        if ox is s['exam']: continue
        twin = STATE_PAGE.get((ox['slug'], s['code']))
        if twin:
            msg = f'<a href="{p}{twin["page"]}">{e(s["name"])} {e(ox["name"].lower())} practice exam</a>'
        else:
            msg = (f'{e(s["name"])} {e(ox["name"].lower())} state law questions are coming soon. For now, use the '
                   f'<a href="{p}{ox["page"]}">general {e(ox["name"].lower())} practice test</a>.')
        out += f'<p class="xlink"><b>Studying for {e(ox["name"])}?</b> {msg}</p>'
    return out

# #1643: nearby states for the same exam on each insurance state page, so every state page is linked from its
# neighbors (most of them already indexed), not only from the hubs. Land neighbors, up to 4; AK and HI get the
# nearest West Coast states.
NEARBY = {'AL': 'FL GA MS TN', 'AK': 'WA OR', 'AZ': 'CA NV NM UT', 'AR': 'MO TN MS LA', 'CA': 'OR NV AZ HI',
          'CO': 'WY NE KS NM', 'CT': 'NY MA RI', 'DE': 'MD PA NJ', 'DC': 'MD VA', 'FL': 'GA AL', 'GA': 'FL AL TN SC',
          'HI': 'CA WA', 'ID': 'WA OR MT UT', 'IL': 'IN WI IA MO', 'IN': 'IL OH MI KY', 'IA': 'IL MN MO NE',
          'KS': 'MO NE OK CO', 'KY': 'OH IN TN WV', 'LA': 'TX MS AR', 'ME': 'NH MA', 'MD': 'VA PA DE DC',
          'MA': 'NY CT RI NH', 'MI': 'OH IN WI', 'MN': 'WI IA ND SD', 'MS': 'AL LA TN AR', 'MO': 'IL KS AR IA',
          'MT': 'ID WY ND SD', 'NE': 'IA KS CO SD', 'NV': 'CA AZ UT OR', 'NH': 'MA VT ME', 'NJ': 'NY PA DE',
          'NM': 'TX AZ CO OK', 'NY': 'NJ PA CT MA', 'NC': 'VA SC TN GA', 'ND': 'MN SD MT', 'OH': 'PA MI IN KY',
          'OK': 'TX KS AR MO', 'OR': 'WA CA ID NV', 'PA': 'NY NJ OH MD', 'RI': 'MA CT', 'SC': 'NC GA',
          'SD': 'ND MN NE IA', 'TN': 'KY GA AL MS', 'TX': 'OK LA NM AR', 'UT': 'AZ NV ID CO', 'VT': 'NH NY MA',
          'VA': 'MD NC WV KY', 'WA': 'OR ID AK', 'WV': 'VA PA OH KY', 'WI': 'IL MN MI IA', 'WY': 'CO MT ID UT'}

def nearby_states(p, s):
    """#1643: one line on a state page linking the same exam's pages for neighboring states."""
    x = s['exam']
    links = [STATE_PAGE[(x['slug'], c)] for c in NEARBY.get(s['code'], '').split() if (x['slug'], c) in STATE_PAGE]
    if not links: return ''
    names = [f'<a href="{p}{n["page"]}">{e(n["name"])}</a>' for n in links]
    lst = names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]
    return f'<p class="nearby"><b>Testing in a nearby state?</b> {e(x["name"])} practice exams for {lst}.</p>'

def licensing_links(p, s):
    """#1760: under the licensing facts, where to read more. Applying and renewing are on the Life and Health page."""
    if not GUIDES_LIVE: return ''
    out, lh = [], STATE_PAGE.get(('life-health', s['code']))
    if lh and s['exam']['slug'] != 'life-health':
        out.append(f'<a href="{p}{lh["page"]}#licensing">{e(s["name"])} licensing steps</a> on the Life and Health page')
    g = guide_page('how-to-get-insurance-license')
    if g: out.append(f'<a href="{p}{g}">How to get your insurance license, step by step</a>')
    out.append(f'<a href="{p}{LICENSED_PAGE}#securities">how securities registration works</a>')
    return '<p class="note">Read next: ' + (', '.join(out[:-1]) + ' or ' if len(out) > 1 else '') + out[-1] + '.</p>'

FC_BY_SLUG = {d['slug']: d for d in FC_DECKS}
# #1760: the state pages that carry the licensing steps, for the hubs and the redirects from the old guides
LIC_STATES = sorted((STATE_PAGE[(x, c)] for x, c in FACTS if x == 'life-health' and (x, c) in STATE_PAGE), key=lambda s: s['name'])

KEY_TERMS_SHOWN = 5  # issue #700

def state_cards_block(s, subject='insurance law', preview=False):
    """Issue #471: 'Key <State> terms' with the state's merged flashcards, and a button into the study tool.
    Nothing until that exam's deck is live and the state has cards. preview: a hidden registry exam's hidden
    state page may show its hidden deck (#1204)."""
    fd = FC_BY_SLUG.get(s['exam']['slug'])
    sd = fd['states'].get(s['code']) if fd and (fd['live'] or (preview and fd.get('registry'))) else None
    if not sd or not sd['cards']: return ''
    nm = s['name']
    def term_rows(cards):
        out = ''
        for t in sd['topics']:
            tc = [c for c in cards if c['topic'] == t['name']]
            if tc:
                out += f'<h3>{e(t["name"])}</h3><dl class="fc-terms">' + ''.join(
                    f'<div><dt>{e(c["term"])}</dt><dd>{e(c["definition"])}</dd></div>' for c in tc) + '</dl>'
        return out
    # Issue #700: the first few terms show; the rest sit in a closed disclosure. All of them stay in the page HTML.
    ordered = [c for t in sd['topics'] for c in sd['cards'] if c['topic'] == t['name']]
    first, rest = ordered[:KEY_TERMS_SHOWN], ordered[KEY_TERMS_SHOWN:]
    more = (f'<details class="fc-more"><summary>Show all {len(ordered)} terms</summary>{term_rows(rest)}</details>' if rest else '')
    return (f'<section class="block narrow" id="state-cards"><h2>Key {e(nm)} terms</h2>'
            f'<p class="sub">{plural(len(sd["cards"]), "plain-English card")} on {e(nm)} {e(subject)}, from the {e(nm)} flashcard deck.</p>{term_rows(first)}{more}'
            f'<p><a class="btn go" href="../flashcards/{fd["slug"]}.html#state={s["code"]}">Study the {e(nm)} deck</a></p></section>')

for s in STATES:
    fname, p, x, nm = s['page'], '../', s['exam'], s['name']
    topics = []
    for q in s['qs']:
        if q['sec'] not in topics: topics.append(q['sec'])
    sections = ''
    for tp in topics:
        tq = [q for q in s['qs'] if q['sec'] == tp]
        sections += (f'<details class="sect"{" open" if not sections else ""}><summary><h3>{e(tp)}</h3><span>{plural(len(tq), "question")}</span></summary>'
                     f'<div class="study">{study_list(tq)}</div></details>')
    fk = dict(state=nm, exam_name_lower=x['name'].lower(), state_areas=x['state_areas'], topics=', '.join(topics),
              general_count=plural(x['n'], 'general question'))
    sf = FAQS['state']
    faqs = [
        (fill(sf[0]['q'], **fk), state_law_share(x['slug'], s['code'], nm)),
        (fill(sf[1]['q'], **fk), fill(sf[1]['a'], **fk)),
        (sf[2]['q'], sf[2]['a']),
        (fill(sf[3]['q'], **fk), fill(sf[3]['a'], **fk)),
    ]
    st = FACTS.get((x['slug'], s['code']))
    facts_block, dateline = '', ''
    if st and st['facts']:
        d = datetime.date.fromisoformat(st['verified'])
        # Issue #211: next to the retake rule, links to the retake guide and the retake rules page (live only)
        retake_more = ''.join(f'<br><a href="{p}{h}">{t}</a>' for h, t in
                              [(guide_page(GUIDE_RETAKE), 'How to plan your retake'), (RETAKE_PAGE + '#insurance', 'Retake rules by state')]
                              if GUIDES_LIVE and h)
        rows = ''.join(f'<div><dt>{e(f["label"])}</dt><dd>{e(f["value"])}{retake_more if f["label"] == "Retakes" else ""}</dd></div>'
                       for f in in_step_order(st['facts']))
        dept = st.get('dept') or {}
        dept_link = (f'the <a href="{e(dept["url"])}" target="_blank" rel="noopener">{e(dept["name"])}</a>'
                     if dept.get('url') else f'the {e(nm)} insurance department')
        prov = next((f for f in st['facts'] if f.get('label') == 'Exam provider' and f.get('url')), None)
        # Issue #700: one list of official links and sources, each URL once (the candidate handbook used to be in both)
        link_items, seen_src = [], set()
        if dept.get('url') and dept.get('name'):
            seen_src.add(dept['url'])
            link_items.append(f'<li><a href="{e(dept["url"])}" target="_blank" rel="noopener">{e(dept["name"])}</a> - official state insurance department</li>')
        if prov:
            seen_src.add(prov['url'])
            link_items.append(f'<li><a href="{e(prov["url"])}" target="_blank" rel="nofollow noopener">{e(prov["source"])}</a> - exam provider information</li>')
        for f in st['facts']:
            if f.get('url') and f['url'] not in seen_src:
                seen_src.add(f['url'])
                link_items.append(f'<li><a href="{e(f["url"])}" target="_blank" rel="nofollow noopener">{e(f["source"])}</a></li>')
        olinks = (f'<div class="olinks"><h3>Official links and sources</h3><ul>{"".join(link_items)}</ul></div>'
                  if link_items else '')
        dateline = f'<p class="dateline">Licensing facts checked on <time datetime="{d.isoformat()}">{d.strftime("%B")} {d.day}, {d.year}</time></p>'
        facts_block = body_template('state_facts.html', nm=e(nm), exam_name_lower=e(x['name'].lower()),
            summary=e(st.get('summary', '')), rows=rows, olinks=olinks,
            dept_link=dept_link, next_steps=licensing_links(p, s), cost_link=cost_link(p, x, s['code'], st['facts']))
        faqs = [(f['q'], f['a'], f['source'], f['url']) for f in st['faqs']] + faqs
    pass_attr = (lambda ps: f' data-pass-pct="{ps[0]}" data-pass-src="{e(ps[1])}" data-pass-url="{e(ps[2])}" data-pass-lic="{e(x["name"].lower())}"' if ps else '')(PASS.get((x["slug"], s["code"])))
    # Issue #244: on-page shortcuts. Licensing facts only when the verified facts block is shown.
    onpage = [('practice', 'Practice')] + ([('licensing', 'Licensing facts')] if facts_block else []) + \
             [('state-law', 'State law questions'), ('keep-studying', 'Topics'), ('faqs', 'FAQs')]
    onpage_html = '<nav class="jump onpage" aria-label="On this page">' + ''.join(f'<a href="#{a}">{t}</a>' for a, t in onpage) + '</nav>'
    _quiz = (f'<div class="quiz" id="practice" data-quiz data-exam="{x["slug"]}" data-lines="{e(",".join(x["lines"]))}" data-state="{s["code"]}"'
             f'{pace_attr(x)}{pass_attr} data-title="Build your {e(nm)} practice exam"><p class="quiz-loading" role="status">Loading practice test... '
             'If it does not open, <a href="">reload this page</a>.</p><noscript><p class="note">Turn on JavaScript to take the practice test, or scroll '
             'down to study the questions.</p></noscript></div>') + other_exams(p, s) + nearby_states(p, s)
    _keep = ''.join(f'<a href="{p}topics/{t["slug"]}.html">{e(t["sec"])}<span>{e(t["line"])}</span></a>' for t in TOPICS if t['line'] in x['lines'])
    _blocks = (facts_block + f'<section class="block narrow" id="state-law"><h2>{e(nm)} state law questions</h2>'
               f'<p class="sub">Every {e(nm)} question with its answer, explanation, and the law it comes from.</p>'
               f'<div class="callout">State laws change. Always confirm details with the {e(nm)} insurance department and your exam\'s content outline.</div>'
               f'{sections}</section>{state_cards_block(s)}'
               f'<section class="block" id="keep-studying"><h2>Keep studying</h2><p class="sub">The general topics make up most of the exam.</p>'
               f'<div class="tlist">{_keep}</div></section><div class="ad-slot" data-ad="state-below"></div>'
               f'<section class="block narrow" id="faqs"><h2>{e(nm)} exam questions</h2>{faq_html(faqs)}</section>')
    _ps = PASS.get((x["slug"], s["code"]))
    body = exam_shell(p, field_crumb('insurance') + [(x['page'], x['name']), (None, nm)], INS_ICON, f"{nm} {x['name'].lower()} practice exam",
        f"Free {x['name'].lower()} practice for the {nm} producer exam: {plural(x['n'], 'general question')} plus {plural(s['n'], nm + ' state law question')}, each with an explanation.",
        field_byline('insurance') + dateline + onpage_html, x['slug'], _ps[0] if _ps else '', ins_topics(x['lines']),
        _quiz, _blocks, ad='state-mid', layout='state', empty_rail=True,
        outline_note=f'{nm} state law questions are not part of the topic numbers.',
        hero_side=hero_side([(x['n'] + s['n'], 'practice questions'), (f'{_ps[0]:g}%' if _ps and isinstance(_ps[0], (int, float)) else None, 'to pass')]))
    title = ttl(f"{nm} {x['name']} Practice Exam")
    desc = f"Free {nm} {x['name'].lower()} insurance practice exam. {plural(x['n'] + s['n'], 'question')} including {plural(s['n'], nm + ' state law question')} with explanations and sources."
    if len(desc) > DESC_MAX:  # issue #970: long state names (District of Columbia) say the name once
        desc = f"Free {nm} {x['name'].lower()} insurance practice exam. {plural(x['n'] + s['n'], 'question')} including {plural(s['n'], 'state law question')} with explanations and sources."
    FILES[fname] = page(fname, title, desc, body, 'states.html',
                        [crumb_schema(field_crumb('insurance') + [(x['page'], x['name']), (fname, nm)]), faq_schema(faqs)])

general_links_short = (f'<a href="{MAIN["page"]}">practice test</a>' if len(EXAMS) == 1 else
    'practice test for your exam (' + ' or '.join(f'<a href="{x["page"]}">{e(x["name"])}</a>' for x in EXAMS) + ')')
# "More states are being added" names only the exams still filling in; the "Don't see your state?"
# box shows only while some jurisdiction has no state law page for any exam.
states_adding = (' ' + _and([x['name'] for x in INCOMPLETE]) + ' state law questions are being added.') if INCOMPLETE else ''
not_listed = '' if ALL_LISTED else template('states_not_listed.html', general_links_short=general_links_short, CONTACT=CONTACT)
# Issue #1791: state first. Pick a state, then see every live exam with a page for it: practice exams with that
# state's questions, then the requirements pages of national exams a state licenses (CDL, NMLS, pharmacy technician).
_STATE_N = {(s['exam']['slug'], s['code']): s['n'] for s in STATES}
_STATE_N.update({('real-estate', c): len(RE_ST[c]) for c in (RE_DONE if RE_BUILD and RE_NAT else [])})
_STATE_N.update({(x['slug'], c): len(v) for x in REGISTRY_EXAMS if x['kind'] == 'state-run' for c, v in x['states'].items()})
def state_exam_links(c):
    """([(name, url, state questions)], [(name, url)]) for one state: practice exams, requirements pages."""
    tests, reqs = [], []
    for f in FIELDS:
        for x in f['live']:
            u = _entry_state_urls(f, x).get(c)
            if u: tests.append((x['name'], u, _STATE_N[(x['slug'], c)]))
            fam = next((m for m in REGISTRY_FAMILIES if m['live'] and m['slug'] == x['slug']), None)
            if fam and c in fam['state_facts']: reqs.append((x['name'], '/' + _fam_state_page(fam, c)[:-5]))
    return tests, reqs
def state_card(c):
    tests, reqs = state_exam_links(c)
    nm = e(STATE_NAMES[c])
    out = '<h4>Practice exams</h4><ul>' + ''.join(
        f'<li><a href="{u}"><span class="nm">{e(n)}</span><span class="ct">{plural(k, "state question")}</span></a></li>' for n, u, k in tests) + '</ul>'
    if reqs:
        out += '<h4>License requirements</h4><ul>' + ''.join(f'<li><a href="{u}"><span class="nm">{e(n)}</span></a></li>' for n, u in reqs) + '</ul>'
    # the wrapping div keeps place_ad_slots() from treating the rows as a list it may put ads inside
    return (f'<div><details class="st" id="{slugify(STATE_NAMES[c])}" data-st="{c}"><summary><h3>{nm}</h3></summary>'
            f'<div class="st-links">{out}</div></details></div>')
_st_codes = sorted((c for c in STATE_NAMES if any(state_exam_links(c))), key=STATE_NAMES.get)
state_popular = ''.join(f'<a href="#{slugify(STATE_NAMES[c])}">{e(STATE_NAMES[c])}</a>' for c in POPULAR if c in _st_codes)
body = body_template('states.html', crumbs=crumbs('', [(None, 'States')]), states_adding=states_adding,
    state_options=''.join(f'<option value="{c}">{e(STATE_NAMES[c])}</option>' for c in _st_codes),
    state_popular=state_popular, state_cards=''.join(state_card(c) for c in _st_codes), not_listed=not_listed,
    # the page used to be split by exam: old /states#life-health links land on the full list
    old_anchors=''.join(f'<span id="{x["slug"]}"></span>' for x in EXAMS),
    states_count='All 50 states plus DC.' if len(_st_codes) == 51 else plural(len(_st_codes), 'state') + ' so far.',
    states_guides=('<p class="note">Getting licensed? Read <a href="' + LICENSED_PAGE + '#insurance">how to get licensed in your state</a> '
                   f'or check the <a href="{RETAKE_PAGE}#insurance">retake rules by state</a>. Securities exams are national, so they have '
                   f'no state version: see <a href="{LICENSED_PAGE}#securities">how securities registration works</a>.</p>') if GUIDES_LIVE else '')
FILES['states.html'] = page('states.html', 'State Practice Exams: Insurance, Real Estate and Permit',
    "Pick your state to see every free practice exam we have for it: life and health, property and casualty, real estate and driver's permit.",
    body, 'states.html', [crumb_schema([('states.html', 'States')])])

# ---------------------------------------------------------------- exams
_fcs = fc_study_links('')
body = body_template('exams.html', crumbs=crumbs('', [(None, 'All exams')]), exam_cards=exam_cards('', field_h='h2', h='h3'), CONTACT=CONTACT,
    fields_text=FIELDS_TEXT,
    flashcards_block=('<section class="block"><h2>Study with flashcards</h2><p class="sub">Short term-and-definition cards for each exam. '
                      'Flip, mark what you know and drill the rest.</p>' + _fcs + '</section>') if _fcs else '')
FILES['exams.html'] = page('exams.html', ttl('All Licensing Exam Practice Tests'),
    (lambda d: d if len(d) <= DESC_MAX else f'All {len(LIVE_ENTRIES)} free license and permit practice tests in one place, each with '
               'full-length exams, topic quizzes, flashcards and explanations.')(  # four fields no longer fit (#1205)
        f'All {len(LIVE_ENTRIES)} free {_fields_phrase} license practice tests in one place, each with full-length exams, '
        'topic quizzes, flashcards and explanations.'),
    body, 'exams.html', [crumb_schema([('exams.html', 'All exams')])])

# ---------------------------------------------------------------- about / contact
body = content('about.html', crumbs=crumbs('', [(None, 'About')]), CONTACT=CONTACT, fields_text=FIELDS_TEXT, bw_credit=bw_credit('', big=True),
    re_about=(" Real estate exams pair a national portion with your state's law, the way Pearson VUE and PSI test it." if RE_NAT else ''),
    founder=(e(GUIDE_AUTHOR['name']) + ', ' if AUTHOR_LIVE else ''),
    author_box=author_box('', 72, 'Founder', GUIDE_AUTHOR['bio'], cred='both'))  # About keeps the full bio (#1130)
FILES['about.html'] = page('about.html', 'About | Pass the License',
    fields_desc('Free {fields} licensing exam practice tests, with state law questions, explanations, and sources.',
                'Free licensing exam practice tests in every field, with state law questions, explanations, and sources.'),
    body, 'about.html', [crumb_schema([('about.html', 'About')])] + ([{
        '@context': 'https://schema.org', '@type': 'Person', 'name': GUIDE_AUTHOR['name'], 'url': SITE + '/about#author',
        'image': SITE + '/assets/' + GUIDE_AUTHOR['headshot'], 'description': GUIDE_AUTHOR['bio']}] if AUTHOR_LIVE else []))

body = body_template('contact.html', crumbs=crumbs('', [(None, 'Contact')]), CONTACT=CONTACT)
FILES['contact.html'] = page('contact.html', 'Contact | Pass the License', 'Contact Pass the License with questions, corrections, or exam requests.',
    body, '', [crumb_schema([('contact.html', 'Contact')])])

# ---------------------------------------------------------------- move progress (issue #296)
_fcp = ''.join(f'<li data-fc-deck="{e(d["slug"])}" data-total="{len(d["cards"])}" hidden>{e(d["name"])}: <span data-fc-out></span></li>' for d in FC_LIVE)
body = body_template('progress.html', crumbs=crumbs('', [(None, 'Move your progress')]), fc_progress=_fcp, p='')
FILES['progress.html'] = page('progress.html', 'Move Your Progress to Another Device | Pass the License',
    'Save your Pass the License practice progress to a file and load it on another phone or computer. No account needed.',
    body, '', [crumb_schema([('progress.html', 'Move your progress')])])

# ---------------------------------------------------------------- study plan (issue #848)
# Exam topics, their weights and the question IDs in each, so the planner can size topics and read the
# on-device missed list. IDs only (no question text), so this file is small and safe to cache.
def _plan_exams():
    out = []
    for x in EXAMS:
        gen = [q for q in GEN if q['line'] in x['lines']]
        tops = []
        for t in TOPICS:
            if t['line'] in x['lines']:
                ids = [q['id'] for q in gen if q['sec'] == t['sec'] and q['line'] == t['line']]
                tops.append({'id': t['slug'], 'name': f"{t['line']}: {t['sec']}" if len(x['lines']) > 1 else t['sec'],
                             'w': len(ids), 'n': len(ids), 'url': f"/topics/{t['slug']}", 'ids': ids})
        sids = [q['id'] for q in STATEQ if q['x'] == x['slug']]
        if sids and tops:  # one block for the visitor's own state, sized like an average topic
            tops.append({'id': 'state-law', 'name': 'State law for your state', 'w': max(1, round(sum(t['w'] for t in tops) / len(tops))),
                         'n': len(sids), 'url': f"/states#{x['slug']}", 'ids': sids})
        fc = next((d for d in FC_DECKS if d['slug'] == x['slug'] and d['cards'] and d['live']), None)
        out.append({'slug': x['slug'], 'name': x['name'], 'url': '/' + x['page'].removesuffix('.html'),
                    'fc': f"/flashcards/{x['slug']}" if fc else '', 'topics': tops})
    for d in LIVE_SECURITIES:
        tops = []
        for k, f in d['functions'].items():
            ids = [q['id'] for q in d['qs'] if q['sec'] == k]
            pg = d.get('function_pages', {}).get(k)
            tops.append({'id': k, 'name': f"{k}: {f['name']}", 'w': f['count'], 'n': len(ids),
                         'url': '/' + pg.removesuffix('.html') if pg else '/' + d['page'].removesuffix('.html'), 'ids': ids})
        fc = next((c for c in FC_DECKS if c['slug'] == d['slug'] and c['cards'] and c['live']), None)
        out.append({'slug': d['slug'], 'name': d['name'], 'url': '/' + d['page'].removesuffix('.html'),
                    'fc': f"/flashcards/{d['slug']}" if fc else '', 'topics': tops})
    if REAL_ESTATE_LIVE and RE_NAT:  # real estate (#919): national sections weighted by the Pearson VUE outline, plus the state block
        mix = realestate.section_mix('Pearson VUE')
        tops = []
        for k, (nm, _) in realestate.PEARSON.items():
            ids = [q['id'] for q in RE_NAT if q['sec'] == nm]
            tops.append({'id': 're-' + k.lower(), 'name': nm, 'w': mix[k], 'n': len(ids), 'url': '/' + RE_TEST.removesuffix('.html'), 'ids': ids})
        sids = [q['id'] for c in RE_DONE for q in RE_ST[c]]
        if sids:
            tops.append({'id': 'state-law', 'name': 'State law for your state', 'w': max(1, round(sum(t['w'] for t in tops) / len(tops))),
                         'n': len(sids), 'url': '/' + RE_HUB.removesuffix('.html') + '#states', 'ids': sids})
        fc = next((d for d in FC_DECKS if d.get('re') and d['cards'] and d['live']), None)
        out.append({'slug': 'real-estate', 'name': 'Real Estate', 'url': '/' + RE_TEST.removesuffix('.html'),
                    'fc': '/flashcards/real-estate' if fc else '', 'topics': tops})
    return [e_ for e_ in out if e_['topics']]
PLAN_EXAMS = _plan_exams()
body = body_template('study_plan.html', crumbs=crumbs('', [(None, 'Study plan')]), p='')
FILES['study-plan.html'] = page('study-plan.html', 'Study Plan and Study Hours Calculator for Licensing Exams | Pass the License',
    'Pick your exam, exam date and hours a day to get a day-by-day study plan, your total study hours and how they split across the exam outline. No account needed.',
    body, 'study-plan.html', [crumb_schema([('study-plan.html', 'Study plan')])])

# ---------------------------------------------------------------- license cost calculator (#1754)
# Costs come from the same sourced facts as the state pages; license_cost.py does the sums. Hidden (noindex,
# unlinked, out of the sitemap) until "live" in license_costs.json, which needs min_complete states per exam.
COST_EXAMS = []
def _cost_date(iso): d = datetime.date.fromisoformat(iso); return f"{d.strftime('%B')} {d.day}, {d.year}"
for _slug, _amts in COST['amounts'].items():
    _x, _rows = next(x for x in EXAMS if x['slug'] == _slug), []
    for (_fx, _c), _st in FACTS.items():
        if _fx != _slug: continue
        _r = license_cost.state(_st['facts'], _amts.get(_c))
        for _l in _r['lines']: _l['note'] = COST['notes'].get(_slug, {}).get(_c, {}).get(_l['key'], '') if _l['status'] == 'ok' else ''
        _sp = STATE_PAGE.get((_slug, _c))
        _rows.append(dict(_r, code=_c, name=STATE_NAMES[_c], verified=_cost_date(_st['verified']), dept={k: _st['dept'][k] for k in ('name', 'url')},
                          page='/' + _sp['page'].removesuffix('.html') if _sp else ''))
    COST_EXAMS.append({'slug': _slug, 'name': _x['name'], 'states': sorted(_rows, key=lambda r: r['name'])})
_cost_done = {x['name']: sum(s['complete'] for s in x['states']) for x in COST_EXAMS}
print('License cost calculator:', ', '.join(f"{n} {k} of {len(x['states'])} states complete" for (n, k), x in zip(_cost_done.items(), COST_EXAMS)), '' if COST['live'] else '(hidden)')
if COST['live'] and min(_cost_done.values()) < COST['min_complete']:
    raise SystemExit(f"license_costs.json: live needs {COST['min_complete']} complete states for each exam, found {_cost_done}")
def _cost_cell(l): return license_cost.span(l['lo'], l['hi']) if l['status'] == 'ok' else {'none': 'Not required', 'open': 'See state', 'missing': 'Not on file'}[l['status']]
def _cost_table(x):
    trs = ''
    for s in x['states']:
        tot = 'Not on file' if s['uncounted'] == len(s['lines']) else ('At least ' + license_cost.money(s['lo']) if s['uncounted'] else license_cost.span(s['lo'], s['hi']))
        nm = f'<a href="{e(s["page"])}">{e(s["name"])}</a>' if s['page'] else e(s['name'])
        trs += f'<tr><th scope="row">{nm}</th>' + ''.join(f'<td>{_cost_cell(l)}</td>' for l in s['lines']) + f'<td><strong>{tot}</strong></td></tr>'
    return (f'<details class="cost-compare"><summary>{e(x["name"])}: all {len(x["states"])} jurisdictions</summary><div class="cost-scroll" tabindex="0" role="region" aria-label="{e(x["name"])} costs by state">'
            f'<table class="cost-states"><thead><tr><th scope="col">State</th><th scope="col">Exam</th><th scope="col">License</th><th scope="col">Fingerprints</th><th scope="col">Total</th></tr></thead><tbody>{trs}</tbody></table></div></details>')
FILES[COST_PAGE] = page(COST_PAGE, 'Insurance License Cost Calculator by State | Pass the License',
    'See what an insurance license costs in your state: exam fee, license fee and fingerprints, each with its official source, plus whether a course is required.',
    body_template('license_cost.html', crumbs=crumbs('', [(None, 'License costs')]), tables=''.join(map(_cost_table, COST_EXAMS))),
    COST_PAGE, [crumb_schema([(COST_PAGE, 'License costs')])], noindex=not COST['live'])

# ---------------------------------------------------------------- legal
upd = f"{TODAY.strftime('%B')} {TODAY.day}, {TODAY.year}"
# Anonymous NCLEX answer data (issue #1607). An NGN exam's collect_responses date in fields.json turns on the
# exam page's data-ngn-collect (ngn-sim.js then posts finished attempts to functions/api/responses.js, which also
# needs RESPONSES_ENABLED=1 on the Pages project) and adds the matching Privacy Policy text, dated that day.
# No date anywhere: the policy keeps saying quiz answers are not sent, and nothing is sent.
def privacy_answer_text(since):
    if not since:
        return {'ANSWERS_SENT': 'Your quiz answers are processed in your browser and are not sent to us.',
                'ANSWERS_SECTION': '', 'ANSWERS_SPAM': '', 'ANSWERS_RETENTION': ''}
    return {
        'ANSWERS_SENT': 'Your quiz answers are processed in your browser and are not sent to us, except the anonymous '
                        'NCLEX answer data described below.',
        'ANSWERS_SECTION': (
            '    <h3>Anonymous NCLEX answer data</h3>\n'
            '    <p>When you finish an NCLEX-RN or NCLEX-PN practice exam, topic quiz, or case study set, your browser sends us, '
            'for each item you answered, the item ID and the points you earned out of the points possible. These are grouped '
            'under a random attempt number that your browser makes for that one attempt and then discards: it is not saved on '
            'your device and is not linked to any other attempt, to you, or to your device. We store the date (not the time) '
            'with this data. We do not receive the answers you chose, and we do not store your name, email address, or IP '
            'address with it. To limit abuse, each submission counts against the same daily IP hash described under Spam '
            'prevention. We use this data only to measure how hard each item is, so we can improve the items and build a '
            'practice exam that adapts to your answers. It is not sent if your browser has Global Privacy Control or Do Not '
            'Track turned on, and in the European Economic Area, the United Kingdom, and Switzerland it is sent only if you '
            'have accepted analytics in the consent message.</p>\n'),
        'ANSWERS_SPAM': ', and on NCLEX answer data',
        'ANSWERS_RETENTION': 'Anonymous NCLEX answer data is kept for as long as we use it to measure item difficulty. ',
    }
_RESPONSE_DATES = sorted(x['collect_responses'] for x in load_json('fields.json').get('exams', [])
                         if x.get('engine') == 'ngn' and x.get('collect_responses'))
for _d in _RESPONSE_DATES:
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', _d):
        raise SystemExit(f'fields.json collect_responses must be a YYYY-MM-DD date, got {_d!r}')
RESPONSES_SINCE = _RESPONSE_DATES[0] if _RESPONSE_DATES else ''
if RESPONSES_SINCE:
    _rs = datetime.date.fromisoformat(_RESPONSE_DATES[-1])
    _old = datetime.datetime.strptime(LEGAL_UPDATED['privacy.html'], '%B %d, %Y').date()
    if _rs > _old: LEGAL_UPDATED['privacy.html'] = f"{_rs.strftime('%B')} {_rs.day}, {_rs.year}"
def with_attempts_text(t, since):
    """Adds the practice test counts (#1836) to the policy text above; without a date it changes nothing."""
    if not since: return t
    t = dict(t)
    t['ANSWERS_SENT'] = ('Your quiz answers are processed in your browser and are not sent to us, except the anonymous '
                         + ('practice test counts and NCLEX answer data' if t['ANSWERS_SECTION'] else 'practice test counts')
                         + ' described below.')
    t['ANSWERS_SECTION'] = (
        '    <h3>Anonymous practice test counts</h3>\n'
        '    <p>When you finish a practice test or topic quiz on any exam other than the NCLEX, your browser sends us the '
        'exam, the type of test (practice or timed; full, topic, state, or review), and how many questions it had, how many '
        'you answered, and how many you got right. We store these with the date (not the time). We do not receive which '
        'questions you saw or the answers you chose, and we do not store your name, email address, IP address, or anything '
        'that links one test to another or to you. To limit abuse, each submission counts against the same daily IP hash '
        'described under Spam prevention. We use these counts only to see how much each exam is used and to improve the '
        'Site. They are not sent if your browser has Global Privacy Control or Do Not Track turned on, and in the European '
        'Economic Area, the United Kingdom, and Switzerland they are sent only if you have accepted analytics in the consent '
        'message.</p>\n') + t['ANSWERS_SECTION']
    t['ANSWERS_SPAM'] = ', on practice test counts' + t['ANSWERS_SPAM']
    t['ANSWERS_RETENTION'] = 'Anonymous practice test counts are kept for as long as we use them to measure use of the Site. ' + t['ANSWERS_RETENTION']
    t['HISTORY_SENT'] = 'We never receive this saved data; the anonymous counts described below are sent separately when you finish a test.'
    return t
if ATTEMPTS_SINCE:
    _as = datetime.date.fromisoformat(ATTEMPTS_SINCE)
    if _as > datetime.datetime.strptime(LEGAL_UPDATED['privacy.html'], '%B %d, %Y').date():
        LEGAL_UPDATED['privacy.html'] = f"{_as.strftime('%B')} {_as.day}, {_as.year}"
def legal(fname, label, title, desc, inner):
    body = body_template('legal.html', crumbs=crumbs('', [(None, label)]), label=e(label),
                         updated=LEGAL_UPDATED.get(fname, upd), inner=inner)
    FILES[fname] = page(fname, title, desc, body, '', [crumb_schema([(fname, label)])])

# NCLEX legal notices (#1571). NCLEX_DISCLAIMER is the wording Trevor approved on 2026-12-12: use it verbatim
# (banner, one-time acknowledgement, legal pages). The trademark line follows NCSBN's descriptive-use terms: never
# "official", no logos. The NCLEX section joins the disclaimer and terms when an NCLEX exam goes live (#1605, #1606);
# until then it shows only on the hidden NCLEX pages. Bump LEGAL_UPDATED for both pages in the launch PR.
NCLEX_DISCLAIMER = (
    'Educational exam practice only. Pass the License is not affiliated with or endorsed by NCSBN. These questions, '
    'answers and explanations were written for exam practice and have not been reviewed by a licensed nurse or other '
    'clinician. They are not medical, nursing or clinical advice. Never use them to make decisions about patient care, '
    "medications, doses or treatment. Always follow your nursing program, your facility's policies, current clinical "
    'guidelines and product labeling, and the direction of your instructor or a licensed health care provider. '
    'Guidelines change, and this content may contain errors or be out of date. Using this site does not guarantee you '
    'will pass the NCLEX. If you find an error, please report it with the button on the question.')
NCLEX_TM_MARK = ('NCLEX&reg;, NCLEX-RN&reg; and NCLEX-PN&reg; are registered trademarks of NCSBN, which is not affiliated '
                 'with Pass the License.')
NCLEX_TM = NCLEX_TM_MARK + (' Next Generation NCLEX (NGN) is NCSBN&#39;s name for the current exam format and is used '
            'here only to describe it.')
NCLEX_POLICY = ('We never accept or publish recalled NCLEX questions. Every practice item is original and cites its '
                'sources, and every correction is listed in our <a href="/nclex-corrections.html">NCLEX correction log</a>.')
NCLEX_CORRECTIONS = 'nclex-corrections.html'
NCLEX_LIVE = any(x.get('engine') == 'ngn' and x.get('live') for x in load_json('fields.json').get('exams', []))
def nclex_legal_section():
    return content('legal/nclex.html', nclex_disclaimer=e(NCLEX_DISCLAIMER), nclex_tm=NCLEX_TM, nclex_policy=NCLEX_POLICY)
def nclex_banner():
    """Top of every NCLEX page: the short disclaimer with the full text behind Read the full disclaimer."""
    return ('<aside class="nclex-banner" aria-label="NCLEX practice disclaimer"><p><b>Educational exam practice only.</b> '
            'Pass the License is not affiliated with or endorsed by NCSBN.</p>'
            f'<details><summary>Read the full disclaimer</summary><p>{e(NCLEX_DISCLAIMER)}</p><p>{NCLEX_POLICY}</p></details></aside>')
def nclex_notices():
    """Top of every NCLEX practice page: the banner, then the one-time acknowledgement (shown by ngn-legal.js only
    until the reader chooses I understand on this device; it hides the practice tools until then)."""
    return (nclex_banner() +
            '<section class="nclex-ack" id="ngn-ack" aria-labelledby="ngn-ack-h" hidden><h2 id="ngn-ack-h">Before you start</h2>'
            f'<p>{e(NCLEX_DISCLAIMER)}</p><button type="button" class="btn ngn-ack-ok">I understand</button></section>')
def nclex_footer():
    """Bottom of every NCLEX page: the trademark attribution."""
    return f'<p class="nclex-tm fine">{NCLEX_TM}</p>'

legal('disclaimer.html', 'Disclaimer', 'Disclaimer | Pass the License', 'Pass the License is a study aid only and is not affiliated with any testing provider or regulator.',
      content('legal/disclaimer.html', CONTACT=CONTACT, fields_text=FIELDS_TEXT) + (nclex_legal_section() if NCLEX_LIVE else ''))
legal('privacy.html', 'Privacy policy', 'Privacy Policy | Pass the License', 'What Pass the License collects, how cookies, ads and analytics work, how long data is kept, and your privacy rights and choices.',
      content('legal/privacy.html', CONTACT=CONTACT, **{'HISTORY_SENT': 'This data never leaves your device and is never sent to us.',
         **with_attempts_text(privacy_answer_text(RESPONSES_SINCE), ATTEMPTS_SINCE)}))
legal('terms.html', 'Terms of use', 'Terms of Use | Pass the License', 'The rules for using Pass the License: personal study use, our content, what is not allowed, no warranty, and limits on liability.',
      content('legal/terms.html', CONTACT=CONTACT) + (nclex_legal_section() if NCLEX_LIVE else ''))

# ---------------------------------------------------------------- guides (issues #201, #206)
# Each guide is one plain-text file in content/guides/ (format in guide_format.py, shared with
# scripts/guide_pdf.py so the web page and the PDF always say the same thing). Files starting
# with "_" are layout samples: always noindex and never listed once the guides are live. Until
# the launch switch (#214) every guide page and the index are noindex, out of the sitemap and
# not linked from anywhere.
GUIDE_STAGES = guide_format.STAGES
GUIDE_DIR = os.path.join(CONTENT, 'guides')
SHEET_PDF_DIR = os.path.join(SRC, 'sheet-pdfs')  # <slug>.pdf + .pdf.src + -pin.jpg, made by scripts/sheet_pdf.py (#1750)
SHEET_PDF_FILES = []  # (slug, has_pin) copied to /assets/sheets/
GUIDE_PDF_DIR = os.path.join(SRC, 'guides')  # <slug>.pdf + <slug>.pdf.src, made by scripts/guide_pdf.py (#206)
HIDDEN_PAGES = set()  # built but noindex and kept out of the sitemap (guides, retake rules) until GUIDES_LIVE
if not COST['live']: HIDDEN_PAGES.add(COST_PAGE)  # license cost calculator (#1754)
if not REAL_ESTATE_LIVE: HIDDEN_PAGES.update(RE_PAGES)  # real estate preview pages (#918)

def guide_source_hash(path):
    """What a guide PDF was made from; a mismatch means the PDF is out of date."""
    import hashlib
    h = hashlib.sha256()
    for f in (path, os.path.join(GUIDE_DIR, 'author.json')):
        with open(f, 'rb') as fh: h.update(fh.read())
    return h.hexdigest()

def load_guides():
    guides = []
    for path in sorted(glob.glob(os.path.join(GUIDE_DIR, '*.txt'))):
        name = os.path.basename(path)[:-4]
        g = guide_format.parse(path, name)
        g.update(slug=name.lstrip('_'), sample=name.startswith('_'), order=int(g.get('order') or 50), src=path)
        g['page'] = f"guides/{g['slug']}.html"
        if GUIDES_LIVE and not g['sample'] and g['has_placeholders']:
            raise SystemExit(f"Guide {name}: still has [TREVOR: ...] placeholders; finish or remove them before launch")
        guides.append(g)
    return guides

GUIDES = load_guides()
LISTED_GUIDES = [g for g in GUIDES if not (GUIDES_LIVE and g['sample'])]
_gby = {g['slug']: g for g in GUIDES}
for g in GUIDES:
    for r in ([g['next']] if g.get('next') else []) + g['related']:
        if r not in _gby: raise SystemExit(f"Guide {g['slug']}: links to unknown guide '{r}'")

# ---------------------------------------------------------------- shared exam pages (issue #1132)
# One template (templates/exam.html) for every exam in the registry (content/fields.json): a national exam gets
# one page; a state-run exam gets a hub page (general practice and the state list) and one page per state with
# questions. Hidden exams are built noindex, out of the sitemap and unlinked. Each page has "Your progress" and
# "Your weak spots" (assets/progress.js, this device only), the quiz, the exam at a glance, what it covers, and
# a side column with this field's guides.
REG_PAGES = set()
def _reg_minutes(m):
    h, r = divmod(m, 60)
    return ' '.join(x for x in (plural(h, 'hour') if h else '', plural(r, 'minute') if r else '') if x)
def _reg_rail(x, f, p):
    gl = [g for g in LISTED_GUIDES if guide_format.track_for(g) == f['slug']]
    out = ''
    if gl:
        out += (f'<nav aria-label="{e(f["name"])} guides"><h2>{e(f["name"])} guides</h2><ul>' +
                ''.join(f'<li><a href="{p}{g["page"]}">{e(g.get("short") or g["h1"])}</a></li>' for g in gl[:6]) + '</ul></nav>')
    if x['kind'] == 'state-run':
        out += f'<p class="rail-plan"><a href="{p}{x["page"]}#states">All states for {e(x["name"])}</a></p>'
    return out
def _reg_study(x, p):
    """(note, rail) linking a registry exam's flashcards and cheat sheets (#1205), like the insurance exam pages.
    A hidden exam links only its own hidden deck and sheet."""
    fd = next((d for d in FC_DECKS if d.get('registry') and d['slug'] == x['slug'] and d['cards']), None)
    fc, cs, tp = (f"{p}flashcards/{fd['slug']}.html" if fd else ''), cheat_page(x['slug']), cheat_topics(x['slug']) if cheat_page(x['slug']) else []
    note = rail = ''
    if fc:
        note += f'<p class="note">Prefer short cards? <a href="{fc}">Study {e(x["name"])} flashcards</a>.</p>'
        rail += f'<nav aria-label="Flashcards"><h2>Flashcards</h2><ul><li><a href="{fc}">{e(x["name"])} flashcards</a></li></ul></nav>'
    if cs:
        note += (f'<p class="note cs-link">Want the key facts on paper? <a href="{p}{cs}">Print cheat sheet</a>' +
                 (' or a topic sheet: ' + ', '.join(f'<a href="{p}{t["page"]}">{e(t["title"])}</a>' for t in tp) if tp else '') + '</p>')
        rail += (f'<nav aria-label="Cheat sheet"><h2>Cheat sheet</h2><ul><li><a href="{p}{cs}">Print cheat sheet</a></li>' +
                 ''.join(f'<li><a href="{p}{t["page"]}">{e(t["title"])}</a></li>' for t in tp) + '</ul></nav>')
    return note, rail
def _reg_state_facts(x, c):
    """This state's own exam facts (#1163), or None when the exam has no state_facts file or no state."""
    return (x.get('state_facts') or {}).get(c) if c else None
def _reg_split(x, total):
    """(national, state) question counts for a state's full exam of `total` questions (#1163)."""
    nat = int(total * x['national_share'] / 100 + 0.5)  # round half up
    return nat, total - nat
def _reg_scale(fns, n):
    """Scale section counts to add up to n, largest remainder first (ties go to the earlier section)."""
    total = sum(v['count'] for v in fns.values()) or 1
    raw = {k: n * v['count'] / total for k, v in fns.items()}
    out = {k: int(v) for k, v in raw.items()}
    for k in sorted(raw, key=lambda k: (raw[k] - out[k], -list(raw).index(k)), reverse=True)[:n - sum(out.values())]:
        out[k] += 1
    return out
def _reg_facts(x, state_name='', c=None):
    sf = _reg_state_facts(x, c)
    if x.get('state_facts') and not c:  # hub page of a per-state exam: every number is set by the state
        rows = [('Questions', 'Set by each state'), ('Time', 'Set by each state'), ('Passing score', 'Set by each state'),
                ('Test given by', str(x['facts']['vendor']))]
        return ''.join(f'<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>' for k, v in rows)
    if sf:
        rows = [('Questions', f"{sf['questions']}" if sf['questions'] else 'Not published by the state'),
                ('Time', sf['time_limit'] or 'Not stated by the state'),
                ('Passing score', sf['passing'] or 'Not published by the state'),
                ('Test given by', sf['agency'] or str(x['facts']['vendor']))]
        return ''.join(f'<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>' for k, v in rows)
    fa = x['facts']
    rows = [('Questions', f"{fa['questions']} scored" + (f", including {fa['state_questions']} on {state_name or 'state'} law" if x['kind'] == 'state-run' else '')),
            ('Time', _reg_minutes(fa['minutes']) if isinstance(fa['minutes'], int) else str(fa['minutes'])),
            ('Passing score', f"{fa['passing_score']}%" if isinstance(fa['passing_score'], (int, float)) else str(fa['passing_score'])),
            ('Test vendor', str(fa['vendor']))]
    return ''.join(f'<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>' for k, v in rows if v)
def _reg_spec(x, state=None):
    fns = {k: dict(v) for k, v in x['functions'].items()}
    total = sum(v['count'] for v in fns.values())
    sf = _reg_state_facts(x, state[0]) if state else None
    if sf and sf['questions']:  # the state's own exam size (#1163): national share from the general sections
        nat, st_n = _reg_split(x, sf['questions'])
        for k, v in _reg_scale(fns, nat).items():
            fns[k]['count'] = v
        fns = {k: v for k, v in fns.items() if v['count']}
        total = nat
    if state:
        c, qs = state
        topics = list(dict.fromkeys(q['sec'] for q in qs))
        n = min(st_n if sf and sf['questions'] else x['facts']['state_questions'], len(qs))
        fns[f'{STATE_NAMES[c]} state portion'] = {'name': f'{STATE_NAMES[c]} state portion', 'count': n, 'keys': topics, 'line': f'{STATE_NAMES[c]} law'}
        total += n
    passing = x['facts']['passing_score'] if isinstance(x['facts']['passing_score'], (int, float)) else ''
    if sf and sf['passing_pct']:
        passing = sf['passing_pct']
    return {'name': x['name'], 'questions': total, 'minutes': x['facts']['minutes'] if isinstance(x['facts']['minutes'], int) else round(total * 1.5),
            'passing_score': passing, 'functions': fns, 'source_url': (sf or {}).get('official_page') or x['source_url'], 'section_label': 'section',
            'official_note': (x.get('result_note', '') + ' ' if x.get('result_note') else '') +   # #1534: e.g. a scaled-score exam
                             'This practice result is not an official result or a guarantee of passing.'}
def _reg_key_facts(x, c=None):
    """(questions, time, passing score, given by) for one registry exam page, each None when the page has no single
    value for it (a per-state hub, or a state that does not publish it). Feeds the FAQs and title-band card (#1625)."""
    sf = _reg_state_facts(x, c)
    if x.get('state_facts') and not c:
        return None, None, None, str(x['facts']['vendor'])
    if sf:
        return sf['questions'] or None, sf['time_limit'] or None, sf['passing'] or None, sf['agency'] or str(x['facts']['vendor'])
    fa = x['facts']
    mins = _reg_minutes(fa['minutes']) if isinstance(fa['minutes'], int) else str(fa['minutes'])
    ps = f"{fa['passing_score']:g}%" if isinstance(fa['passing_score'], (int, float)) else str(fa['passing_score'])
    keep = lambda v: None if not v or v.startswith(('Set by', 'Not ')) else v
    return fa['questions'] or None, keep(mins), keep(ps), str(fa['vendor'])

def _reg_faqs(x, name, spec, c=None):
    """Issue #1625: registry exam pages get the FAQ block the older exam pages have. Exam facts cite the official
    exam page the at-a-glance table is checked against; the two about this site carry no source."""
    qn, mins, ps, by = _reg_key_facts(x, c)
    src = ('Official exam page', spec['source_url'])
    out = []
    if isinstance(qn, int):
        out.append((f'How many questions are on the {name} exam?', f'The exam has {qn} scored questions' +
                    (f", including {x['facts']['state_questions']} on state law" if x['kind'] == 'state-run' and not c else '') + '.') + src)
    if mins:
        out.append((f'How long is the {name} exam?', f'You get {mins}.' if mins[0].isdigit() else f'{mins}.') + src)
    if ps:
        out.append((f'What score do I need to pass the {name} exam?', f'You need {ps} to pass.' if ps[0].isdigit() else f'{ps}.') + src)
    if by and not by.startswith('Set by'):
        out.append((f'Who gives the {name} exam?', by.rstrip('.') + '.') + src)
    out.append((f'Is this {name} practice test free?', 'Yes. Every question, explanation and practice exam here is free, and you do not need an account.'))
    out.append(('Are these the real exam questions?', 'No. They are independent practice questions written from official sources, each with an '
                'explanation. Real exam questions are confidential. Pass the License is not affiliated with the exam provider.'))
    return out

def _reg_page(x, f, path, h1, lede, crumb_items, exam_key, files, lines, spec, state_block, title, desc, state=None):
    p = '../' * path.count('/')
    topics = {k: v['name'] for k, v in x['functions'].items()}
    if state:
        topics.update({t: t for t in spec['functions'][f'{STATE_NAMES[state]} state portion']['keys']})
    _deck = ' data-deck="' + e(x['slug']) + '"' if state and any(d.get('registry') and d['slug'] == x['slug'] and d['cards'] for d in FC_DECKS) else ''  # term links (#1204)
    quiz = (f'<div class="quiz" id="practice" data-quiz data-exam="{e(exam_key)}"{_deck} data-lines="{e(lines)}" data-files="{files}" '
            f'data-securities="{e(json.dumps(spec, separators=(",", ":")))}" data-title="Build your practice test">'
            '<p class="quiz-loading" role="status">Loading practice test... If it does not open, <a href="">reload this page</a>.</p>'
            '<noscript><p class="note">Turn on JavaScript to take the practice test.</p></noscript></div>')
    fn = ''.join(f'<div class="fn">{e(v["name"])}<span>' +
                 ('' if x.get('state_facts') else f'{v["count"]} on the exam, ') +  # per-state exams (#1163): counts vary by state
                 f'{plural(sum(q["sec"] == k for q in x["qs"]), "practice question")}</span></div>'
                 for k, v in x['functions'].items())
    name = e(x['name'] if not state else f'{STATE_NAMES[state]} {x["name"]}')
    faqs = _reg_faqs(x, x['name'] if not state else f'{STATE_NAMES[state]} {x["name"]}', spec, state)
    blocks = (f'<section class="block narrow" id="exam-facts"><h2>{name} at a glance</h2><dl class="facts glance">{_reg_facts(x, STATE_NAMES.get(state, ""), state)}</dl>'
              f'<p class="note">Exam facts from the <a href="{e(spec["source_url"])}" target="_blank" rel="noopener">official exam page</a>. '
              'Always confirm with the exam provider before you test.</p>' + _reg_study(x, p)[0] + '</section>'
              '<section class="block narrow" id="sections"><h2>What the exam covers</h2>'
              '<p class="sub">A full practice exam takes as many questions from each part as the real exam scores.</p>'
              + (f'<p class="note outline-note">{e(x["outline_note"])}' +   # #1534: the outline this exam is built to
                 (f' <a href="{e(x["outline_url"])}" target="_blank" rel="noopener">See the outline</a>.' if x.get('outline_url') else '') + '</p>'
                 if x.get('outline_note') else '') +
              f'<div class="tlist fnlist">{fn}</div></section>' + state_block +
              # #1625: the same How to use and FAQ blocks as the older exam pages
              '<section class="block narrow prose" id="how-to-use"><h2>How to use this practice</h2><p>Start with short sets in practice mode to '
              'learn the material. Every question has an explanation. When you are scoring well, take a full practice exam with the timer on. Your results break down by section so you can see where '
              'to study next.</p><p>A practice score is not an official result. Independent study material, not affiliated with the exam '
              'provider.</p></section>'
              f'<section class="block narrow" id="faqs"><h2>{name} FAQs</h2>{faq_html(faqs)}</section>')
    qn, _m, _ps, _by = _reg_key_facts(x, state)
    _pct = spec['passing_score'] if isinstance(spec['passing_score'], (int, float)) and spec['passing_score'] else None
    side = hero_side([(qn if isinstance(qn, int) else None, 'questions on the exam'), (f'{_pct:g}%' if _pct else None, 'to pass'),
                      (len(x['qs']) + (len(x['states'][state]) if state else 0), 'practice questions')])
    body = exam_shell(p, crumb_items, field_icon(f['icon']), h1, lede,
        _reg_byline(f) + (f'<p class="note">Not testing in {e(STATE_NAMES[state])}? <a href="{p}{x["page"]}#states">Change state</a></p>' if state else ''),
        exam_key, spec['passing_score'], topics, quiz, blocks,
        outlines=None if state or x.get('state_facts') else [{k: v['count'] for k, v in x['functions'].items()}], rail=_reg_study(x, p)[1] + _reg_rail(x, f, p), hero_side=side)
    hide = not x['live']
    FILES[path] = page(path, title, desc, body, 'exams.html', [crumb_schema(crumb_items[:-1] + [(path, crumb_items[-1][1])]), faq_schema(faqs)], noindex=hide)
    REG_PAGES.add(path)
    if hide: HIDDEN_PAGES.add(path)

# NCLEX exam pages (#1604): the NGN practice modes (assets/ngn-sim.js, #1569) on the exam's published bank, with
# the at-a-glance facts, a scoring explainer, the test plan categories, notes for repeat test-takers and
# internationally educated nurses, flashcards and cheat sheets, and FAQs. Facts come from content/nclex_exams.json
# (each with its official source). The bank ships as assets/ngn-<slug>.js. Hidden until the exam's `live` flag
# (#1605, #1606), which fields.py only allows once the published bank fills the minimum-length form.
NCLEX_FACTS = load_json('nclex_exams.json')
NGN_DATA_FILES = {}
_NGN_KEEP = ('item_id', 'exam', 'case_id', 'case_step', 'ncjmm_function', 'client_need', 'topic', 'subtopic',
             'item_type', 'is_trend', 'stem', 'instructions', 'exhibit_refs', 'exhibit', 'layout', 'key',
             'scoring_model', 'scoring_unit', 'max_points', 'ui_constraints', 'rationale_overall',
             'rationale_by_option', 'teaching_point', 'references', 'body_system')
def _ngn_counts(x):
    """(standalone items, case studies) in an NGN exam's published bank."""
    return sum(1 for it in x['ngn']['items'] if not it['case_id']), len(x['ngn']['cases'])
def _ngn_data_js(x):
    data = {'exam': x['prefix'], 'slug': x['slug'], 'needs': {c: s['name'] for c, s in x['sections'].items()},
            'items': [{k: it[k] for k in _NGN_KEEP if k in it} for it in x['ngn']['items']],
            'cases': [{k: c[k] for k in ('case_id', 'exam', 'title', 'setting', 'client_summary', 'tabs', 'item_ids')}
                      for c in x['ngn']['cases']]}
    return ('window.PTL_NGN_DATA=window.PTL_NGN_DATA||{};window.PTL_NGN_DATA[' + json.dumps(x['slug']) + ']=' +
            json.dumps(data, ensure_ascii=True, separators=(',', ':')).replace('</', '<\\/') + ';\n')
def _ngn_faqs(x):
    nf, fa, nm = NCLEX_FACTS, x['facts'], x['name']
    bul = ('NCLEX Candidate Bulletin', nf['bulletin_url'])
    return [
        (f'How many questions are on the {nm}?', f"Between {fa['questions']} and {fa['max_questions']} items. The shortest exam is "
         f"{fa['content_items']} content items, {fa['case_studies']} case studies of 6 items each and {fa['pretest']} unscored pretest items.") + bul,
        (f'How long is the {nm}?', f"{nf['time'][0].upper() + nf['time'][1:]}. {nf['breaks']}") + bul,
        (f'What score do I need to pass the {nm}?', 'There is no set percentage. The exam is adaptive and ends with a pass or fail '
         'once the computer is 95 percent sure your ability is above or below the passing standard, or at 150 items, or when time runs out.') + bul,
        (f'How much does the {nm} cost?', f"{nf['fee']['now']}. From February 1, 2027 it is {nf['fee']['change'][0].lower() + nf['fee']['change'][1:]}",
         nf['fee']['source'], nf['fee']['source_url']),
        (f'How soon can I retake the {nm}?', nf['retakes']) + bul,
        ('Does the NCLEX give partial credit?', 'Yes, on many Next Generation item types. Select-all-that-apply items give a point for each '
         'right choice and take one away for each wrong one (never below zero); drop-downs, matrix rows and bow-tie targets score one '
         'point each; cause-and-effect pairs score only when both parts are right.', nf['scoring_source'], nf['scoring_url']),
        (f'Is this {nm} practice free?', 'Yes. Every item, case study and practice exam here is free, and you do not need an account.'),
        ('Are these real NCLEX questions?', 'No. They are independent practice items written from official sources, each with a rationale. '
         'Real exam items are confidential. NCLEX is a registered trademark of NCSBN, which is not affiliated with Pass the License.'),
    ]
def _ngn_page(x, f):
    nf, ex, fa = NCLEX_FACTS, NCLEX_FACTS['exams'][x['prefix']], x['facts']
    nm, n_items, n_cases = e(x['name']), *_ngn_counts(x)
    other = 'PN' if x['prefix'] == 'RN' else 'RN'
    vd = datetime.date.fromisoformat(nf['verified'])
    rows = [('Questions', f"{fa['questions']} to {fa['max_questions']} items"),
            ('Shortest exam', f"{fa['content_items']} content items, {fa['case_studies']} case studies ({6 * fa['case_studies']} items) "
                              f"and {fa['pretest']} unscored pretest items"),
            ('Time', nf['time']), ('How you pass', str(fa['passing_score'])),
            ('Fee', f"{nf['fee']['now']} today. {nf['fee']['change']}"), ('Retakes', nf['retakes']),
            ('On-screen tools', nf['tools']), ('Test given by', str(fa['vendor']))]
    facts = ''.join(f'<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>' for k, v in rows)
    study_note, study_rail = _reg_study(x, '')
    cats = ''.join(f'<div class="fn">{e(s["name"])}<span>{e(ex["ranges"][c])} of the exam, '
                   f'{plural(sum(1 for it in x["ngn"]["items"] if it["client_need"] == c), "practice item")}</span></div>'
                   for c, s in x['sections'].items())
    pr = ex['pass_rates']
    faqs = _ngn_faqs(x)
    blocks = (
        f'<section class="block narrow" id="exam-facts"><h2>The {nm} at a glance</h2><dl class="facts glance">{facts}</dl>'
        f'<p class="note">Exam facts checked on <time datetime="{vd.isoformat()}">{vd.strftime("%B")} {vd.day}, {vd.year}</time> against the '
        f'<a href="{e(nf["bulletin_url"])}" target="_blank" rel="noopener">NCLEX Candidate Bulletin</a>, the '
        f'<a href="{e(ex["test_plan_url"])}" target="_blank" rel="noopener">2026 test plan</a> and '
        f'<a href="{e(nf["fee"]["source_url"])}" target="_blank" rel="noopener">NCSBN&#39;s fee notice</a>. '
        'Your board of nursing sets the rules for registering, so confirm with it before you test.</p>' + study_note + '</section>'
        '<section class="block narrow prose" id="scoring"><h2>How the NCLEX is scored</h2>'
        '<p>The NCLEX is a computerized adaptive test. After each answer the computer re-estimates your ability and picks the next '
        'item. It stops in one of three ways: once it is 95 percent sure you are above or below the passing standard (after the '
        f'minimum {fa["questions"]} items), at the maximum of {fa["max_questions"]} items, or when the 5 hours run out. If time runs out '
        'before the minimum, the result is a fail. There is no set percentage to pass.</p>'
        '<p>Many Next Generation items give partial credit, and that is what students misread most:</p><ul>'
        '<li><b>Plus/minus</b> (select all that apply, highlight, multiple-response grids): a point for each right choice and one '
        'taken away for each wrong one, never below zero. Picking everything to be safe costs points.</li>'
        '<li><b>One point per part</b> (drop-downs, matrix rows, drag-and-drop blanks, bow-tie targets, select N): each part scores '
        'on its own, with nothing taken away.</li>'
        '<li><b>Paired</b> (cause-and-effect rationale items): the point needs both halves right.</li></ul>'
        '<p>Our practice scores every item by these rules and shows the points you earned on each part. NCSBN uses partial scores '
        'in its ability estimate but does not publish the weights, so our percentages describe your practice, not a pass or fail. '
        f'<a href="{e(nf["scoring_url"])}" target="_blank" rel="noopener">NCSBN on its scoring models</a>.</p></section>'
        '<section class="block narrow" id="sections"><h2>What the exam covers</h2>'
        '<p class="sub">The test plan splits the exam into eight client need categories. A full practice exam takes as many '
        'content items from each as the minimum-length exam does, plus 3 case studies that walk one client through the six '
        f'clinical judgment steps.</p><div class="tlist fnlist">{cats}</div>'
        f'<p class="note">{plural(n_items, "standalone practice item")} and {plural(n_cases, "case study", "case studies")} so far. '
        f'Ranges from the <a href="{e(ex["test_plan_url"])}" target="_blank" rel="noopener">2026 {nm} test plan</a>, in effect '
        'April 1, 2026 to March 31, 2029.</p></section>'
        '<section class="block narrow prose" id="retake"><h2>Taking it again</h2>'
        f'<p>You are not alone: in 2025, {e(pr["repeat_us"])} of U.S.-educated candidates retaking the {nm} passed, against '
        f'{e(pr["first_us"])} of first-time takers. You need at least 45 test-free days between attempts.</p>'
        '<p>If you did not pass, NCSBN sends a Candidate Performance Report showing how you did in each test plan area and each '
        'clinical judgment step. Our practice exam results use the same two breakdowns, so you can match them up: start with '
        'topic quizzes in your weakest categories, then take a full practice exam under the 5-hour clock.</p>'
        f'<p class="note">Pass rates from <a href="{e(nf["pass_rates_url"])}" target="_blank" rel="noopener">{e(nf["pass_rates_source"])}</a>.</p></section>'
        '<section class="block narrow prose" id="international"><h2>Educated outside the United States?</h2>'
        f'<p>In 2025, {e(pr["first_intl"])} of internationally educated candidates taking the {nm} for the first time passed. '
        'The exam is the same for everyone and is written to U.S. practice: it says "client", uses U.S. units such as mg/dL '
        'and lb, and expects U.S. scope of practice and delegation rules. Our items follow the same conventions, and every '
        'rationale explains the reasoning, not only the answer.</p>'
        '<p>Your board of nursing decides what you need before you can register, such as a credentials review or an English '
        'test, so check its requirements first.</p></section>'
        '<section class="block narrow prose" id="how-to-use"><h2>How to use this practice</h2><p>Start with topic quizzes in '
        'practice mode: every answer shows the points you earned and a rationale for each option. Add case studies once the '
        'single items feel easier. When you are scoring well, take a full practice exam: like the real one it has a 5-hour '
        'clock, an on-screen calculator and no going back, and it saves your place if you need to stop.</p>'
        f'<p>Studying for the {"NCLEX-PN" if other == "PN" else "NCLEX-RN"} instead? Its items are written for '
        f'{"practical and vocational nurse" if other == "PN" else "registered nurse"} scope, so use that exam&#39;s page.</p>' +
        compare_note(x['slug']) +  # #1749: NCLEX-RN vs NCLEX-PN guide
        '<p>Independent study material. NCLEX, NCLEX-RN and NCLEX-PN are registered trademarks of NCSBN, which is not affiliated '
        'with Pass the License.</p></section>'
        f'<section class="block narrow" id="faqs"><h2>{nm} FAQs</h2>{faq_html(faqs)}</section>'
        f'<section class="block narrow prose"><p>{NCLEX_POLICY}</p><p><a href="/disclaimer.html#nclex">Full NCLEX disclaimer</a></p>'
        + nclex_footer() + '</section>')  # #1571; #1793: the full text shows once (the Before you start card) and opens from the banner
    quiz = (nclex_notices() +  # #1571: banner and one-time acknowledgement before the practice tool
            f'<div class="ngn-sim-host" id="practice" data-ngn-sim="@{e(x["slug"])}" data-ngn-src="ngn-{e(x["slug"])}.js"'
            + (' data-ngn-collect="1"' if x.get('collect_responses') else '') + '>'
            '<p class="quiz-loading" role="status">Loading practice... If it does not open, <a href="">reload this page</a>.</p>'
            '<noscript><p class="note">Turn on JavaScript to practice.</p></noscript></div>')
    crumb = field_crumb(f['slug']) + [(None, x['name'])]
    lede = (f"Free {x['name']} practice built to the 2026 test plan: full practice exams under the 5-hour clock, case studies "
            "and topic quizzes, scored with the same partial-credit rules as the real exam.")
    side = hero_side([(fa['max_questions'], 'items at most'), (n_items + 6 * n_cases, 'practice items')])
    body = exam_shell('', crumb, field_icon(f['icon']), f"{x['name']} practice test", lede, _reg_byline(f), x['slug'], '',
                      {c: s['name'] for c, s in x['sections'].items()}, quiz, blocks,
                      outlines=[{c: s['count'] for c, s in x['sections'].items()}], rail=study_rail + _reg_rail(x, f, ''),
                      hero_side=side)
    NGN_DATA_FILES[f"ngn-{x['slug']}.js"] = _ngn_data_js(x)  # written to assets/ with the other NGN scripts
    hide = not x['live']
    FILES[x['page']] = page(x['page'], ttl(f"Free {x['name']} Practice Test"),
        f"Free {x['name']} practice test: 85 to 150 item practice exams with a 5-hour clock, case studies and partial-credit "
        "scoring, built to the 2026 test plan.",
        body, 'exams.html', [crumb_schema(crumb[:-1] + [(x['page'], x['name'])]), faq_schema(faqs)], noindex=hide)
    REG_PAGES.add(x['page'])
    if hide: HIDDEN_PAGES.add(x['page'])

for _f in REGISTRY_FIELDS:
    for _x in _f['exams']:
        if _x.get('engine') == 'ngn':
            _ngn_page(_x, _f)  # NCLEX (#1604): its own page, built (hidden) even before items are published
            continue
        if not _x['qs']:
            continue  # nothing to practice yet
        _fam = _fam_of(_x)  # a family's exams sit under its hub page (#1364)
        _crumb = field_crumb(_f['slug']) + ([(_fam_hub(_fam), _fam.get('short') or _fam['name'])] if _fam else []) + [(None, _x['name'])]
        if _x['kind'] == 'national':
            _reg_page(_x, _f, _x['page'], f"{_x['name']} practice test",
                f"Free {_x['name']} practice: {plural(len(_x['qs']), 'question')}, each with an explanation and its source.",
                _crumb, _x['slug'], f"q-{_x['slug']}.js", 'General', _reg_spec(_x), _cmp_block(_x['slug']),
                ttl(f"Free {_x['name']} Practice Test"), _reg_meta(_x))
            continue
        _states = sorted(_x['states'], key=lambda c: STATE_NAMES[c])
        _grid = ''.join(f'<a href="{{p}}{_reg_state_page(_x, c)}">{e(STATE_NAMES[c])}<span>{plural(len(_x["states"][c]), "state question")}</span></a>' for c in _states)
        _surls = {c: '/' + _reg_state_page(_x, c)[:-5] for c in _states}
        # #1204: once the visitor has a state (state.js, this device only), the hub offers that state's test first.
        _mine = (f'<p class="field-state" data-field-state hidden>Your state: <b data-state-show></b>. '
                 f'<a href="#states" data-state-href=\'{json.dumps(_surls, separators=(",", ":"))}\'>Open your state&#39;s practice test</a>. '
                 '<button type="button" class="linklike" data-state-open>Change state</button></p>')
        _sblock = (f'<section class="block" id="states"><h2>Pick your state</h2><p class="sub">Each state page adds that state\'s law to the general questions.</p>'
                   f'{_mine}<div class="tlist">{_grid}</div></section>')
        _reg_page(_x, _f, _x['page'], f"{_x['name']} practice test",
            f"Free {_x['name']} practice: {plural(len(_x['qs']), 'general question')} here, plus state law on each state page.",
            _crumb, _x['slug'], f"q-{_x['slug']}.js", 'General', _reg_spec(_x), _sblock.replace('{p}', '') + _cmp_block(_x['slug']),
            ttl(f"Free {_x['name']} Practice Test"), f"Free {_x['name']} practice test: general questions here and your state's law on its state page.")
        for c in _states:
            _sq, _nm, _path = _x['states'][c], STATE_NAMES[c], _reg_state_page(_x, c)
            _secs = ''
            for _tp in dict.fromkeys(q['sec'] for q in _sq):
                _tq = [q for q in _sq if q['sec'] == _tp]
                _secs += (f'<details class="sect"{" open" if not _secs else ""}><summary><h3>{e(_tp)}</h3><span>{plural(len(_tq), "question")}</span></summary>'
                          f'<div class="study">{study_list(_tq)}</div></details>')
            _sblock = f'<section class="block narrow" id="state-law"><h2>{e(_nm)} state law questions</h2><p class="sub">Every {e(_nm)} question with its answer, explanation and source.</p>{_secs}</section>'
            _sblock += state_cards_block({'exam': {'slug': _x['slug']}, 'name': _nm, 'code': c}, subject='driving rules' if _f['slug'] == 'transportation' else 'state law',
                                         preview=not _x['live'])  # #1204
            _reg_page(_x, _f, _path, f"{_nm} {_x['name']} practice exam",
                f"Free {_x['name']} practice for {_nm}: general questions plus {plural(len(_sq), _nm + ' law question')}, each with an explanation and its source.",
                field_crumb(_f['slug']) + [(_x['page'], _x['name']), (None, _nm)], f"{_x['slug']}-{c.lower()}",
                f"q-{_x['slug']}.js,q-{_x['slug']}-{c.lower()}.js", f'General,{_nm} law', _reg_spec(_x, (c, _sq)), _sblock,
                ttl(f"Free {_nm} {_x['name']} Practice Exam"), f"Free {_nm} {_x['name']} practice exam with state law questions, explanations and official sources.",
                state=c)

# ---------------------------------------------------------------- exam family pages (CDL site section #1364)
# The hub (which tests you need, links to each test, pick your state) and one page per state with that state's
# own permit and testing rules from the family's *_exams.json. Hidden (noindex, out of the sitemap) until the
# family's `live` flag is set at launch.
_SRC_NAMES = {'mortgage.nationwidelicensingsystem.org': 'NMLS', 'csbs.org': 'CSBS'}
def _src_label(u):
    m = re.search(r'ecfr\.gov/current/title-(\d+)/.*?(section|part)-([\d.]+)$', u)
    if m: return f'{m.group(1)} CFR {"" if m.group(2) == "section" else "Part "}{m.group(3)}'
    m = re.search(r'uscode\.house\.gov/.*USC-prelim-title(\d+)-section(\w+)', u)
    if m: return f'{m.group(1)} U.S.C. {m.group(2)}'
    host = u.split('//')[1].split('/')[0].removeprefix('www.')
    return _SRC_NAMES.get(host, host)
def _src_links(urls):
    """Source links with readable labels; a label used more than once is numbered (NMLS 1, NMLS 2)."""
    labels = [_src_label(u) for u in urls]
    seen, out = {}, []
    for u, lb in zip(urls, labels):
        if labels.count(lb) > 1:
            seen[lb] = seen.get(lb, 0) + 1
            lb = f'{lb} {seen[lb]}'
        out.append(f'<a href="{e(u)}" target="_blank" rel="noopener">{e(lb)}</a>')
    return ', '.join(out)
def _fam_test_link(x, p, fam=None):
    if fam is not None and not _fam_ready(fam, x):
        return f'{e(x["name"])} <span class="rnote">(coming soon)</span>'
    return f'<a href="{p}{x["page"]}">{e(x["name"])}</a>' if x['qs'] else e(x['name'])
def _fam_chart(fam, p):
    hub, by = fam['hub'], {x['slug']: x for x in _fam_members(fam)}
    if not hub: return ''
    tl = lambda r: ', '.join(_fam_test_link(by[t], p, fam) for t in r['tests'])
    lic = ''.join(f'<tr><th scope="row">{e(r["license"])}</th><td data-label="What you drive">{e(r.get("vehicle", ""))}</td>'
                  f'<td data-label="Knowledge tests">{tl(r)}</td><td data-label="Notes">{e(r.get("note", ""))}</td></tr>' for r in hub.get('license_rows', []))
    end = ''.join(f'<tr><th scope="row">{e(r["code"])}<br><span class="rnote">{e(r["name"])}</span></th><td data-label="Knowledge tests">{tl(r)}</td>'
                  f'<td data-label="Notes">{e(r.get("note", ""))}</td></tr>' for r in hub.get('endorsement_rows', []))
    head = '<thead><tr><th scope="col">{}</th>{}<th scope="col">Knowledge tests</th><th scope="col">Notes</th></tr></thead>'
    src = _src_links(hub.get('sources', []))
    return (f'<section class="block narrow" id="which-tests"><h2>Which tests do you need?</h2><p class="sub">{e(hub.get("intro", ""))}</p>'
            f'<h3>By license class</h3><table class="rtable">{head.format("License", '<th scope="col">What you drive</th>')}<tbody>{lic}</tbody></table>'
            f'<h3>By endorsement</h3><table class="rtable">{head.format("Endorsement", '')}<tbody>{end}</tbody></table>'
            f'<p class="note">{e(hub.get("source_note", ""))}</p><p class="note">Sources: {src}</p></section>')
FAM_PAGE_DEFAULTS = {  # CDL wording (#1364); a family overrides any of these in its *_exams.json "page" block (#1480)
    'pass_note': 'Each test is scored like the real one: 80 percent to pass.',
    'states_sub': 'Learner permit age, fees, waiting period and test details for each state, from official sources.',
    'state_tests_h2': 'Practice for the {short} knowledge tests',
    'state_tests_sub': 'The knowledge tests cover the same national material in every state.',
    'state_lede': 'How to get a {short} learner permit in {state}, what the knowledge tests involve, and free practice for each one.',
    'state_meta': '{state} {short} learner permit rules, knowledge tests and fees from official sources, plus free {short} practice tests.',
    'hub_meta': '', 'federal_rows': ['clp', 'ages', 'tests', 'passing', 'eldt', 'medical'],
    'doc_link': {'url': 'manual_url', 'title': 'manual_title', 'default_title': '{state} CDL manual', 'note': '(official PDF)'},
    'missing_note': '', 'missing_key': '',  # PTCB (#1612): a note for states whose main fact is not confirmed yet
    # #1629: the tests block's H2 no longer repeats the H1; an optional intro and sourced FAQ follow the family's own page block
    'tests_h2': 'Pick a practice test', 'hub_intro': '', 'hub_faqs': []}
def _fam_copy(fam, key, **kw):
    v = (fam.get('page') or {}).get(key, FAM_PAGE_DEFAULTS[key])
    return v.format(**kw) if isinstance(v, str) else v
def _fam_federal(fam):
    fed = fam['federal']
    if not fed: return ''
    rows = ''.join(f'<li>{e(fed[k])}</li>' for k in _fam_copy(fam, 'federal_rows') if fed.get(k))
    src = _src_links(fed.get('sources', []))
    return (f'<section class="block narrow" id="federal"><h2>Federal rules in every state</h2>'
            f'<p class="sub">States can add to these, but not go below them.</p><ul>{rows}</ul><p class="note">Sources: {src}</p></section>')
FAM_STATE_ROWS = [('agency', 'Licensing agency'), ('clp_min_age', 'Minimum age for a learner permit'), ('clp_valid', 'Learner permit valid for'),
                  ('clp_renewal', 'Permit renewal'), ('clp_fee', 'Fees'), ('intrastate_min_age', 'Minimum age, in-state driving'),
                  ('interstate_min_age', 'Minimum age, interstate driving'), ('holding_period', 'Wait before the skills test'),
                  ('knowledge_tests', 'Knowledge tests'), ('passing', 'Passing score'), ('languages', 'Test languages'),
                  ('retake_rules', 'Retakes'), ('state_notes', 'Also good to know')]
def _fam_state_facts(sf, fam=None):
    """The at-a-glance rows. A family's "page" block may list its own rows as [key, label] or [key, label, format];
    the format fills {} with the value and {state} with the state name, and a row with "skip_zero" hides a 0."""
    spec = (fam or {}).get('page', {}).get('state_rows')
    if not spec:
        return ''.join(f'<div><dt>{e(lbl)}</dt><dd>{e(str(sf[k]))}</dd></div>' for k, lbl in FAM_STATE_ROWS if sf.get(k) not in (None, ''))
    out = ''
    for r in spec:
        k, lbl, fmt = r['key'], r['label'], r.get('format', '{}')
        v = sf.get(k)
        if v in (None, '') or (r.get('skip_zero') and v == 0): continue
        out += f'<div><dt>{e(lbl)}</dt><dd>{e(fmt.replace("{}", str(v)).format(state=STATE_NAMES.get(sf.get("_code", ""), "")))}</dd></div>'
    return out
for _fam in REGISTRY_FAMILIES:
    _f = next(f for f in REGISTRY_FIELDS if f['slug'] == _fam['field'])
    _xs = _fam_members(_fam)
    if not any(x['qs'] for x in _xs):
        continue  # nothing to practice yet
    _short, _hub, _hide = _fam.get('short') or _fam['name'], _fam_hub(_fam), not _fam['live']
    _codes = sorted(_fam['state_facts'], key=lambda c: STATE_NAMES[c])
    _ready = [x for x in _xs if _fam_ready(_fam, x)]
    _tests = ''.join(f'<a href="{x["page"]}">{e(x["name"])}<span>{plural(len(x["qs"]), "practice question")}</span></a>' for x in _ready)
    _grid = ''.join(f'<a href="{_fam_state_page(_fam, c)}">{e(STATE_NAMES[c])}</a>' for c in _codes)
    _surls = {c: '/' + _fam_state_page(_fam, c)[:-5] for c in _codes}
    _mine = (f'<p class="field-state" data-field-state hidden>Your state: <b data-state-show></b>. '
             f'<a href="#states" data-state-href=\'{json.dumps(_surls, separators=(",", ":"))}\'>See your state&#39;s {e(_short)} rules</a>. '
             '<button type="button" class="linklike" data-state-open>Change state</button></p>')
    _hub_faqs = [(f['q'], f['a'], f.get('source', ''), f.get('url', '')) for f in _fam_copy(_fam, 'hub_faqs')]
    _intro = _fam_copy(_fam, 'hub_intro')
    _blocks = ((f'<section class="block narrow hub-intro"><p>{e(_intro)}</p></section>' if _intro else '') +
               f'<section class="block" id="tests"><h2>{e(_fam_copy(_fam, "tests_h2", short=_short))}</h2><p class="sub">{e(_fam_copy(_fam, "pass_note"))}</p>'
               f'<div class="tlist">{_tests}</div>{_fam_soon(_fam)}</section>' + _cmp_block(_fam['slug']) + _fam_chart(_fam, '') +
               f'<section class="block" id="states"><h2>{e(_short)} rules by state</h2><p class="sub">{e(_fam_copy(_fam, "states_sub"))}</p>'
               f'{_mine}<div class="tlist">{_grid}</div></section>' + _fam_federal(_fam) +
               (f'<section class="block narrow" id="faqs"><h2>{e(_short)} FAQs</h2>{faq_html(_hub_faqs)}</section>' if _hub_faqs else ''))
    _body = (f'<div class="wrap"><div class="page-head exam-head">{crumbs("", field_crumb(_f["slug"]) + [(None, _short)])}'
             f'<div class="exam-title">{field_icon(_f["icon"])}<h1>{e(_short)} practice tests</h1></div><p class="lede">{e(_fam.get("desc", ""))}</p>{_reg_byline(_f)}</div>'
             f'{_blocks}</div>')
    FILES[_hub] = page(_hub, ttl(f'Free {_short} Practice Tests'), (_fam_copy(_fam, 'hub_meta', short=_short) or
                        f'Free {_short} practice tests for all {len(_xs)} knowledge tests, which tests you need, and {_short} rules for every state.'
                        if len(_ready) == len(_xs) else
                        f'Free {_short} practice tests for {plural(len(_ready), "knowledge test")}, which tests you need, and {_short} rules for every state.'),
                       _body, 'exams.html', [crumb_schema(field_crumb(_f['slug']) + [(_hub, _short)])] + ([faq_schema(_hub_faqs)] if _hub_faqs else []),
                       noindex=_hide)
    if _hide: HIDDEN_PAGES.add(_hub)
    for c in _codes:
        _sf, _nm, _path = _fam['state_facts'][c], STATE_NAMES[c], _fam_state_page(_fam, c)
        _p = '../'
        # Only families with a "which tests" chart (CDL) have the #which-tests anchor on the hub.
        _which = f'<a href="{_p}{_hub}#which-tests">Which tests do you need?</a> ' if _fam['hub'] else ''
        _links = ''.join(f'<a href="{_p}{x["page"]}">{e(x["name"])}<span>{plural(len(x["qs"]), "practice question")}</span></a>' for x in _ready)
        _dl = _fam_copy(_fam, 'doc_link')
        _man = (f'<p><a href="{e(_sf[_dl["url"]])}" target="_blank" rel="noopener">{e(_sf.get(_dl.get("title", "")) or _dl["default_title"].format(state=_nm))}</a> {e(_dl["note"])}</p>'
                if _sf.get(_dl['url']) else '')
        _src = _src_links(_sf['sources'])
        _left_off = ('Anything the state does not publish is left off; the federal rules below still apply. ' if _fam['federal'] else
                     'Anything we could not confirm on an official state page is left off. ')  # PTCB (#1612) has no federal block
        _missing = (f'<p class="note">{e(_fam_copy(_fam, "missing_note", state=_nm))}</p>'
                    if (_fam.get('page') or {}).get('missing_note') and not _sf.get(_fam_copy(_fam, 'missing_key')) else '')
        _sb = (f'<section class="block narrow" id="state-rules"><h2>{e(_nm)} {e(_short)} rules at a glance</h2><dl class="facts glance">{_fam_state_facts(dict(_sf, _code=c), _fam)}</dl>'
               f'<p class="note">From the <a href="{e(_sf["official_page"])}" target="_blank" rel="noopener">{e(_sf["agency"])}</a>. '
               f'{_left_off}Always confirm with the state before you test.</p>{_missing}'
               f'{_man}<p class="note">Sources: {_src}</p></section>'
               f'<section class="block" id="tests"><h2>{e(_fam_copy(_fam, "state_tests_h2", short=_short, state=_nm))}</h2>'
               f'<p class="sub">{e(_fam_copy(_fam, "state_tests_sub", short=_short, state=_nm))}</p><div class="tlist">{_links}</div>{_fam_soon(_fam)}'
               f'<p class="note">{_which}Not testing in {e(_nm)}? <a href="{_p}{_hub}#states">Change state</a></p></section>'
               + _fam_federal(_fam))
        _ci = field_crumb(_f['slug']) + [(_hub, _short), (None, _nm)]
        _body = (f'<div class="wrap"><div class="page-head exam-head">{crumbs(_p, _ci)}'
                 f'<div class="exam-title">{field_icon(_f["icon"])}<h1>{e(_nm)} {e(_short)} requirements</h1></div>'
                 f'<p class="lede">{e(_fam_copy(_fam, "state_lede", short=_short, state=_nm))}</p>'
                 f'{_reg_byline(_f)}</div>{_sb}</div>')
        FILES[_path] = page(_path, fit_title(f'{_nm} {_short} Requirements and Practice Tests', f'{_nm} {_short} Requirements'),  # DC pharmacy tech (#1612)
                            _fam_copy(_fam, 'state_meta', short=_short, state=_nm),
                            _body, 'exams.html', [crumb_schema(_ci[:-1] + [(_path, _nm)])], noindex=_hide)
        if _hide: HIDDEN_PAGES.add(_path)

# ---------------------------------------------------------------- field pages (issue #1136)
# /insurance, /securities and any registry field with a live exam. Real estate's own hub page is its field
# page (built with the real estate section), so it only gets the guides list filled in here.
def field_guides(f, p=''):
    gl = [g for g in LISTED_GUIDES if guide_format.track_for(g) == f['slug'] or
          f['slug'] in [x.strip() for x in g.get('fields', '').split(',')]] if GUIDES_LIVE else []  # fields: issue #1153
    if not gl: return ''
    return (f'<section class="block field-guides" id="guides"><h2>{e(f["name"])} guides</h2>'
            '<p class="sub">Plain-English help for this field, from picking an exam to getting licensed.</p><ul class="home-guides">' +
            ''.join(f'<li><a href="{p}{g["page"]}">{e(g.get("short") or g["h1"])}</a></li>' for g in gl[:FIELD_GUIDES_MAX]) +
            f'</ul><p class="note"><a href="{p}guides/index.html">See all licensing exam guides</a></p></section>')
FIELD_GUIDES_MAX = 8
def field_picker(f):
    """Quick-start picker (pick an exam, then a state) for a field whose exams all have state routes."""
    ents = [x for x in f['live'] if x.get('state_step')]
    routes = {x['slug']: _routes.get(x['slug']) or _reg_route(x['slug']) for x in ents}
    if not ents or not all(routes.values()): return ''
    radios = (f'<fieldset class="xpick"><legend><span class="stepn" aria-hidden="true">1</span>Which exam?</legend><div class="opts">' +
              ''.join(_pick_opt(x) for x in ents) + '</div></fieldset>') if len(ents) > 1 else f'<input type="hidden" name="exam" value="{ents[0]["slug"]}">'
    return (f'<section class="block field-pick"><form class="state-pick" id="start" data-state-pick data-ask="1" data-routes="{e(json.dumps(routes, separators=(",", ":")))}" aria-labelledby="fp-h">'
            f'<h2 id="fp-h">Go straight to your state</h2>{radios}'
            f'<label for="hs" data-state-step>{"<span class=stepn aria-hidden=true>2</span>" if len(ents) > 1 else ""}Which state are you testing in?</label>'
            f'<div class="row"><select id="hs" name="state" required data-state-step><option value="" disabled selected>Choose your state</option>{state_opts}'
            f'{"" if ALL_LISTED else "<option value=other>My state is not listed</option>"}</select>'
            '<button class="btn go" type="submit">Start practicing</button></div>'
            '<p class="pick-note" data-pick-note aria-live="polite"></p></form></section>')
def _reg_route(slug):
    """Picker route for a registry exam not in _routes (a preview field page, #1204), or None."""
    rx = next((r for r in REGISTRY_EXAMS if r['slug'] == slug and r['qs']), None)
    if not rx: return None
    return {'name': rx['name'], 'test': _clean(rx['page']), 'states': {c: _clean(_reg_state_page(rx, c)) for c in rx['states']}}
def field_states(f):
    ents = [x for x in f['live'] if x.get('state_step')]
    if not ents: return ''
    if f['legacy'] == 'insurance':
        return (f'<section class="block home-states" id="states"><h2>Insurance exams by state</h2><p class="sub">{e(INS_STATE_SUB)}</p>'
                f'{home_state_strip("")}{INS_ELSEWHERE}</section>')
    rows = ''
    for x in ents:
        urls = _entry_state_urls(f, x)
        rx = next((r for r in REGISTRY_EXAMS if r['slug'] == x['slug']), None)
        if not urls or not rx: continue
        links = ''.join(f'<a href="{urls[c].lstrip("/")}.html">{e(STATE_NAMES[c])}</a>' for c in sorted(urls, key=lambda c: STATE_NAMES[c]))
        rows += f'<div class="hstate"><b>{e(x["name"])}</b><div class="hstate-links">{links}</div></div>'
    return f'<section class="block home-states" id="states"><h2>{e(f["name"])} exams by state</h2><div class="hstates">{rows}</div></section>' if rows else ''
INS_STATE_SUB = ("General questions plus that state's insurance laws, each linked to its source." +
                 (' Securities exams are national, so they have no state version.' if _sec_names else ''))
INS_ELSEWHERE = '' if ALL_LISTED else ("<p class=\"note\">Testing somewhere else? More states are on the way. The general practice tests cover what every "
                                       "state's exam has in common.</p>")
def field_lede(f):
    names = _and([x['name'] for x in f['live']])
    noun = 'test' if 'test' in (f.get('title') or '') else 'exam'  # a permit test is not a license exam (#1204)
    out = f"Free practice for the {names} {noun + 's' if len(f['live']) > 1 else noun} with an explanation for every question."
    if any(x.get('state_step') for x in f['live']): out += ' State law is included.'
    elif f['slug'] == 'securities': out += ' These exams are national, so there is no state step.'
    return out
for _f in FIELDS + PREVIEW_FIELDS:
    if _f['slug'] == 'real-estate' and RE_HUB in FILES:
        FILES[RE_HUB] = FILES[RE_HUB].replace('@@FIELD-GUIDES@@', field_guides(_f))
        continue
    _pv = bool(_f.get('preview'))  # hidden until its first exam launches (#1204)
    if not _f['live'] or _f['slug'] not in (PREVIEW_FIELD_PAGES if _pv else FIELD_PAGES) or _f['legacy'] == 'real-estate': continue
    _pg = (PREVIEW_FIELD_PAGES if _pv else FIELD_PAGES)[_f['slug']]
    _names = _and([x['name'] for x in _f['live']])
    _h1 = _f.get('title') or f"{_f['name']} license practice exams"  # fields.json `title` (#1204): a permit is not a license exam
    _body = body_template('field.html', crumbs=crumbs('', [(None, _f['name'])]), icon=field_icon(_f['icon']),
        h1=e(_h1), lede=e(field_lede(_f)), byline=_reg_byline(_f), state_line=field_state_line(_f),
        exam_cards=exam_cards('', only=_f['slug'], heading=False, fields=[_f]), picker=field_picker(_f), states=field_states(_f), guides=field_guides(_f))
    _noun = _h1[len(_f['name']) + 1:] if _h1.startswith(_f['name'] + ' ') else 'license practice exams'
    FILES[_pg] = page(_pg, ttl(f"Free {_f['name']} {_noun.title()}"),
        (lambda d: d if len(d) <= DESC_MAX else (lambda f: f if len(f) >= 70 else f[:-1] + ", plus flashcards and cheat sheets for each exam.")(
            f"Free {_f['name']} {_noun} with explanations and sources."))(
            f"Free {_f['name']} {_noun}: {_names}, with explanations and sources."),
        _body, 'exams.html', [crumb_schema([(_pg, _f['name'])])], noindex=_pv)
    if _pv: HIDDEN_PAGES.add(_pg)
for _p in (RE_HUB,):
    if _p in FILES and '@@FIELD-GUIDES@@' in FILES[_p]: raise SystemExit('field guides token left in ' + _p)

def guide_pdf_pages(slug):
    """Page count of a built guide PDF (counts its /Type /Page objects)."""
    with open(os.path.join(GUIDE_PDF_DIR, slug + '.pdf'), 'rb') as f:
        return len(re.findall(rb'/Type\s*/Page(?![a-zA-Z])', f.read()))

def guide_pdf_ok(g):
    pdf = os.path.join(GUIDE_PDF_DIR, g['slug'] + '.pdf')
    if g['sample'] or not os.path.exists(pdf): return False
    if g.get('pdf') == 'provided':  # a finished PDF Trevor supplied (issue #1153): offered as is, never regenerated
        return True
    try: made_from = open(pdf + '.src').read().strip()
    except OSError: made_from = ''
    if made_from != guide_source_hash(g['src']):
        msg = f"Guide PDF {g['slug']}.pdf is out of date; run python3 scripts/guide_pdf.py {g['slug']}"
        if GUIDES_LIVE: raise SystemExit(msg)
        print('Warning: ' + msg + ' (Download button left off)')
        return False
    return True

# A guide can name a securities practice test before that exam is live (or after it is switched off). Those
# links show as plain text until the exam's page is published, so a guide never points at a missing page.
_UNPUBLISHED_SECURITIES = {d['page'] for d in SECURITIES} - {d['page'] for d in LIVE_SECURITIES}
def _guide_link(p):
    def link(url):
        if url.startswith('/'):
            path, frag = (url[1:].split('#', 1) + [''])[:2]
            if path.endswith('/'): path += 'index'
            if path and '.' not in path.rsplit('/', 1)[-1]: path += '.html'
            if path in _UNPUBLISHED_SECURITIES: return None, False
            return p + (path or 'index.html') + ('#' + frag if frag else ''), False
        if url.startswith(SITE + '/'):
            return link(url[len(SITE):])[0], False
        return url, True
    return link

def _guide_card(p, g):
    """Small row card (next and related guides) with the guide's thumbnail."""
    return (f'<a class="guide-card" href="{p}{g["page"]}"><span class="gc-art">{guide_thumbs.thumb(guide_thumbs.kind_for(g), 'meet')}</span>'
            f'<span class="gc-txt"><strong>{e(g["h1"])}</strong><span class="gc-sum">{e(g["summary"])}</span></span></a>')

for g in GUIDES:
    p = '../'
    link = _guide_link(p)
    toc, n_h2 = [], [0]
    def _slot():  # #1437: under the intro (before the first section), then before every third section
        n_h2[0] += 1
        n = n_h2[0]
        if n == 1: return '<div class="ad-slot" data-ad="guide-top"></div>'
        if n % 3 == 0: return '<div class="ad-slot" data-ad="guide-mid' + ('' if n == 3 else f'-{n // 3}') + '"></div>'
        return ''
    article = guide_format.article(g, link, toc=toc, show_placeholders=True, h2_hook=_slot)
    if n_h2[0] < 3: article += '\n<div class="ad-slot" data-ad="guide-mid"></div>'
    toc_html = ('<aside class="rail plain toc" aria-label="On this page"><p class="rh">On this page</p><ol>' +
                ''.join(f'<li><a href="#{i}">{e(re.sub(r"^\d+[.)]\s+", "", t))}</a></li>' for i, t in toc) + '</ol></aside>') if len(toc) >= 4 else ''
    nxt = _gby.get(g.get('next', ''))
    next_box = (f'<div class="next-guide"><span class="muted">Next in this series</span>{_guide_card(p, nxt)}</div>' if nxt else '')
    rel = [_gby[r] for r in g['related']]
    related = ('<div class="related"><h2>Related guides</h2>' + ''.join(_guide_card(p, r) for r in rel) + '</div>') if rel else ''
    g['pdf_ok'] = guide_pdf_ok(g)
    pdf_btn = (f'<p class="pdf-dl"><a class="btn ghost" href="{p}assets/guides/{g["slug"]}.pdf" download>Download the PDF</a>'
               f'<span class="muted">Printable, {plural(guide_pdf_pages(g["slug"]), "page")}</span></p>' if g['pdf_ok'] else '')
    date_txt = f"{g['date'].strftime('%B')} {g['date'].day}, {g['date'].year}"
    items = [('guides/index.html', 'Guides'), (g['page'], g['h1'])]
    # Every guide, state guides included, carries Trevor's byline and author box (Trevor, issue #884), with only the
    # credential line for the guide's own field (issue #1130).
    _a = guide_format.author_for(GUIDE_AUTHOR, guide_format.credential_key(g))
    by = dict(name=_a['name'], cred=_a['html'], line=_a['line'], bio=_a['bio'],
              lbl='About the author', av_sm=_avatar(p, 44), av_lg=_avatar(p, 52))
    body = body_template('guide.html', crumbs=crumbs(p, items[:1] + [(None, g['h1'])]), stage=e(g['stage']),
        h1=guide_format.h1_html(g), timeline=guide_format.timeline_html(g),
        author=e(by['name']), credential=(f'<br><span class="muted">{by["cred"]}</span>' if by['cred'] else ''), bio=e(by['bio']), author_lbl=by['lbl'],
        updated=date_txt, updated_iso=g['date'].isoformat(), mins=max(1, round(guide_format.word_count(g) / 220)),
        quick=guide_format.inline(g['quick'], link), toc=toc_html, article=article,
        pdf_btn=pdf_btn, next_box=next_box, related=related, avatar_sm=by['av_sm'], avatar_lg=by['av_lg'],
        # Issue #1117: a second unit after the article on longer guides; short ones keep just guide-mid.
        ad_end=('<div class="ad-slot" data-ad="guide-end"></div>' if guide_format.word_count(g) >= 900 else ''))
    art = {'@context': 'https://schema.org', '@type': 'Article', 'headline': g['h1'], 'description': g['description'],
           'datePublished': g['date'].isoformat(), 'dateModified': g['date'].isoformat(),
           'author': dict({'@type': 'Person', 'name': by['name']}, **({'jobTitle': by['line']} if by['line'] else {})),
           'publisher': {'@type': 'Organization', 'name': 'Pass the License', 'url': SITE + '/'},
           'mainEntityOfPage': SITE + '/' + g['page'][:-5]}
    hide = g['sample'] or not GUIDES_LIVE
    FILES[g['page']] = page(g['page'], g['title'], g['description'], body, '', [art, crumb_schema(items)], noindex=hide)
    if hide: HIDDEN_PAGES.add(g['page'])

def _guide_row(g, track=None):
    step = int(g['step']) if g.get('step') else 0
    kick = f"Step {step} &middot; {e(guide_format.TIMELINE[step - 1])}" if 1 <= step <= len(guide_format.TIMELINE) else e(g['stage'])
    mins = max(1, round(guide_format.word_count(g) / 220))
    meta = f'{mins} min read' + (' &middot; Printable PDF' if g.get('pdf_ok') else '')
    return (f'<li data-track="{track or guide_format.track_for(g)}"><a class="gf-row" href="../{g["page"]}"><span class="gf-thumb">{guide_thumbs.thumb(guide_thumbs.kind_for(g), "meet")}</span>'
            f'<span class="gf-text"><span class="gf-kick">{kick}</span><h3>{e(g["h1"])}</h3><span class="gf-sum">{e(g["summary"])}</span>'
            f'<span class="gf-meta">{meta}</span></span></a></li>')

# Issue #1158: one section per field (registry order, content/fields.json), each with the field's icon heading like
# the grouped hubs (#1137), and the exam timeline (Getting started, Studying, Exam week, After the exam) kept inside
# it. A field shows once it has guides of its own; general guides, and guides that name the field on a "fields:"
# line, are listed under every field shown, so each field's timeline is complete. Insurance also gets the compact
# by-state list (#844). A field with no guides of its own is left out.
def _in_field(g, f):
    t = guide_format.track_for(g)
    return t == f or (t == 'general' and f in GUIDE_FIELD_SLUGS) or f in _guide_fields(g)
def _guide_fields(g): return [x.strip() for x in (g.get('fields') or '').split(',') if x.strip()]
GUIDE_FIELD_SLUGS = [f['slug'] for f in REGISTRY_FIELDS if f['slug'] in guide_format.TRACKS and
                     (any(guide_format.track_for(g) == f['slug'] for g in LISTED_GUIDES) or f['slug'] == 'insurance')]
_stages = ''
for f in REGISTRY_FIELDS:
    if f['slug'] not in GUIDE_FIELD_SLUGS: continue
    _fs = f['slug']
    _inner = ''
    for _si, st in enumerate(GUIDE_STAGES):
        gs = sorted((g for g in LISTED_GUIDES if g['stage'] == st and _in_field(g, _fs)), key=lambda g: (g['order'], g['h1']))
        if gs:  # stages with no guides stay hidden
            _inner += (f'<div class="gf-step" aria-labelledby="stage-{_fs}-{_si}"><h3 class="gf-stage" id="stage-{_fs}-{_si}">{e(st)}</h3>'
                       '<ul class="gf-list">' + ''.join(_guide_row(g, _fs) for g in gs) + '</ul></div>')
    if _fs == 'insurance' and LIC_STATES:
        _inner += ('<div class="gf-step" aria-labelledby="stage-states"><h3 class="gf-stage" id="stage-states">How to get licensed, by state</h3>'
                   '<ul class="gf-states">' + ''.join(f'<li><a href="../{g["page"]}#licensing">{e(g["name"])}</a></li>' for g in LIC_STATES) + '</ul></div>')
    if _inner:
        _stages += (f'<section class="gf-sec hub-field" id="field-{_fs}" data-track="{_fs}" aria-labelledby="hub-{_fs}">'
                    f'<h2 class="hub-field-h" id="hub-{_fs}">{field_icon(f["icon"], 22)}{e(f["name"])}</h2>{_inner}</section>')
        if _stages.count('class="gf-sec') == 1: _stages += '<div class="ad-slot" data-ad="guides-hub-mid"></div>'  # issue #1117

# Issue #1064: guides belong to an exam family (guide_format.track_for). A toggle above the list (All, Insurance,
# Securities, and Real estate once it has guides) filters the list, and the exam path in the rail follows it: one
# path per family, the first family's shown by default and the others hidden until picked (guides-hub.js). With no
# script every guide still shows and the first family's path is the one in the rail.
_tracks = GUIDE_FIELD_SLUGS  # issue #1158: one button per field section shown
_toggle = ''
if len(_tracks) > 1:
    _toggle = ('<div class="gf-tracks" role="group" aria-label="Show guides for" data-guides-hub>'
               '<button type="button" data-track="all" aria-pressed="true">All</button>' +
               ''.join(f'<button type="button" data-track="{t}" aria-pressed="false">{e(guide_format.TRACKS[t])}</button>' for t in _tracks) +
               '</div>')
# Side rail: the exam path (one stop per timeline step, linked to that step's guide), the author, and the tools.
_paths = ''
for _ti, _t in enumerate(_tracks or ['general']):
    _by_step = {}
    for g in LISTED_GUIDES:
        if g.get('step') and guide_format.track_for(g) in (_t, 'general'): _by_step.setdefault(int(g['step']), g)
    _stops = ''
    for i, name in enumerate(guide_format.TIMELINE, 1):
        g = _by_step.get(i)
        if g:
            _mins = max(1, round(guide_format.word_count(g) / 220))
            _stops += (f'<li><span class="n" aria-hidden="true">{i}</span><a href="../{g["page"]}"><b>{e(name)}</b>'
                       f'<em>{_mins} min read</em></a></li>')
    if _stops:
        _paths += (f'<ol class="gf-path" data-track="{_t}"' + (' hidden' if _paths else '') + '>' + _stops + '</ol>')
_path = ''
if _paths:
    _label = ''.join(f'<span class="gf-path-for" data-track="{t}"' + ('' if i == 0 else ' hidden') + f'>{e(guide_format.TRACKS[t])}</span>'
                     for i, t in enumerate(_tracks)) if len(_tracks) > 1 else ''
    _path = (f'<nav class="gf-block" aria-labelledby="path-h"><h2 class="gf-rh" id="path-h">Your exam path {_label}</h2>{_paths}</nav>')
# The guides index covers every field, so it shows the name only (issue #1130).
_byline = (f'<p class="gf-by">{_avatar("../", 44)}<span>Written by <strong>{e(GUIDE_AUTHOR["name"])}</strong></span></p>') if AUTHOR_LIVE else ''
_author = (f'<section class="gf-block gf-author" aria-labelledby="author-h"><div><h2 class="gf-rh" id="author-h">About the author</h2>'
           f'<div class="who">{_avatar("../", 48)}<div><p class="nm">{e(GUIDE_AUTHOR["name"])}</p></div></div>'
           f'<p>{e(guide_format.author_for(GUIDE_AUTHOR, None)["bio"])}</p>'
           f'<p><a href="../about.html#author">More about {e(GUIDE_AUTHOR["name"].split()[0])}</a></p></div></section>') if AUTHOR_LIVE else ''
_tools = ''
if GUIDES_LIVE:
    _tools = ('<section class="gf-block" aria-labelledby="tools-h"><h2 class="gf-rh" id="tools-h">Tools</h2><ul class="gf-tools">'
        f'<li><a href="../{LICENSED_PAGE}">Get licensed</a><span>Insurance by state, and how securities registration works.</span></li>'
        f'<li><a href="../{RETAKE_PAGE}">Retake rules</a><span>How long you wait to retest, for insurance by state and for securities exams, with sources.</span></li>'
        f'<li><a href="../{PASS_RATES_PAGE}">Pass rates</a><span>Official pass rates, including the NCLEX for every state, with sources.</span></li>'
        '<li><a href="../exams.html">Take a practice test</a><span>Free questions with an explanation for every answer.</span></li>'
        '</ul></section>')
body = body_template('guides_index.html', crumbs=crumbs('../', [(None, 'Guides')]), stages=_toggle + _stages, fields_text=FIELDS_TEXT,
                     path=_path, byline=_byline, author=_author, tools=_tools)
_ld = [crumb_schema([('guides/index.html', 'Guides')]), {'@context': 'https://schema.org', '@type': 'CollectionPage',
       'name': 'Licensing Exam Guides', 'url': SITE + '/guides/', 'mainEntity': {'@type': 'ItemList', 'itemListElement': [
           {'@type': 'ListItem', 'position': i, 'url': SITE + '/' + g['page'][:-5], 'name': g['h1']}
           for i, g in enumerate(sorted(LISTED_GUIDES, key=lambda g: (int(g['step']) if g.get('step') else 99, g['order'])), 1)]}}]
FILES['guides/index.html'] = page('guides/index.html', ('Insurance, Securities and Real Estate Exam Guides' if RE_NAT else 'Insurance and Securities Exam Guides') + ' | Pass the License',
    fields_desc('Plain-English guides for {fields} licensing exams: which exam to take, how to study, and what to do if you fail.'),
    body, '', _ld, noindex=not GUIDES_LIVE)
if not GUIDES_LIVE: HIDDEN_PAGES.add('guides/index.html')

# ---------------------------------------------------------------- flashcards (issues #218, #466)
def _fc_practice(fd):
    """Page of the matching practice test, or '' when it is not live."""
    for x in EXAMS:
        if x['slug'] == fd['practice']: return x['page']
    for d in LIVE_SECURITIES:
        if d['slug'] == fd['practice']: return d['page']
    if fd.get('re') and RE_NAT: return RE_TEST
    rx = next((x for x in REGISTRY_EXAMS if fd.get('registry') and x['slug'] == fd['practice'] and (x['qs'] or x.get('engine') == 'ngn')), None)
    if rx and (rx['live'] or not fd['live']): return rx['page']  # a preview deck links its preview test (#1204)
    return ''

def _fc_deck_list(fd):
    out, line = '', None
    for t in fd['topics']:
        if t['line'] != line:
            if line is not None: out += '</ul>'
            line = t['line']
            if line: out += f'<h3>{e(line)}</h3>'
            out += '<ul class="fc-topics">'
        out += f'<li>{e(t["name"])} <span class="muted">{plural(t["count"], "card")}</span></li>'
    return out + '</ul>'

FC_BUILT = [fd for fd in FC_DECKS if fd['cards']]
for fd in FC_BUILT:
    fd['page'] = f"flashcards/{fd['slug']}.html"
    prac = _fc_practice(fd)
    meta = [{'k': t['key'], 'n': t['name'], 'g': t['line'], 'c': t['count']} for t in fd['topics']]
    body = body_template('flashcards_deck.html', name=e(fd['name']), slug=fd['slug'], count=len(fd['cards']),
        crumbs=crumbs('../', [('flashcards/index.html', 'Flashcards'), (None, fd['name'])]),
        src=f"../assets/q-fc-{fd['slug']}.js", topic_n=len(meta), topics_json=e(json.dumps(meta, separators=(',', ':'))),
        practice=e('../' + prac if prac else ''), deck_list=_fc_deck_list(fd),
        states_json=e(json.dumps([{'c': c, 'n': STATE_NAMES.get(c, c), 'c_n': len(v['cards'])} for c, v in sorted(fd['states'].items(), key=lambda kv: STATE_NAMES.get(kv[0], kv[0]))],
                                 separators=(',', ':'))),
        practice_line=(f'Ready to test yourself? <a href="../{prac}">Take the {e(fd["name"])} practice test</a>.' if prac else ''),
        disclaimer='<p>Independent study material. Pass the License is not affiliated with FINRA.</p>' if fd['securities'] else '')
    FILES[fd['page']] = page(fd['page'], ttl(f"{fd['name']} Flashcards"),
        f"Free {fd['name']} flashcards: {plural(len(fd['cards']), 'plain-English term-and-definition card')}. Flip, mark what you know, "
        f"and drill the ones you missed. Progress saves on your device.",
        body, 'flashcards/index.html', [crumb_schema([('flashcards/index.html', 'Flashcards'), (fd['page'], fd['name'])])], noindex=not fd['live'] or re_hidden(fd))
    if not fd['live'] or re_hidden(fd): HIDDEN_PAGES.add(fd['page'])
if FC_BUILT:
    _live = [fd for fd in FC_BUILT if fd['live']]
    _cards = ''.join(
        f'<a class="exam" href="{fd["slug"]}.html">{"" if fd["live"] else '<span class="pill">Preview</span>'}<h2>{e(fd["name"])}</h2>'
        f'<p>{e(_short_desc(fd["desc"]))} {plural(len(fd["cards"]), "card")}.</p><span class="go">Start studying</span></a>' for fd in (_live or FC_BUILT))
    _cards = hub_by_field(_live or FC_BUILT, deck_field, lambda fd:
        f'<a class="exam" href="{fd["slug"]}.html">{"" if fd["live"] else '<span class="pill">Preview</span>'}<h3>{e(fd["name"])}</h3>'
        f'<p>{e(_short_desc(fd["desc"]))} {plural(len(fd["cards"]), "card")}.</p><span class="go">Start studying</span></a>')
    body = body_template('flashcards_hub.html', crumbs=crumbs('../', [(None, 'Flashcards')]), decks=_cards)
    FILES['flashcards/index.html'] = page('flashcards/index.html', ttl('Flashcards for Your Licensing Exam'),
        fields_desc('Free plain-English flashcards for {fields} licensing exams. Flip, mark what you know and drill what you do not.'),
        body, 'flashcards/index.html', [crumb_schema([('flashcards/index.html', 'Flashcards')])], noindex=not _live)
    if not _live: HIDDEN_PAGES.add('flashcards/index.html')

# ---------------------------------------------------------------- cheat sheet pages (issue #850)
# No ad slots on these pages. The print stylesheet fits each one on a single Letter page; on screen it reads as
# one column on a phone. Source links show on screen only, the printed footer points back to this page.
def _cs_regulator(fd):
    """The printed sheet's 'not affiliated with' tail for a deck's field."""
    if fd['securities']: return ' or regulator such as FINRA, the SEC or NASAA'
    if fd.get('re'): return ', any state real estate commission'
    if fd.get('field') == 'transportation': return ' or any state driver licensing agency'  # driver permit (#1204)
    if fd.get('registry'): return ' or any licensing agency'
    return ', any state insurance department or any insurer'
import sheet_pdf  # noqa: E402
def _cs_pdf(slug, body, hidden):
    """#1750 (runs on the finished page, so the hash sees exactly what is served): add the Download PDF button when a current PDF of this exact sheet is committed. A hidden sheet's
    PDF is never offered; a PDF made from an older version of the sheet is left off with a warning."""
    if hidden: return body
    pdf = os.path.join(SHEET_PDF_DIR, slug + '.pdf')
    if not os.path.exists(pdf): return body
    try: made_from = open(pdf + '.src').read().strip()
    except OSError: made_from = ''
    if made_from != sheet_pdf.source_hash(body):
        print(f'Warning: cheat sheet PDF {slug}.pdf is out of date; run python3 scripts/sheet_pdf.py {slug} (Download button left off)')
        return body
    SHEET_PDF_FILES.append((slug, os.path.exists(os.path.join(SHEET_PDF_DIR, slug + '-pin.jpg'))))
    btn = f' <a class="btn ghost" href="/assets/sheets/{slug}.pdf" download>Download PDF</a>'
    _b = '<button type="button" class="btn" data-print-sheet>Print cheat sheet</button>'
    assert body.count(_b) == 1, 'cheat sheet print button changed: update _cs_pdf'
    return body.replace(_b, _b + btn, 1)
def _cs_secs_html(sections):
    return ''.join(
        f'<section class="cs-sec"><h2>{e(h)}</h2><dl>' + ''.join(
            f'<div class="cs-item"><dt>{e(c["term"])}</dt><dd>{e(c["definition"])}' +
            (f' <a class="cs-src" href="{e(c["url"])}" rel="nofollow">Source</a>' if c['url'] else '') + '</dd></div>'
            for c in cards) + '</dl></section>'
        for h, cards in sections)
def _cs_more(exam, skip):
    """Screen-only links to an exam's other cheat sheets (topic sheets, #1014)."""
    rows = [(CHEAT_SHEETS[exam]['page'], f"Full {CHEAT_SHEETS[exam]['deck']['name']} cheat sheet")] + [(t['page'], f"{t['title']}") for t in cheat_topics(exam)]
    rows = [r for r in rows if r[0] != skip]
    if len(rows) < 1 or not cheat_topics(exam): return ''
    return ('<nav class="cs-more" aria-label="More cheat sheets"><h2>More ' + e(CHEAT_SHEETS[exam]['deck']['name']) + ' cheat sheets</h2><ul class="fc-links">' +
            ''.join(f'<li><a href="../{pg}">{e(lb)}</a></li>' for pg, lb in rows) + '</ul></nav>')
def _cs_topics(exam, fd):
    """#1643: screen-only links from an exam's main cheat sheet to its topic practice pages and its glossary."""
    x = next((x for x in EXAMS if x['slug'] == exam), None)
    d = next((d for d in LIVE_SECURITIES if d['slug'] == exam), None)
    rows = ([(f"topics/{t['slug']}.html", t['sec']) for t in TOPICS if t['line'] in x['lines']] if x else
            [(pg, d['functions'][k]['name']) for k, pg in d['function_pages'].items()] if d else [])
    gl = 'glossary/securities.html' if fd['securities'] else f"glossary/{fd['slug']}.html" if fd.get('live') and fd['cards'] else ''
    if not rows and not gl: return ''
    out = '<nav class="cs-more" aria-label="Topics and glossary">'
    if rows:
        out += (f"<h2>Practice {e(fd['name'])} by topic</h2><ul class=\"fc-links\">" +
                ''.join(f'<li><a href="../{pg}">{e(lb)}</a></li>' for pg, lb in rows) + '</ul>')
    if gl:
        out += f'<p class="note">Need a definition? Look it up in the <a href="../{gl}">{"securities" if fd["securities"] else e(fd["name"])} glossary</a>.</p>'
    return out + '</nav>'
_NGN_SLUGS = {x['slug'] for x in REGISTRY_EXAMS if x.get('engine') == 'ngn'}
def _cs_nclex(fd, body):
    """NCLEX sheets (#1603) carry the #1571 notices: the disclaimer banner above the sheet on the web page, and the
    trademark attribution plus 'not clinical advice' in the sheet's footer, so it prints too."""
    if fd['slug'] not in _NGN_SLUGS: return body
    body = body.replace('\n  <article class="cs"', '\n  ' + nclex_banner() + '\n  <article class="cs"', 1)
    _end = 'on the web version of this page.</p>'
    assert body.count(_end) == 1, 'cheat sheet footer text changed: update _cs_nclex'
    return body.replace(_end, _end[:-4] + ' Practice content, not clinical advice. ' + NCLEX_TM_MARK + '</p>', 1)
for _slug, cs in CHEAT_SHEETS.items():
    fd, pth = cs['deck'], cs['page']
    _secs = _cs_secs_html(cs['sections'])
    n = sum(len(cards) for _, cards in cs['sections'])
    _pc = cheat_print_cols(cs['sections']); CHEAT_PRED[_slug] = cheat_print_cols.last
    body = body_template('cheat_sheet.html', name=e(fd['name']), count=n, sections=_secs, print_cols=_pc, path=pth[:-5],
        crumbs=crumbs('../', [(cs['exam_page'], fd['name']), (None, 'Cheat sheet')]),
        deck=f"../{fd['page']}", practice_link=f' <a href="../{cs["exam_page"]}">Take the practice test</a>',
        regulator=_cs_regulator(fd))
    body = _cs_nclex(fd, body)
    _more = _cs_more(_slug, pth)
    # #1643: the topic/glossary links go above the sheet's own ad slot, so the text after the last slot (which
    # decides whether a page-end slot is added) does not change and ad placement stays as it was
    _tl = '' if _cs_hidden(fd) else _cs_topics(_slug, fd)
    if _tl: body = body.replace('<div class="ad-slot" data-ad="sheet-below">', _tl + '\n  <div class="ad-slot" data-ad="sheet-below">', 1)
    if _more: body = body.replace('\n</div>\n<script>', '\n  ' + _more + '\n</div>\n<script>', 1)
    _hide = _cs_hidden(fd)  # real estate preview (#1019), registry exam preview (#1204)
    FILES[pth] = page(pth, ttl(f"{fd['name']} Cheat Sheet (Printable)"),
        (f"Free printable {fd['name']} cheat sheet: {n} must-know terms, numbers and rules on one page, taken from our {fd['name']} flashcards."
         if len(fd['name']) <= 30 else  # a long exam name (PTCB, #1535) would push the description past 160 characters
         f"Free printable {fd['name']} cheat sheet: {n} must-know terms, numbers and rules on one page, from our flashcards."),
        body, '', [crumb_schema([(cs['exam_page'], fd['name']), (pth, 'Cheat sheet')])], noindex=_hide)
    FILES[pth] = _cs_pdf(_slug, FILES[pth], _hide)
    if _hide: HIDDEN_PAGES.add(pth)

# Topic cheat sheet pages (#1014): the main sheet's design with a band of charts above the entries.
for _slug, t in CHEAT_TOPICS.items():
    fd, pth, main = t['deck'], t['page'], CHEAT_SHEETS[t['exam']]
    n = sum(len(cards) for _, cards in t['sections'])
    _pc = cheat_print_cols(t['sections']); CHEAT_PRED[_slug] = cheat_print_cols.last
    body = body_template('cheat_topic.html', name=e(fd['name']), title=e(t['title']), blurb=e(t['blurb']), count=n, nfig=len(t['figs']),
        figures=''.join(t['figs']), sections=_cs_secs_html(t['sections']), print_cols=_pc, path=pth[:-5],
        crumbs=crumbs('../', [(t['exam_page'], fd['name']), (main['page'], 'Cheat sheet'), (None, t['title'])]),
        main=f"../{main['page']}", deck=f"../{fd['page']}", practice_link=f' <a href="../{t["exam_page"]}">Take the practice test</a>',
        regulator=_cs_regulator(fd),
        more=_cs_more(t['exam'], pth))
    body = _cs_nclex(fd, body)
    _hide = _cs_hidden(fd)
    _tl = '' if _hide else _cs_topics(t['exam'], fd)  # #1643: above the sheet's ad slot, as on the main sheet
    if _tl: body = body.replace('<div class="ad-slot" data-ad="sheet-below">', _tl + '\n  <div class="ad-slot" data-ad="sheet-below">', 1)
    FILES[pth] = page(pth, fit_title(f"{fd['name']} {t['title']} Cheat Sheet (Printable)",
                                     f"{fd['name']} {t['title']} Cheat Sheet", f"{fd['name']} {t['title']}"),
        f"Free printable {fd['name']} {t['title'].lower()} cheat sheet: {n} must-know terms plus {len(t['figs'])} charts and worked examples on one page.",
        body, '', [crumb_schema([(t['exam_page'], fd['name']), (main['page'], 'Cheat sheet'), (pth, t['title'])])], noindex=_hide)
    FILES[pth] = _cs_pdf(_slug, FILES[pth], _hide)
    if _hide: HIDDEN_PAGES.add(pth)

# Cheat sheet hub: one page listing every printable sheet. Before this, each sheet was only linked from
# its own exam page, so a visitor had to know it existed to find it.
if CHEAT_SHEETS:
    _cs_listed = [xc for xc in CHEAT_SHEETS.items() if not _cs_hidden(xc[1]['deck']) or re_hidden(xc[1]['deck'])]  # registry previews stay unlinked (#1204)
    _rows = hub_by_field(_cs_listed, lambda xc: deck_field(xc[1]['deck']), lambda xc:
        f'<li><a href="../{xc[1]["page"]}">{e(xc[1]["deck"]["name"])} cheat sheet</a> '
        f'<span class="muted">{plural(sum(len(c) for _, c in xc[1]["sections"]), "entry", "entries")}</span>' +
        (''.join(f'<br><a class="cs-topic-link" href="../{t["page"]}">{e(t["title"])}</a> <span class="muted">with charts</span>' for t in cheat_topics(xc[0]))) + '</li>',
        grid='fc-links', tag='ul')
    body = ('<div class="wrap"><div class="page-head">' + crumbs('../', [(None, 'Cheat sheets')]) +
            '<h1>Printable cheat sheets</h1><p class="lede">The must-know terms, numbers and rules for each exam on one '
            'printable page. Each entry comes from that exam\'s flashcards.</p></div>'
            f'{_rows}'
            '<section class="block"><p class="note">Want more than one page? <a href="../flashcards/index.html">Study the full flashcard decks</a> '
            'or <a href="../exams.html">take a practice test</a>.</p></section>'
            '<div class="ad-slot" data-ad="cheats-hub-below"></div></div>')  # issue #1117
    FILES['cheat-sheets/index.html'] = page('cheat-sheets/index.html', ttl('Printable Licensing Exam Cheat Sheets'),
        fields_desc('Free one-page printable cheat sheets for {fields} licensing exams: the key terms, numbers and rules.'),
        body, 'cheat-sheets/index.html', [crumb_schema([('cheat-sheets/index.html', 'Cheat sheets')])])

# ---------------------------------------------------------------- glossary pages (issues #218, #467)
# One page per exam family from the same card banks as the flashcards: Life and Health, Property and Casualty, and
# a single securities glossary for every securities exam. Built once a bank has cards; noindex, out of the sitemap
# and unlinked until the exam's `flashcards_live` flag is on (the launch switch, issue #473). The securities page
# shows only live exams' cards once any securities exam is live.
OUTLINES = _exams_json.get('securities_outlines', {})
SEC_ORDER = list(OUTLINES) or ['SIE', 'S6', 'S7', 'S63', 'S65', 'S66', 'S24', 'S57', 'S9', 'S10']
def _sec_name(tag): return (OUTLINES.get(tag) or {}).get('name') or tag
def _sec_label(tag, sec):
    nm = ((OUTLINES.get(tag) or {}).get('sections') or {}).get(sec)
    nm = nm or next((d['functions'][sec]['name'] for d in SECURITIES if d['prefix'] == tag and sec in d['functions']), '')
    return (f'Section {sec}' if sec.isdigit() else sec) + (f': {nm}' if nm else '')
def _sec_key(sec): return (0, int(sec), sec) if sec.isdigit() else (1, 0, sec)

GLOSSARIES = []
for _fd in FC_DECKS:
    if _fd['cards'] and not _fd['securities']:
        _items = glossary.entries(_fd['cards'])
        _lines = []
        for _t in _fd['topics']:
            if _t['line'] not in [g['label'] for g in _lines]:
                _lines.append({'label': _t['line'], 'exam': '', 'topics': []})
            next(g for g in _lines if g['label'] == _t['line'])['topics'].append(
                {'name': _t['name'], 'ids': [c['id'] for c in _fd['cards'] if c['tkey'] == _t['key']]})
        _re = bool(_fd.get('re'))  # real estate (#918): its own title and scope, noindex in a preview
        _reg = bool(_fd.get('registry'))  # shared-engine exams (#1204): named for the exam, live with it
        GLOSSARIES.append({'slug': _fd['slug'], 'name': _fd['name'],
                           'title': 'Real Estate Exam Glossary' if _re else f"{_fd['name']} Test Glossary" if _reg else f"{_fd['name']} Insurance Glossary",
                           'live': _fd['live'], 'hidden': re_hidden(_fd),
                           'items': _items, 'groups': _lines, 'exams': [], 'securities': False, 'deck': _fd,
                           'scope': 'real estate license exam' if _re else f"{_fd['name']} test" if _reg else f"{_fd['name']} insurance exam"})
_sec_all = flashcards.load_securities_all(DATA, 'SEC_Cards.csv')
if _sec_all:
    _live_tags = {d['prefix'] for d in SECURITIES if any(fd['slug'] == d['slug'] for fd in FC_LIVE)}
    _cards = []
    for c in _sec_all:
        ex = {t: s for t, s in c['exams'].items() if (not _live_tags or t in _live_tags) and (t not in COUPLED_LAUNCH | {'S63', 'S65', 'S66'} or t in _live_tags)}
        if ex: _cards.append(dict(c, exams=ex))
    if _cards:
        _tags = [t for t in SEC_ORDER if any(t in c['exams'] for c in _cards)]
        _groups = []
        for t in _tags:
            secs = sorted({c['exams'][t] for c in _cards if t in c['exams']}, key=_sec_key)
            _groups.append({'label': _sec_name(t), 'exam': t, 'topics': [
                {'name': _sec_label(t, sec), 'ids': [c['id'] for c in _cards if c['exams'].get(t) == sec]} for sec in secs]})
        GLOSSARIES.append({'slug': 'securities', 'name': 'Securities', 'title': 'Securities Exams Glossary', 'live': bool(_live_tags),
                           'items': glossary.entries(_cards), 'groups': _groups, 'securities': True, 'deck': None,
                           'exams': [{'t': t, 'n': _sec_name(t)} for t in _tags],
                           'scope': 'securities exams (' + ', '.join(_sec_name(t) for t in _tags) + ')'})

_deck_pages = {fd['slug']: fd for fd in FC_BUILT}
for gl in GLOSSARIES:
    gl['page'] = f"glossary/{gl['slug']}.html"
    def _study(t, gl=gl):
        if not gl['securities']:
            return f"../flashcards/{gl['slug']}.html#card={t['id']}"
        return {tag: f"/flashcards/{d['slug']}#card={t['id']}"
                for tag in SEC_ORDER for d in SECURITIES
                if d['prefix'] == tag and tag in t['exams'] and d['slug'] in _deck_pages}
    names = {x['t']: x['n'] for x in gl['exams']}
    anchors = {t['id']: t for t in gl['items']}
    ad = '<div class="ad-slot" data-ad="glossary-mid"></div>'
    nxt = []
    if gl['deck']: nxt.append(f'<li><a href="../flashcards/{gl["slug"]}.html">Study the {e(gl["name"])} flashcards</a></li>')
    elif any(d['slug'] in _deck_pages for d in SECURITIES): nxt.append('<li><a href="../flashcards/index.html">Study with flashcards</a></li>')
    prac = _fc_practice(gl['deck']) if gl['deck'] else ''
    if prac: nxt.append(f'<li><a href="../{prac}">Take the {e(gl["name"])} practice test</a></li>')
    elif gl['securities'] and LIVE_SECURITIES:
        nxt += [f'<li><a href="../{d["page"]}">Take the {e(d["name"])} practice test</a></li>' for d in LIVE_SECURITIES]
    body = body_template('glossary.html', name=e(gl['name']), count=len(gl['items']), scope=e(gl['scope']),
        crumbs=crumbs('../', [('glossary/index.html', 'Glossary'), (None, gl['name'])]),
        study_line='Use "Study this card" under any term to practice it as a flashcard.' if any(_study(t) for t in gl['items'][:1]) else '',
        exams_json=e(json.dumps(gl['exams'], separators=(',', ':'))),
        jump=glossary.jump_html(gl['items']), letters=glossary.letters_html(gl['items'], _study, names, ad), tools=glossary.tools_html(gl['exams'], gl['items']),
        topics=glossary.topics_html(gl['groups'], anchors),
        topics_intro=('Grouped by each exam\'s content outline. Pick a term to jump to its definition.' if gl['securities']
                      else 'Grouped the way the exam content is organized. Pick a term to jump to its definition.'),
        next_links=''.join(nxt),
        disclaimer='<p>Independent study material. Pass the License is not affiliated with FINRA or NASAA.</p>' if gl['securities'] else '')
    FILES[gl['page']] = page(gl['page'], ttl(gl['title']),
        f"Plain-English {gl['name'].lower()} glossary: {plural(len(gl['items']), 'term')} defined, A to Z, each with a flashcard. Search by word or browse by topic.",
        body, 'glossary/index.html', [crumb_schema([('glossary/index.html', 'Glossary'), (gl['page'], gl['name'])]),
                   glossary.structured_data(gl['title'], f"{SITE}/glossary/{gl['slug']}", gl['items'], f"{SITE}/glossary/{gl['slug']}")],
        noindex=not gl['live'] or gl.get('hidden', False))
    if not gl['live'] or gl.get('hidden'): HIDDEN_PAGES.add(gl['page'])
if GLOSSARIES:
    _glive = [g for g in GLOSSARIES if g['live']]
    _gcards = hub_by_field(_glive or GLOSSARIES, lambda g: 'securities' if g['securities'] else deck_field(g['deck'] or {}), lambda g:
        f'<a class="exam" href="{g["slug"]}.html">{"" if g["live"] else '<span class="pill">Preview</span>'}<h3>{e(g["name"])}</h3>'
        f'<p>{plural(len(g["items"]), "term")}, defined in plain English.</p><span class="go">Open the glossary</span></a>')
    # Most-used terms (issue #1075): the terms each live glossary's practice questions use most, as one A-Z list,
    # so the hub has real text and links for readers and search engines. Counted from question, choice and
    # explanation text at build time; a new exam's glossary joins on its own once it is live.
    def _qtexts(g):
        if g['securities']:
            tags = {x['t'] for x in g['exams']}
            return [' '.join(str(v) for k, v in q.items() if k in ('q', 'c', 'e'))
                    for d in SECURITIES if d['prefix'] in tags for q in d['qs']]
        rx = next((x for x in REGISTRY_EXAMS if g['deck'] and g['deck'].get('registry') and x['slug'] == g['slug']), None)
        if rx:  # registry exams (#1204): their loaded general and state questions
            return [' '.join([q['q']] + list(q['c']) + [q.get('e', '')]) for q in rx['qs'] + [q for v in rx['states'].values() for q in v]]
        pre = next((d['prefix'] for d in EXAM_DEFS if d['slug'] == g['slug']), None)
        out = []
        for f in (f'{pre}_General_Bank.csv', f'{pre}_State_Questions.csv') if pre else ():
            fp = os.path.join(DATA, f)
            if os.path.exists(fp):
                out += [' '.join(r.get(k) or '' for k in ('Question', 'Choice A', 'Choice B', 'Choice C', 'Choice D', 'Explanation'))
                        for r in csv.DictReader(open(fp, encoding='utf-8-sig'))]
        return out
    _short = {'securities': 'Securities'}
    _picks = [(t, _short.get(g['slug'], g['name']), f'{g["slug"]}.html')
              for g in (_glive or GLOSSARIES) for t in glossary.top_terms(g['items'], _qtexts(g), 15)]
    _n_top = len({glossary._sort_key(t['term']) for t, _, _ in _picks})
    _total = sum(len(g['items']) for g in (_glive or GLOSSARIES))
    _most_used = (f'<section class="block" id="most-used"><h2>Most-used exam terms, A to Z</h2>'
                  f'<p class="sub">These {_n_top} terms come up most often in our practice questions, so they are a good place to start. '
                  f'Each one links to its plain-English definition. The full glossaries cover {_total:,} terms, and every term has a '
                  f'flashcard so you can drill it.</p>{glossary.top_terms_html(_picks)}</section>') if _picks else ''
    body = body_template('glossary_hub.html', crumbs=crumbs('../', [(None, 'Glossary')]), glossaries=_gcards, most_used=_most_used)
    FILES['glossary/index.html'] = page('glossary/index.html', ttl('Insurance, Securities and Real Estate Exam Glossary' if RE_NAT else 'Insurance and Securities Exam Glossary'),
        fields_desc('Plain-English glossaries for {fields} licensing exams, with a flashcard for every term.'),
        body, 'glossary/index.html', [crumb_schema([('glossary/index.html', 'Glossary')])], noindex=not _glive)
    if not _glive: HIDDEN_PAGES.add('glossary/index.html')

# ---------------------------------------------------------------- 404
body = body_template('404.html', cta_page=MAIN['page'] if len(EXAMS) == 1 else 'exams.html')
# ---------------------------------------------------------------- retake rules by state (issue #210)
# One table built from the sourced "Retakes" facts in the state facts files, so it stays current when facts
# change. A state with no verified retake fact says "Check with your state" and links its insurance department.
# Hidden until the Guides launch switch (#214): noindex, left out of the sitemap, and nothing links to it
# (state pages link here next to their retake rule once GUIDES_LIVE is on, issue #211).
if not GUIDES_LIVE: HIDDEN_PAGES.add(RETAKE_PAGE)
def _retake(x, code):
    st = FACTS.get((x['slug'], code)) or {}
    f = next((f for f in st.get('facts', []) if f.get('label') == 'Retakes'), None)
    return f, st.get('dept') or {}
_rows = ''
_n_rules = 0
for code in sorted({s['code'] for s in STATES}, key=lambda c: STATE_NAMES.get(c, c)):
    nm = STATE_NAMES.get(code, code)
    got = [(x, *_retake(x, code)) for x in EXAMS]
    have = [(x, f) for x, f, _ in got if f]
    _n_rules += bool(have)
    def cite(f): return f'<a class="rsrc" href="{e(f["url"])}" target="_blank" rel="nofollow noopener">Source: {e(f["source"])}</a>'
    if have and len(have) == len(EXAMS) and len({f['value'] for _, f in have}) == 1:
        f = have[0][1]
        rule = f'<p>{e(f["value"])}</p>{cite(f)}'
    elif have:
        rule = ''.join(f'<p><b>{e(x["name"])}:</b> {e(f["value"])}</p>{cite(f)}' if f else
                       f'<p><b>{e(x["name"])}:</b> Check with your state.</p>' for x, f, _ in got)
    else:
        dept = next((d for _, _, d in got if d.get('url')), {})
        rule = ('<p>Check with your state.' + (f' <a href="{e(dept["url"])}" target="_blank" rel="noopener">{e(dept["name"])}</a></p>' if dept else '</p>'))
    links = ' '.join(f'<a href="{STATE_PAGE[(x["slug"], code)]["page"]}">{e(x["name"])}</a>'
                     for x in EXAMS if (x['slug'], code) in STATE_PAGE)
    _rows += f'<tr><th scope="row">{e(nm)}</th><td data-label="Retake rule">{rule}</td><td data-label="Practice" class="rprac">{links}</td></tr>'
# Securities retake rules (issue #1052): FINRA and NASAA waiting periods are national, so one short table. Each
# group lists rule versions with an optional start date; the build shows the version in force today as the rule
# and the next one as a dated change, so the page updates itself on the first deploy after a change date.
def _sec_retakes():
    rows, today = '', TODAY.isoformat()
    for g in load_json('securities_retakes.json')['groups']:
        vs = g['versions']
        now = [v for v in vs if v.get('from', '') <= today][-1]
        nxt = next((v for v in vs if v.get('from', '') > today), None)
        def cite(v): return f'<a class="rsrc" href="{e(v["url"])}" target="_blank" rel="nofollow noopener">Source: {e(v["source"])}</a>'
        rule = f'<p>After a first or second failed attempt: wait <b>{e(now["after_1_2"])}</b>.</p><p>Then: {e(now["after_3"])}.</p>{cite(now)}'
        if nxt:
            d = datetime.date.fromisoformat(nxt['from'])
            rule += (f'<p class="rchange"><b>Changing {d.strftime("%B")} {d.day}, {d.year}:</b> '
                     + (f'{e(nxt["after_1_2"])} after a first or second failed attempt, and ' if nxt['after_1_2'] != now['after_1_2'] else '')
                     + f'{e(nxt["after_3"])}.</p>{cite(nxt)}')
        notes = ''.join(f'<p class="rnote">{e(n["text"])}</p>' for n in g.get('notes', []) if n.get('until', '9999') > today)
        rows += (f'<tr><th scope="row">{e(g["name"])}<br><span class="muted">{e(g["exams"])}</span></th>'
                 f'<td data-label="Retake rule">{rule}{notes}</td></tr>')
    return rows
_sec_links = ', '.join(f'<a href="{d["page"]}">{e(d["name"])}</a>' for d in LIVE_SECURITIES)
rbody = body_template('retake_rules.html', crumbs=crumbs('', [(None, 'Retake rules')]), rows=_rows,
    n_rules=_n_rules, n_states=len({s['code'] for s in STATES}), sec_rows=_sec_retakes(),
    sec_practice=(f'<p class="note">Practice for your retake: {_sec_links}.</p>' if _sec_links else ''))
FILES[RETAKE_PAGE] = page(RETAKE_PAGE, 'Exam Retake Rules: Insurance by State, FINRA and NASAA',
    'How soon you can retake a failed insurance exam in every state, plus FINRA and NASAA waiting periods for securities exams, with sources.',
    rbody, '', [crumb_schema([(RETAKE_PAGE, 'Retake rules')])], noindex=RETAKE_PAGE in HIDDEN_PAGES)

# ---------------------------------------------------------------- official pass rates (issue #1751)
# One page of pass rates that an official body publishes (exam owner or regulator), each with its period, source
# and the date we last checked it. NCLEX national rates come from nclex_exams.json (the exam pages show the same
# numbers); everything else is in content/pass_rates.json. An exam that is not live is left off. No estimates.
PASS_RATES = load_json('pass_rates.json')
def _pr_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f'<time datetime="{d.isoformat()}">{d.strftime("%B")} {d.day}, {d.year}</time>'
def _pr_src(url, source, verified):
    return (f'<p class="note">Source: <a href="{e(url)}" target="_blank" rel="nofollow noopener">{e(source)}</a>. '
            f'Last verified {_pr_date(verified)}.</p>')
def _pr_sections():
    reg = {x['slug']: x for x in REGISTRY_EXAMS if x.get('live')}
    out, jump = [], []
    nf = NCLEX_FACTS
    nx = [(k, reg[f'nclex-{k.lower()}']) for k in ('RN', 'PN') if f'nclex-{k.lower()}' in reg]
    if nx:
        prs = {k: nf['exams'][k]['pass_rates'] for k, _ in nx}
        hdr = ''.join(f'<th scope="col">NCLEX-{k}</th>' for k, _ in nx)
        body = ''.join(f'<tr><th scope="row">{lab}</th>' + ''.join(f'<td data-label="NCLEX-{k}">{e(prs[k][key])}</td>' for k, _ in nx) + '</tr>'
                       for key, lab in (('first_us', 'First time, educated in the U.S.'), ('repeat_us', 'Repeat takers, educated in the U.S.'),
                                        ('first_intl', 'First time, educated outside the U.S.')))
        bs = PASS_RATES['nclex_by_state']
        deg = ''.join(f'{e(n)} {e(v[2])} ({v[0]:,} takers)' + ('; ' if i == 0 else '') for i, (n, v) in enumerate(bs['RN_degree'].items()))
        prac = ' and '.join(f'<a href="{x["page"]}">NCLEX-{k} practice</a>' for k, x in nx)
        jump.append(('nclex', 'NCLEX-RN and PN'))
        out.append(
            '<section class="block" id="nclex"><h2>NCLEX-RN and NCLEX-PN pass rates</h2>'
            f'<table class="rtable prt"><caption>Pass rates for U.S. licensure, {e(bs["period"])}.</caption>'
            f'<thead><tr><th scope="col">Candidates</th>{hdr}</tr></thead><tbody>{body}</tbody></table>'
            '<h3>What moves the rate</h3><ul>'
            '<li><b>First try or not.</b> Repeat takers pass far less often than first-time takers, on both exams.</li>'
            '<li><b>Where you trained.</b> Candidates educated outside the U.S. pass less often the first time.</li>'
            f'<li><b>Degree type matters less.</b> First-time NCLEX-RN rates by degree in 2025: {deg}.</li>'
            '<li><b>Your state.</b> Rates by state or territory, as NCSBN lists them, are in the next table.</li></ul>'
            f'<p>Practice under the same rules: {prac}.</p>'
            + _pr_src(nf['pass_rates_url'], nf['pass_rates_source'], bs['verified']) + '</section>')
        states = sorted(set(bs['RN']) | set(bs['PN']))
        def cell(k, n):
            v = bs[k].get(n)
            return (f'<td data-label="{k} takers">{v[0]:,}</td><td data-label="{k} rate">{e(v[2])}</td>'
                    if v else f'<td data-label="{k} takers">-</td><td data-label="{k} rate">-</td>')
        ks = [k for k, _ in nx]
        rows = ''.join(f'<tr><th scope="row">{e(n)}</th>' + ''.join(cell(k, n) for k in ks) + '</tr>' for n in states)
        tot = '<tr><th scope="row">All U.S. programs</th>' + ''.join(
            f'<td data-label="{k} takers">{bs[k + "_total"][0]:,}</td><td data-label="{k} rate">{e(bs[k + "_total"][2])}</td>' for k in ks) + '</tr>'
        th = ''.join(f'<th scope="col">NCLEX-{k} takers</th><th scope="col">NCLEX-{k} pass rate</th>' for k in ks)
        jump.append(('nclex-states', 'NCLEX by state'))
        out.append(
            '<section class="block" id="nclex-states"><h2>NCLEX pass rates by state</h2>'
            '<p class="sub">First-time candidates educated in the U.S., by jurisdiction (state or territory) as NCSBN lists them. '
            'Small programs swing from year to year, so read a rate next to its number of takers.</p>'
            f'<table class="rtable prt prtable"><caption>First-time NCLEX pass rates by state, {e(bs["period"])}.</caption>'
            f'<thead><tr><th scope="col">State or territory</th>{th}</tr></thead><tbody>{rows}{tot}</tbody></table>'
            + _pr_src(bs['url'], bs['source'], bs['verified']) + '</section>')
    names = {'nmls-safe-mlo': ('mlo', 'SAFE MLO Test (NMLS) pass rate'), 'ptcb-ptce': ('ptce', 'PTCE pass rate (pharmacy technician)')}
    for g in PASS_RATES['exams']:
        x = reg.get(g['exam'])
        if not x: continue
        aid, h2 = names.get(g['exam'], (g['exam'], f'{x["name"]} pass rate'))
        jump.append((aid, x['name']))
        counts = any(n for _, _, n in g['rows'])  # the count column shows only when the publisher ties a count to the rate
        rows = ''.join(f'<tr><th scope="row">{e(lab)}</th><td data-label="Pass rate">{e(rate)}</td>'
                       + (f'<td data-label="Takers">{f"{n:,}" if n else "Not published"}</td>' if counts else '') + '</tr>' for lab, rate, n in g['rows'])
        out.append(
            f'<section class="block" id="{aid}"><h2>{e(h2)}</h2>'
            f'<table class="rtable prt"><caption>Published by {e(g["publisher"])}, {e(g["period"])}.</caption>'
            f'<thead><tr><th scope="col">Candidates</th><th scope="col">Pass rate</th>' + ('<th scope="col">Exams taken</th>' if counts else '') + f'</tr></thead><tbody>{rows}</tbody></table>'
            + ''.join(f'<p>{e(t)}</p>' for t in g.get('notes', []))
            + f'<p><a href="{x["page"]}">Take the free {e(x["name"])} practice test</a>.</p>'
            + _pr_src(g['url'], g['source'], g['verified']) + '</section>')
    sc = PASS_RATES['securities']
    live = {d['prefix']: d for d in LIVE_SECURITIES}
    if live:
        prac = ', '.join(f'<a href="{d["page"]}">{e(d["name"])}</a>' for d in LIVE_SECURITIES)
        jump.append(('securities', 'Securities'))
        out.append(
            '<section class="block" id="securities"><h2>Securities exam pass rates (SIE, Series 6, 7, 63, 65, 66 and more)</h2>'
            f'<p>{e(sc["none"])} The closest official figure is one combined number for {e(sc["covers"])}, '
            f'from {e(sc["period"])}: FINRA wrote, &quot;{e(sc["statement"])}&quot;</p>'
            '<p>Any single Series 7 or Series 65 pass rate you see elsewhere is an estimate or a prep company&#39;s own figure.</p>'
            f'<p>Free practice: {prac}.</p>' + _pr_src(sc['url'], sc['source'], sc['verified']) + '</section>')
    out.append('<section class="block narrow prose" id="not-listed"><h2>Exams not on this page</h2>'
               '<p>Insurance and real estate exams are run state by state, and only some states publish their pass rates. '
               'They are not on this page yet. Driver&#39;s permit and CDL tests have no national pass rate.</p></section>')
    jump.append(('not-listed', 'Not listed'))
    return out, jump
_pr_out, _pr_jump = _pr_sections()
_pr_ver = max([PASS_RATES['nclex_by_state']['verified'], PASS_RATES['securities']['verified']] + [g['verified'] for g in PASS_RATES['exams']])
prbody = body_template('pass_rates.html', crumbs=crumbs('', [(None, 'Pass rates')]),
    jump=''.join(f'<a href="#{a}">{e(t)}</a>' for a, t in _pr_jump), verified=_pr_date(_pr_ver),
    sections='<div class="ad-slot" data-ad="passrates-mid"></div>'.join(_pr_out[:2]) + ''.join(_pr_out[2:]))
FILES[PASS_RATES_PAGE] = page(PASS_RATES_PAGE, 'Licensing Exam Pass Rates: NCLEX by State, NMLS, PTCB, FINRA',
    'Official pass rates for the NCLEX-RN and NCLEX-PN (with every state), the SAFE MLO Test and the PTCE, plus what FINRA says about securities exams. Sources and dates.',
    prbody, '', [crumb_schema([(PASS_RATES_PAGE, 'Pass rates')])])

# ---------------------------------------------------------------- get licensed hub (issue #1051)
# One place for "how do I get licensed": insurance is state by state (links to each state page's licensing steps, #1760), securities
# is national (a few sourced facts plus the comparison guides). Real estate joins when its state guides exist.
if not GUIDES_LIVE: HIDDEN_PAGES.add(LICENSED_PAGE)
_lic_ins_guides = ''.join(f'<li><a href="{h}">{t}</a></li>' for h, t in
    [(guide_page('how-to-get-insurance-license'), 'How to get your insurance license, step by step'),
     (guide_page('which-insurance-license-first'), 'Which insurance license should you get first?'),
     (RETAKE_PAGE + '#insurance', 'Insurance retake rules by state')] if h)
_lic_sec_guides = ''.join(f'<li><a href="{h}">{t}</a></li>' for h, t in
    [(guide_page('how-to-get-securities-registered'), 'How to get registered for securities, step by step'),  # #1058
     (guide_page('which-securities-exam'), 'Which securities exam do you need?'),                          # #1059
     (guide_page('sie-vs-series-6'), 'SIE vs Series 6'),
     (guide_page('sie-vs-series-7'), 'SIE vs Series 7'),
     (guide_page('series-6-vs-series-7'), 'Series 6 vs Series 7'),
     (guide_page('series-63-vs-series-65-vs-series-66'), 'Series 63 vs 65 vs 66'),
     (guide_page('series-24-vs-series-9-and-10'), 'Series 24 vs Series 9 and 10'),  # #1219, linked from the list in #1749
     (RETAKE_PAGE + '#securities', 'FINRA and NASAA retake rules')] if h)
lbody = body_template('get_licensed.html', crumbs=crumbs('', [(None, 'Get licensed')]),
    states=''.join(f'<li><a href="{g["page"]}#licensing">{e(g["name"])}</a></li>' for g in LIC_STATES),
    n_states=states_n(len(LIC_STATES)), ins_guides=_lic_ins_guides, sec_guides=_lic_sec_guides,
    sec_practice=', '.join(f'<a href="{d["page"]}">{e(d["name"])}</a>' for d in LIVE_SECURITIES))
FILES[LICENSED_PAGE] = page(LICENSED_PAGE, 'How to Get Licensed: Insurance and Securities',
    'How to get your insurance license in your state, and how securities registration works: the SIE, firm sponsorship and the NASAA exams, with sources.',
    lbody, '', [crumb_schema([(LICENSED_PAGE, 'Get licensed')])], noindex=LICENSED_PAGE in HIDDEN_PAGES)

# ---------------------------------------------------------------- recommended courses (issue #849)
# The only page that may carry affiliate links. Hidden (noindex, out of the sitemap, unlinked) until
# RESOURCES_LIVE is on. KAPLAN_LINKS maps an entry key to its Rakuten tracking URL; an entry with no link
# renders as plain text, so no placeholder or non-tracking Kaplan link ever ships.
if not RESOURCES_LIVE: HIDDEN_PAGES.add('resources.html')
KAPLAN_LINKS = {  # keys: lh, pc, sie, s6, s7, s63, s65, s66 — Rakuten tracking URLs (10% Offer 2055910); lh/pc are Rakuten deep links to Kaplan's general insurance pages
    'lh': 'https://click.linksynergy.com/deeplink?id=IveuZ5yfAls&mid=1697&murl=https%3A%2F%2Fwww.kaplanfinancial.com%2Finsurance%2Flife-health',
    'pc': 'https://click.linksynergy.com/deeplink?id=IveuZ5yfAls&mid=1697&murl=https%3A%2F%2Fwww.kaplanfinancial.com%2Finsurance%2Fproperty-casualty',
    'sie': 'https://click.linksynergy.com/fs-bin/click?id=IveuZ5yfAls&offerid=2055910.10005347&type=3&subid=0',
    's6': 'https://click.linksynergy.com/fs-bin/click?id=IveuZ5yfAls&offerid=2055910.10005350&type=3&subid=0',
    's7': 'https://click.linksynergy.com/fs-bin/click?id=IveuZ5yfAls&offerid=2055910.10005346&type=3&subid=0',
    's63': 'https://click.linksynergy.com/fs-bin/click?id=IveuZ5yfAls&offerid=2055910.10005344&type=3&subid=0',
    's65': 'https://click.linksynergy.com/fs-bin/click?id=IveuZ5yfAls&offerid=2055910.10005348&type=3&subid=0',
    's66': 'https://click.linksynergy.com/fs-bin/click?id=IveuZ5yfAls&offerid=2055910.10005349&type=3&subid=0',
}
def _kap(key, text):
    url = KAPLAN_LINKS.get(key)
    return f'<a href="{e(url)}" rel="sponsored nofollow noopener" target="_blank">{e(text)}</a>' if url else e(text)
_sec = [('sie', 'Kaplan SIE exam prep (Securities Industry Essentials)'), ('s6', 'Kaplan Series 6 exam prep'),
        ('s7', 'Kaplan Series 7 exam prep'), ('s63', 'Kaplan Series 63 exam prep'),
        ('s65', 'Kaplan Series 65 exam prep'), ('s66', 'Kaplan Series 66 exam prep')]
_res_body = content('resources.html', crumbs=crumbs('', [(None, 'Recommended courses')]),
    kaplan_lh=_kap('lh', 'Kaplan Life and Health insurance exam prep'),
    kaplan_pc=_kap('pc', 'Kaplan Property and Casualty insurance exam prep'),
    kaplan_sec=''.join(f'<li>{_kap(k, t)}</li>' for k, t in _sec))
FILES['resources.html'] = page('resources.html', 'Recommended Licensing Exam Courses | Pass the License',
    'Courses we recommend for insurance and securities licensing exams, with a plain-language affiliate disclosure.',
    _res_body, '', [crumb_schema([('resources.html', 'Recommended courses')])], noindex='resources.html' in HIDDEN_PAGES)

# NCLEX item screen preview (#1565, #1568): the sample items in site/content/ngn_preview.json, one practice card
# each, then the sample case study in the case player.
# Hidden (noindex, out of the sitemap, unlinked, no ads) until the NCLEX section (#1604) replaces it.
NGN_PREVIEW = 'ngn-preview.html'
HIDDEN_PAGES.add(NGN_PREVIEW)
with open(os.path.join(CONTENT, 'ngn_preview.json'), encoding='utf-8') as _fh:
    _ngn_prev = json.load(_fh)
for _it in _ngn_prev['items']:
    _errs = ngn_items.check_item(_it)[0] + ngn_items.check_numbers(_it)
    if _errs: raise SystemExit('ngn_preview.json: ' + '; '.join(_errs))
_errs = ngn_items.check_case(_ngn_prev['case']) + ngn_items.check_links(_ngn_prev['case_items'], [_ngn_prev['case']])
for _it in _ngn_prev['case_items']: _errs += ngn_items.check_item(_it)[0]
_errs += ngn_items.missing_images(_ngn_prev['items'] + _ngn_prev['case_items'], os.path.join(SRC, 'q-img'))
if _errs: raise SystemExit('ngn_preview.json case: ' + '; '.join(_errs))
_ngn_json = json.dumps({k: _ngn_prev[k] for k in ('items', 'case', 'case_items')}, ensure_ascii=True,
                       separators=(',', ':')).replace('</', '<\\/')
_ngn_body = ('<div class="wrap"><div class="single-column"><div class="page-head">' + crumbs('', [(None, 'NCLEX item preview')]) +
    '<h1>NCLEX item screen preview</h1>'
    '<p class="lede">Sample items for checking the NCLEX item screens. They are not exam content and are not in '
    'the question bank. Answer an item, then choose Check answer to see the score and rationales.</p></div>'
    + nclex_notices() +
    '<div class="ngn-list" data-ngn="ngn-preview-data"></div></div>'
    '<h2 class="ngn-case-intro">Case study player</h2>'
    '<div class="ngn-case-host" data-ngn-case="ngn-preview-data"></div>'
    f'<script type="application/json" id="ngn-preview-data">{_ngn_json}</script>'
    '<div class="single-column">' + nclex_legal_section() + nclex_footer() + '</div></div>')
FILES[NGN_PREVIEW] = page(NGN_PREVIEW, 'NCLEX Item Screen Preview | Pass the License',
    'Sample items for checking the NCLEX item screens and the case study player: SATA, matrix, drop-down and more.',
    _ngn_body, '', None, noindex=True)

# NCLEX practice modes preview (#1569): the simulation and topic quizzes on the same sample items, with a short demo
# form beside the real 85-item form (which the samples cannot fill, so it shows the "bank is still growing" note).
# Hidden like ngn-preview.html; the RN and PN exam pages (#1604) mount the same module on the published bank.
NGN_PRACTICE = 'ngn-practice-preview.html'
HIDDEN_PAGES.add(NGN_PRACTICE)
_demo_form = {'id': 'demo', 'label': 'Short demo form (13 items, 20 minutes)', 'counts': {'SIPC': 2, 'PPT': 2, 'PA': 2},
              'cases': 1, 'pretest': 1, 'minNgn': 1, 'minutes': 20}
_real_85 = {'id': '85', 'label': '85 items', 'cases': 3, 'pretest': 15, 'minNgn': 8, 'minutes': 300,
            'counts': dict(zip(ngn_items.CLIENT_NEEDS['RN'], (9, 7, 5, 5, 5, 8, 6, 7)))}
_sim_json = json.dumps({'exam': 'RN', 'slug': 'ngn-practice-preview', 'needs': ngn_items.CLIENT_NEEDS['RN'],
                        'items': _ngn_prev['items'] + _ngn_prev['case_items'], 'cases': [_ngn_prev['case']],
                        'forms': [_demo_form, _real_85]}, ensure_ascii=True, separators=(',', ':')).replace('</', '<\\/')
FILES[NGN_PRACTICE] = page(NGN_PRACTICE, 'NCLEX Practice Modes Preview | Pass the License',
    'Sample run of the NCLEX practice exam simulation and topic quizzes: timer, calculator and results report.',
    '<div class="wrap"><div class="single-column"><div class="page-head">' + crumbs('', [(None, 'NCLEX practice preview')]) +
    '<h1>NCLEX practice modes preview</h1>'
    '<p class="lede">The practice exam and topic quizzes, run on the sample items. They are not exam content and are '
    'not in the question bank.</p></div>'
    + nclex_notices() + '<div class="ngn-sim-host" data-ngn-sim="ngn-sim-data"></div>'
    + nclex_legal_section() + nclex_footer() + '</div>'
    f'<script type="application/json" id="ngn-sim-data">{_sim_json}</script></div>', '', None, noindex=True)

# Public NCLEX correction log (#1571): every fixed item from site/content/nclex_corrections.json, newest first.
# Hidden with the other NCLEX pages until the NCLEX launch (#1605, #1606): public once either exam is live.
if not any(x['live'] for x in REGISTRY_EXAMS if x['slug'] in ('nclex-rn', 'nclex-pn')):
    HIDDEN_PAGES.add(NCLEX_CORRECTIONS)
_ncx = load_json('nclex_corrections.json')['entries']
for _c in _ncx:
    if set(_c) != {'date', 'item_id', 'change', 'pr'} or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', _c['date']) \
            or not re.fullmatch(r'(RN|PN)-[A-Z0-9-]+', _c['item_id']) or not re.fullmatch(r'\d+', str(_c['pr'])) \
            or not _c['change'].strip() or not _c['change'].isascii():
        raise SystemExit(f'nclex_corrections.json: bad entry {_c!r} (date YYYY-MM-DD, item_id RN-/PN-, change, pr number)')
_ncx = sorted(_ncx, key=lambda c: c['date'], reverse=True)
_ncx_rows = ''.join(f'<tr><td>{e(c["date"])}</td><td>{e(c["item_id"])}</td><td>{e(c["change"])}</td></tr>' for c in _ncx)
_ncx_body = ('<div class="wrap"><div class="single-column"><div class="page-head">' + crumbs('', [(None, 'NCLEX correction log')]) +
    '<h1>NCLEX correction log</h1>'
    '<p class="lede">Every correction to an NCLEX practice item, newest first: what was wrong and what we changed. '
    'Found an error? Use Report an error under the item&#39;s rationale.</p></div>'
    + (f'<div class="ngn-scroll"><table class="nclex-corrections"><thead><tr><th scope="col">Date</th><th scope="col">Item</th>'
       f'<th scope="col">Correction</th></tr></thead><tbody>{_ncx_rows}</tbody></table></div>' if _ncx else
       '<p>No corrections yet.</p>')
    + nclex_legal_section() + nclex_footer() + '</div></div>')
FILES[NCLEX_CORRECTIONS] = page(NCLEX_CORRECTIONS, 'NCLEX Correction Log | Pass the License',
    'Every correction to a Pass the License NCLEX practice item: the date, the item and what changed.',
    _ncx_body, '', None, noindex=NCLEX_CORRECTIONS in HIDDEN_PAGES)

FILES['404.html'] = page('404.html', 'Page not found | Pass the License', 'Page not found.', body, '', None, noindex=True)

for _slug in (GUIDE_FAILED, GUIDE_FAILED_SEC, GUIDE_RETAKE, TAX_GUIDE, *(c[0] for c in COMPARE_GUIDES)):  # never link a guide page that was not built (issue #211)
    if guide_page(_slug) and guide_page(_slug) not in FILES: raise SystemExit(f'Guide link to missing page: {_slug}')

# ---------------------------------------------------------------- clean links
# Cloudflare Pages serves /states for states.html, and the sitemap and canonical tags use those clean URLs.
# Rewrite every internal link to a root-relative clean URL so no click goes through a redirect.
def clean_links(path, doc):
    base = posixpath.dirname(path)
    def fix(m):
        attr, target, frag = m.group(1), m.group(2), m.group(3) or ''
        full = posixpath.normpath(posixpath.join(base, target))
        url = '/' if full == 'index' else '/' + (full[:-5] if full.endswith('/index') else full)  # guides/index -> /guides/
        return f'{attr}="{url}{frag}"'
    doc = re.sub(r'(href|value|data-next)="(?!/|https?:|mailto:|#)([^"#]+)\.html(#[^"]*)?"', fix, doc)
    def asset(m):
        return f'{m.group(1)}="/' + posixpath.normpath(posixpath.join(base, m.group(2))) + '"'
    return re.sub(r'(href|src|srcset)="(?!/|https?:|mailto:|#|data:)([^"]*assets/[^"]+)"', asset, doc)
FILES = {f: clean_links(f, c) for f, c in FILES.items()}

# ---------------------------------------------------------------- write
if os.path.exists(DIST): shutil.rmtree(DIST)
for d in ('assets', 'topics', 'states', 'guides', 'flashcards', 'glossary', 'cheat-sheets', 'assets/guides'): os.makedirs(os.path.join(DIST, d))
if RE_PAGES: os.makedirs(os.path.join(DIST, 'real-estate'))  # #918
if PATHS: os.makedirs(os.path.join(DIST, 'paths'))  # career path hubs (#1066)
for f, c in FILES.items():
    # Performance optimization: str.isascii() runs in C without Python-level generator or ord() loop overhead
    if not c.isascii():
        bad = sorted({ch for ch in c if ord(ch) > 127})
        raise SystemExit(f'Non-ASCII characters in {f}: {bad}')
    open(os.path.join(DIST, f), 'w', encoding='ascii').write(c)
shutil.copy(os.path.join(SRC, 'site.css'), os.path.join(DIST, 'assets', 'site.css'))
# quiz.js ships minified (issue #402); tests read the commented source in site/src.
with open(os.path.join(SRC, 'quiz.js'), encoding='utf-8') as _fh:
    _quiz_src = _fh.read()
with open(os.path.join(DIST, 'assets', 'quiz.js'), 'w', encoding='utf-8') as _fh:
    _fh.write(jsmin.minify(_quiz_src))
with open(os.path.join(SRC, 'flashcards.js'), encoding='utf-8') as _fh:  # study tool (issue #466), minified like quiz.js
    _fc_src = _fh.read()
with open(os.path.join(DIST, 'assets', 'flashcards.js'), 'w', encoding='utf-8') as _fh:
    _fh.write(jsmin.minify(_fc_src))
with open(os.path.join(SRC, 'termlinks.js'), encoding='utf-8') as _fh:  # flashcard terms in quiz explanations (issue #468)
    _tl_src = _fh.read()
with open(os.path.join(DIST, 'assets', 'termlinks.js'), 'w', encoding='utf-8') as _fh:
    _fh.write(jsmin.minify(_tl_src))
with open(os.path.join(SRC, 'states.js'), encoding='utf-8') as _fh:  # state picker on /states (issue #1791)
    _st_src = _fh.read()
with open(os.path.join(DIST, 'assets', 'states.js'), 'w', encoding='utf-8') as _fh:
    _fh.write(jsmin.minify(_st_src))
with open(os.path.join(SRC, 'glossary.js'), encoding='utf-8') as _fh:  # glossary search and views (issue #467)
    _gl_src = _fh.read()
with open(os.path.join(DIST, 'assets', 'glossary.js'), 'w', encoding='utf-8') as _fh:
    _fh.write(jsmin.minify(_gl_src))
with open(os.path.join(SRC, 'guides-hub.js'), encoding='utf-8') as _fh:  # guides hub track toggle (issue #1064)
    _gh_src = _fh.read()
with open(os.path.join(DIST, 'assets', 'guides-hub.js'), 'w', encoding='utf-8') as _fh:
    _fh.write(jsmin.minify(_gh_src))
for _ngn_name, _ngn_data in NGN_DATA_FILES.items():  # NCLEX exam banks (#1604)
    with open(os.path.join(DIST, 'assets', _ngn_name), 'w', encoding='ascii') as _fh:
        _fh.write(_ngn_data)
for _ngn_js in ('ngn-legal.js', 'ngn-score.js', 'ngn-render.js', 'ngn-case.js', 'ngn-sim.js'):  # NCLEX legal (#1571), scoring (#1564), screens (#1565), cases (#1568), practice (#1569)
    with open(os.path.join(SRC, _ngn_js), encoding='utf-8') as _fh:
        _ngn_src = _fh.read()
    with open(os.path.join(DIST, 'assets', _ngn_js), 'w', encoding='utf-8') as _fh:
        _fh.write(jsmin.minify(_ngn_src))
with open(os.path.join(SRC, 'share.js'), encoding='utf-8') as _fh:  # share your score (#1747)
    _sh_src = _fh.read()
with open(os.path.join(DIST, 'assets', 'share.js'), 'w', encoding='utf-8') as _fh:
    _fh.write(jsmin.minify(_sh_src))
with open(os.path.join(SRC, 'planner.js'), encoding='utf-8') as _fh:  # study plan generator (issue #848)
    _pl_src = _fh.read()
with open(os.path.join(DIST, 'assets', 'planner.js'), 'w', encoding='utf-8') as _fh:
    _fh.write(jsmin.minify(_pl_src))
with open(os.path.join(DIST, 'assets', 'plan-data.js'), 'w', encoding='ascii') as _fh:
    _fh.write('window.PTL_PLAN=' + json.dumps({'exams': PLAN_EXAMS}, ensure_ascii=True, separators=(',', ':')) + ';\n')
with open(os.path.join(SRC, 'license-cost.js'), encoding='utf-8') as _fh:  # license cost calculator (#1754)
    _lc_src = _fh.read()
with open(os.path.join(DIST, 'assets', 'license-cost.js'), 'w', encoding='utf-8') as _fh:
    _fh.write(jsmin.minify(_lc_src))
with open(os.path.join(DIST, 'assets', 'license-cost-data.js'), 'w', encoding='ascii') as _fh:
    _fh.write('window.PTL_COST=' + json.dumps({'exams': COST_EXAMS}, ensure_ascii=True, separators=(',', ':')) + ';\n')
shutil.copy(os.path.join(SRC, 'theme.js'), os.path.join(DIST, 'assets', 'theme.js'))
# Rollbar error tracking (Trevor's call, 2026-11-10): the documented snippet,
# copied verbatim (see the header comment in site/src/rollbar.js).
shutil.copy(os.path.join(SRC, 'rollbar.js'), os.path.join(DIST, 'assets', 'rollbar.js'))
shutil.copy(os.path.join(SRC, 'study-layout.js'), os.path.join(DIST, 'assets', 'study-layout.js'))
# Question images (#1164): copy only the files a built question uses, from site/src/q-img/ to /assets/q-img/.
_q_imgs = {q['img'] for _x in REGISTRY_EXAMS for q in _x['qs'] + [q for _qs in _x.get('states', {}).values() for q in _qs]
           if q.get('img')}
for _it in _ngn_prev['items'] + [i for _x in REGISTRY_EXAMS for i in (_x.get('ngn') or {}).get('items', [])]:
    if _it.get('item_type') == 'hotspot_image': _q_imgs.add(_it['layout']['image'])  # NCLEX hot spots (#1567)
for _fd in FC_BUILT:  # card images (#1226): the same folder, only files a built card uses
    _q_imgs |= flashcards.images(_fd['cards'] + [c for _sd in _fd['states'].values() for c in _sd['cards']])
if _q_imgs:
    os.makedirs(os.path.join(DIST, 'assets', 'q-img'), exist_ok=True)
    for _img in sorted(_q_imgs):
        shutil.copy(os.path.join(SRC, 'q-img', _img), os.path.join(DIST, 'assets', 'q-img', _img))
if True:  # shared exam pages (#1132, #1138): progress and weak spots
    with open(os.path.join(SRC, 'progress.js'), encoding='utf-8') as _fh:
        _pg = _fh.read()
    with open(os.path.join(DIST, 'assets', 'progress.js'), 'w', encoding='utf-8') as _fh:
        _fh.write(jsmin.minify(_pg))
if RE_PAGES:  # real estate (#918): vendor picker script; question files are written with the other q- files
    with open(os.path.join(SRC, 're-vendor.js'), encoding='utf-8') as _fh:
        _rv = _fh.read()
    with open(os.path.join(DIST, 'assets', 're-vendor.js'), 'w', encoding='utf-8') as _fh:
        _fh.write(jsmin.minify(_rv))
os.makedirs(os.path.join(DIST, 'assets', 'fonts'))
for f in FONT_FILES:
    shutil.copy(os.path.join(SRC, 'fonts', f), os.path.join(DIST, 'assets', 'fonts', f))
for f in IMG_FILES:
    dest = os.path.join(DIST, 'assets', f) if f == 'og-image.png' else os.path.join(DIST, f)
    shutil.copy(os.path.join(SRC, 'img', f), dest)
if OG_FILES:
    os.makedirs(os.path.join(DIST, 'assets', 'og'))
    for f in OG_FILES: shutil.copy(os.path.join(OG_DIR, f), os.path.join(DIST, 'assets', 'og', f))
if OG_PIN_FILES:  # issue #1074: tall 2:3 Pinterest images, listed in docs/pinterest/pins.csv
    os.makedirs(os.path.join(DIST, 'assets', 'og', 'pin'))
    for f in OG_PIN_FILES: shutil.copy(os.path.join(OG_DIR, 'pin', f), os.path.join(DIST, 'assets', 'og', 'pin', f))
for f in BRAND_FILES:
    shutil.copy(os.path.join(SRC, 'img', f), os.path.join(DIST, 'assets', f))
if SHEET_PDF_FILES:  # #1750: current cheat sheet PDFs, and the pin image of each main sheet
    os.makedirs(os.path.join(DIST, 'assets', 'sheets'))
    for _s, _pin in SHEET_PDF_FILES:
        shutil.copy(os.path.join(SHEET_PDF_DIR, _s + '.pdf'), os.path.join(DIST, 'assets', 'sheets', _s + '.pdf'))
        if _pin: shutil.copy(os.path.join(SHEET_PDF_DIR, _s + '-pin.jpg'), os.path.join(DIST, 'assets', 'sheets', _s + '-pin.jpg'))
print(f'Cheat sheet PDFs: {len(SHEET_PDF_FILES)} offered')
# Installable web app (issue #803): manifest, offline page, service worker and its registration script.
open(os.path.join(DIST, 'site.webmanifest'), 'w').write(json.dumps({
    'id': '/', 'name': 'Pass the License', 'short_name': 'Pass the License',
    'description': f'Free practice tests for {FIELDS_TEXT} licensing exams.',
    'start_url': '/', 'scope': '/', 'display': 'standalone', 'lang': 'en-US', 'categories': ['education'],
    'background_color': '#ffffff', 'theme_color': '#1d2b6b',
    'icons': [{'src': '/icon-192.png', 'sizes': '192x192', 'type': 'image/png', 'purpose': 'any'},
              {'src': '/icon-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any'},
              {'src': '/icon-maskable-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'}]}, indent=2) + '\n')
# The offline page is self-contained (inline styles, root links) because the service worker serves it at any URL.
OFFLINE_HTML = (
    '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
    '<meta name="robots" content="noindex"><meta name="theme-color" content="#1d2b6b"><title>You are offline | Pass the License</title>'
    '<style>body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#fff;color:#14183a;line-height:1.5}'
    'main{max-width:34rem;margin:0 auto;padding:12vh 20px 40px}h1{font-size:1.6rem;margin:0 0 12px}'
    'a.btn{display:inline-block;margin-top:12px;padding:12px 18px;border-radius:10px;background:#1d2b6b;color:#fff;text-decoration:none;font-weight:700}'
    '@media (prefers-color-scheme:dark){body{background:#0d1330;color:#e9ecff}a.btn{background:#ffe14d;color:#14183a}}</style></head>'
    '<body><main><h1>You are offline</h1>'
    '<p>This page was not saved on your device. Pages, practice tests and flashcards you opened while online still work without a connection.</p>'
    '<p>Reconnect and try again, or go back to a page you have already opened.</p>'
    '<a class="btn" href="/">Back to the home page</a></main></body></html>\n')
open(os.path.join(DIST, 'offline.html'), 'w').write(OFFLINE_HTML)
with open(os.path.join(SRC, 'sw.js'), encoding='utf-8') as _fh: _sw_src = _fh.read()
import hashlib
_sw_version = hashlib.sha256((_sw_src + OFFLINE_HTML).encode('utf-8')).hexdigest()[:10]
open(os.path.join(DIST, 'sw.js'), 'w').write(_sw_src.replace('__VERSION__', _sw_version))
with open(os.path.join(SRC, 'state.js'), encoding='utf-8') as _fh:  # issue #1133: the remembered state and header button
    _sj = _fh.read()
assert '/*STATES*/{}' in _sj
with open(os.path.join(DIST, 'assets', 'state.js'), 'w', encoding='utf-8') as _out:
    _out.write(jsmin.minify(_sj.replace('/*STATES*/{}', json.dumps(dict(sorted(STATE_NAMES.items())), separators=(',', ':')))))
with open(os.path.join(SRC, 'consent.js'), encoding='utf-8') as _fh:
    with open(os.path.join(DIST, 'assets', 'consent.js'), 'w', encoding='utf-8') as _out: _out.write(jsmin.minify(_fh.read()))
with open(os.path.join(SRC, 'pwa.js'), encoding='utf-8') as _fh:
    with open(os.path.join(DIST, 'assets', 'pwa.js'), 'w', encoding='utf-8') as _out: _out.write(jsmin.minify(_fh.read()))
with open(os.path.join(SRC, 'ad-clear.js'), encoding='utf-8') as _fh:  # issue #1488: room for anchor ads
    with open(os.path.join(DIST, 'assets', 'ad-clear.js'), 'w', encoding='utf-8') as _out: _out.write(jsmin.minify(_fh.read()))
if os.path.exists(os.path.join(SRC, 'img', GUIDE_AUTHOR['headshot'])):
    shutil.copy(os.path.join(SRC, 'img', GUIDE_AUTHOR['headshot']), os.path.join(DIST, 'assets', GUIDE_AUTHOR['headshot']))
for g in GUIDES:  # guide PDFs (issue #206); no ads in PDFs
    if guide_pdf_ok(g):
        shutil.copy(os.path.join(GUIDE_PDF_DIR, g['slug'] + '.pdf'), os.path.join(DIST, 'assets', 'guides', g['slug'] + '.pdf'))
for lg in (BW_LOGO, BW_LOGO_DARK):
    if os.path.exists(os.path.join(SRC, lg)):
        shutil.copy(os.path.join(SRC, lg), os.path.join(DIST, 'assets', lg))
states_js = {c: STATE_NAMES.get(c, c) for c in sorted({q['st'] for q in STATEQ})}
topic_urls = {f"{t['line']} / {t['sec']}": f"/topics/{t['slug']}" for t in TOPICS}
for d in LIVE_SECURITIES:
    if d.get('shared_bank'):
        topic_urls.update({f"{d['line']} / {k}": '/' + pg.removesuffix('.html')
                           for k, pg in d['function_pages'].items()})
def _qfile(name, qs):
    open(os.path.join(DIST, 'assets', name), 'w', encoding='ascii').write(
        'window.QUESTIONS=(window.QUESTIONS||[]).concat(' +
        json.dumps(qs, ensure_ascii=True, separators=(',', ':')) + ');\n')
open(os.path.join(DIST, 'assets', 'q-meta.js'), 'w', encoding='ascii').write(
    'window.STATES=' + json.dumps(states_js, ensure_ascii=True) + ';\n' +
    'window.TOPIC_URLS=' + json.dumps(topic_urls, ensure_ascii=True, separators=(',', ':')) + ';\n')
for _t in TOPICS:  # one small file per topic page (issue #302); same content as that topic's slice of the exam file
    _qfile(f"q-topic-{_t['slug']}.js", [q for q in GEN if q['line'] == _t['line'] and q['sec'] == _t['sec']])
for d in LIVE_SECURITIES:
    _qfile('q-' + d['slug'] + '.js', d['qs'])
if RE_PAGES:  # real estate (#918): one national file shared by every page, one small file per state
    _qfile('q-real-estate.js', RE_NAT)
    for _c in RE_DONE:
        _qfile(f'q-real-estate-{_c.lower()}.js', RE_ST[_c])
for _f in REGISTRY_FIELDS:  # shared exam pages (#1132): general file plus one file per state, state questions tagged '<State> law'
    for _x in _f['exams']:
        if _x['qs']:
            _qfile(f"q-{_x['slug']}.js", _x['qs'])
            for _c, _sq in _x['states'].items():
                _qfile(f"q-{_x['slug']}-{_c.lower()}.js", [dict(q, line=f'{STATE_NAMES[_c]} law') for q in _sq])
for _xd in EXAM_DEFS:
    _qfile(f"q-{_xd['slug']}.js", [q for q in GEN if q['line'] in _xd['lines']])
    # ID and line only, for state pages' setup counts and saved-miss lists before Start (issue #402)
    open(os.path.join(DIST, 'assets', f"q-{_xd['slug']}-index.js"), 'w', encoding='ascii').write(
        'window.GEN_INDEX=window.GEN_INDEX||{};window.GEN_INDEX[' + json.dumps(_xd['slug']) + ']=' +
        json.dumps([[q['id'], q['line']] for q in GEN if q['line'] in _xd['lines']], ensure_ascii=True, separators=(',', ':')) + ';\n')
for _fd in FC_BUILT:  # state card data, one small file per state (issue #471)
    for _code, _sd in _fd['states'].items():
        with open(os.path.join(DIST, 'assets', f"q-fc-{_fd['slug']}-{_code}.js"), 'w', encoding='ascii') as _fh:
            _fh.write(flashcards.state_payload(_fd['slug'], _code, _sd))
for _fd in FC_BUILT:  # card data per deck; the q- prefix keeps it under the /assets/q-* rate limit
    with open(os.path.join(DIST, 'assets', f"q-fc-{_fd['slug']}.js"), 'w', encoding='ascii') as _fh:
        _fh.write(flashcards.payload(_fd['slug'], _fd['cards'], _fd['topics']))
_sq_by_state = {}
for q in STATEQ:
    _sq_by_state.setdefault(q['st'], []).append(q)
for _code in sorted(_sq_by_state):
    _qfile(f'q-state-{_code}.js', _sq_by_state[_code])
# Small, non-personal index loaded on the homepage only when a saved attempt exists.
# It lets the continuation shortcut reject removed questions without loading question banks.
resume_routes = {}
def _resume_route(path, exam, label, state='', section=None):
    for url in ('/' + path, '/' + path.removesuffix('.html')):
        resume_routes[url] = [exam, label, state] + ([section] if section else [])
for d in LIVE_SECURITIES:
    for pg, k in securities_pages(d):
        _resume_route(pg, d['slug'], d['name'] + (' / ' + d['functions'][k]['name'] if k else ' practice test'),
                      section=k if d.get('shared_bank') else None)
for x in EXAMS:
    _resume_route(x['page'], x['slug'], x['name'] + ' general test')
    for line, lp in x['lp'].items():
        _resume_route(lp['page'], x['slug'], lp['title'] + ' test')
    for s in STATES:
        if s['exam'] is x:
            _resume_route(s['page'], x['slug'], s['name'] + ' ' + x['name'] + ' practice exam', s['code'])
    for t in TOPICS:
        if t['line'] in x['lines']:
            _resume_route('topics/' + t['slug'] + '.html', x['slug'], t['line'] + ' / ' + t['sec'])
resume_ids = {q['id']: [q['x'] if q.get('st') else next(x['slug'] for x in EXAMS if q['line'] in x['lines']), len(q['c']), q.get('st', '')]
              for q in GEN + STATEQ}
if REAL_ESTATE_LIVE and RE_PAGES:  # real estate (#919): one exam key; a state page's route carries its state code
    _resume_route(RE_TEST, 'real-estate', 'Real estate national practice exam')
    for _c in RE_DONE:
        _resume_route(re_state_page(_c), 'real-estate', f"{STATE_NAMES[_c]} real estate practice exam", _c)
    resume_ids.update({q['id']: ['real-estate', len(q['c']), ''] for q in RE_NAT})
    resume_ids.update({q['id']: ['real-estate', len(q['c']), _c] for _c in RE_DONE for q in RE_ST[_c]})
for _f in REGISTRY_FIELDS:  # shared exam pages (#1132): one exam key per exam; a state page's route carries its state
    for _x in _f['exams']:
        if not (_x['live'] and _x['qs']):
            continue
        _resume_route(_x['page'], _x['slug'], _x['name'] + ' practice test')
        resume_ids.update({q['id']: [_x['slug'], len(q['c']), ''] for q in _x['qs']})
        for _c, _sq in _x['states'].items():
            _resume_route(_reg_state_page(_x, _c), _x['slug'], f"{STATE_NAMES[_c]} {_x['name']} practice exam", _c)
            resume_ids.update({q['id']: [_x['slug'], len(q['c']), _c] for q in _sq})
for d in LIVE_SECURITIES:
    for q in d['qs']:
        if d.get('shared_bank'):
            # Shared IDs may belong to multiple exams. Keep every live membership;
            # a dict comprehension would overwrite 63/65 with the last exam, 66.
            entry = resume_ids.setdefault(q['id'], [[], len(q['c']), '', {}])
            entry[0].append(d['slug'])
            entry[3][d['slug']] = q['sec']
        else:
            resume_ids[q['id']] = [d['slug'], len(q['c']), '']
# Homepage welcome back bar (issue #1135): one national passing score per exam key, where the exam has one.
RESUME_PASS = {d['slug']: round(d['passing_score']) for d in LIVE_SECURITIES if isinstance(d.get('passing_score'), (int, float))}
RESUME_PASS.update({x['slug']: round(x['facts']['passing_score']) for x in REGISTRY_EXAMS
                    if x['live'] and isinstance(x['facts']['passing_score'], (int, float))})
open(os.path.join(DIST, 'assets', 'q-resume-index.js'), 'w', encoding='ascii').write(
    'window.PTL_RESUME_INDEX=' + json.dumps({'routes': resume_routes, 'ids': resume_ids, 'states': states_js, 'pass': RESUME_PASS},
                                             ensure_ascii=True, separators=(',', ':')) + ';\n')
# #1760: thin families are noindex, so they leave sitemap-all.xml too (Search Console reads it; noindex URLs there are errors)
urls = [u for u in FILES if u != '404.html' and u not in HIDDEN_PAGES and not thin_family(u)]
# Issue #280: lastmod comes from the git history of each page's own inputs, so unchanged pages keep a
# stable date. With no usable history (shallow clone, no git) lastmod is left out; see site/lastmod.py.
LM = lastmod.LastMod(ROOT, DATA)
def page_lastmod(u):
    if not LM.ok: return None
    gen_ids = lambda lines: [q['id'] for q in GEN if q['line'] in lines]
    for t in TOPICS:
        if u == f"topics/{t['slug']}.html":
            return LM.newest([q['id'] for q in GEN if (q['line'], q['sec']) == t['key']])
    for x in EXAMS:
        scope = {x['page']: x['lines'], **{lp['page']: [l] for l, lp in x['lp'].items()}}
        if u in scope:
            return LM.newest(gen_ids(scope[u]) + [q['id'] for q in STATEQ if q['x'] == x['slug']])
    for d in LIVE_SECURITIES:
        for pg, k in securities_pages(d):
            if u == pg:
                return LM.newest([q['id'] for q in d['qs'] if k is None or q['sec'] == k])
    for s in STATES:
        if u == s['page']:
            return LM.newest(gen_ids(s['exam']['lines']) + [q['id'] for q in s['qs']], [(s['exam']['slug'], s['code'])])
    if u in ('index.html', 'exams.html', 'states.html', 'topics.html'): return LM.all_inputs()
    return LM.newest()  # about, contact, legal: templates only
sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
def sitemap_path(u):
    # "guides/index.html" -> "guides/" (the first non-root index page, issue #214)
    return '' if u == 'index.html' else u[:-len('index.html')] if u.endswith('/index.html') else u[:-5]
# Issue #1760 (phase 1): Google keeps a shrinking share of what we submit (79 indexed of 291 known, Dec 13), so
# sitemap.xml now lists only a core set: home, hubs, practice tests, the main state practice pages, non-state
# guides and the main cheat sheets. The pages below stay live, linked and indexable; they are only left out of
# Google's sitemap. sitemap-all.xml keeps every published page for IndexNow and Bing (ChatGPT search uses Bing)
# and for the launch-gate tests. Move a family back by deleting its rule here.
SITEMAP_UTILITY = {'privacy.html', 'terms.html', 'disclaimer.html', 'contact.html', 'progress.html', 'nclex-corrections.html', 'topics.html'}
SITEMAP_DEFER = [
    ('legal and utility pages', lambda u: u in SITEMAP_UTILITY),
    ('topic pages', lambda u: u.startswith('topics/')),
    ('flashcard decks', lambda u: u.startswith('flashcards/')),
    ('glossaries', lambda u: u.startswith('glossary/')),
    ('topic cheat sheets', lambda u: u.startswith('cheat-sheets/') and u != 'cheat-sheets/index.html'
                                     and u[len('cheat-sheets/'):-5] + '-practice-test.html' not in FILES),
    ('state requirements pages', lambda u: u.startswith('states/') and u.endswith('-requirements.html')),
    ('career path pages', lambda u: u.startswith('paths/')),
]
def sitemap_family(u):
    return next((name for name, rule in SITEMAP_DEFER if rule(u)), None)
core_urls = [u for u in urls if sitemap_family(u) is None]
_noindexed = [u for u in core_urls if '<meta name="robots" content="noindex' in FILES[u]]
if _noindexed:
    sys.exit(f'sitemap.xml would list noindex pages: {_noindexed[:5]}')
def sitemap_xml(pages):
    out = sm
    for u in pages:
        lm = page_lastmod(u)
        out += f'  <url><loc>{SITE}/{sitemap_path(u)}</loc>{f"<lastmod>{lm.isoformat()}</lastmod>" if lm else ""}</url>\n'
    return out + '</urlset>\n'
open(os.path.join(DIST, 'sitemap.xml'), 'w').write(sitemap_xml(core_urls))
open(os.path.join(DIST, 'sitemap-all.xml'), 'w').write(sitemap_xml(urls))
_deferred = {}
for u in urls:
    if sitemap_family(u): _deferred[sitemap_family(u)] = _deferred.get(sitemap_family(u), 0) + 1
print(f'sitemap.xml: {len(core_urls)} core URLs; sitemap-all.xml: {len(urls)} (left out of sitemap.xml: '
      + ', '.join(f'{n} {k}' for k, n in _deferred.items()) + ')')
open(os.path.join(DIST, '_routes.json'), 'w').write('{"version": 1, "include": ["/api/*"], "exclude": []}\n')
open(os.path.join(DIST, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')
open(os.path.join(DIST, '_redirects'), 'w').write(f'{OLD_RETAKE_URL} /{RETAKE_PAGE[:-5]} 301\n{OLD_RETAKE_URL}.html /{RETAKE_PAGE[:-5]} 301\n'
    + ''.join(f'{o} /guides/series-63-vs-series-65-vs-series-66 301\n' for o in ('/series-66-or-63-and-65', '/series-66-or-63-and-65.html',  # #1760
                                                     '/guides/series-65-vs-series-66', '/guides/series-65-vs-series-66.html'))
    # #1760: state licensing guides (and their PDFs) merged into the state pages
    + ''.join(f'{o} /{g["page"][:-5]}#licensing 301\n' for g in LIC_STATES for sl in [slugify(g['name'])]
              for o in (f'/guides/how-to-get-licensed-in-{sl}', f'/guides/how-to-get-licensed-in-{sl}.html',
                        f'/assets/guides/how-to-get-licensed-in-{sl}.pdf')))  # #1052: old insurance-only URL (guide PDFs link it)
open(os.path.join(DIST, 'ads.txt'), 'w').write(f'google.com, {ADSENSE_CLIENT.replace("ca-", "")}, DIRECT, f08c47fec0942fa0\n')
# IndexNow (#1742): Bing, Yandex and the other IndexNow engines fetch this file to confirm the key
# that scripts/indexnow.py submits with. The key is public by design (it only proves site ownership).
INDEXNOW_KEY = '10532570fb0ebe7e0726e7dfa843b33f'
open(os.path.join(DIST, f'{INDEXNOW_KEY}.txt'), 'w').write(INDEXNOW_KEY + '\n')
# CSP: Google's published lists for AdSense and GA4 (issue #277). Everything not listed stays blocked.
# EEA/UK consent banner (issue #843): Google's Privacy & messaging CMP is injected by the AdSense
# loader and loads its script, data and frames from fundingchoicesmessages.google.com. Without it the
# banner is blocked, and Google then serves no ads at all to EEA/UK visitors.
# Cloudflare Web Analytics: Pages auto-injects its beacon from static.cloudflareinsights.com and it
# posts to cloudflareinsights.com. Without both, the dashboard recorded nothing after Oct 21, 2026.
CSP_DIRECTIVES = [
    ("default-src", "'self'"),
    ("script-src", "'self' 'unsafe-inline' https://pagead2.googlesyndication.com https://partner.googleadservices.com "
                   "https://tpc.googlesyndication.com https://adservice.google.com https://www.google.com "
                   "https://*.adtrafficquality.google https://www.googletagmanager.com "
                   "https://static.cloudflareinsights.com https://*.posthog.com https://cdn.rollbar.com https://fundingchoicesmessages.google.com"),
    # Issue #1512: the consent message loads its fonts and icons from Google Fonts.
    ("style-src", "'self' 'unsafe-inline' https://fonts.googleapis.com"),
    ("img-src", "'self' data: https:"),
    ("font-src", "'self' https://fonts.gstatic.com"),
    ("connect-src", "'self' https://api.buttondown.com https://www.google-analytics.com "
                    "https://*.google-analytics.com https://analytics.google.com https://*.analytics.google.com "
                    "https://stats.g.doubleclick.net https://*.g.doubleclick.net https://www.googletagmanager.com "
                    "https://pagead2.googlesyndication.com https://*.adtrafficquality.google https://www.google.com "
                    "https://cloudflareinsights.com https://*.posthog.com https://api.rollbar.com https://fundingchoicesmessages.google.com"),
    # PostHog session replay (off for now) loads its recorder in a worker; allow it
    # so turning replay on later does not need another CSP change.
    ("worker-src", "'self' blob: data:"),
    ("frame-src", "https://googleads.g.doubleclick.net https://tpc.googlesyndication.com "
                  "https://*.adtrafficquality.google https://www.google.com https://www.googletagmanager.com https://fundingchoicesmessages.google.com"),
    ("base-uri", "'self'"),
    ("form-action", "'self'"),
    ("object-src", "'none'"),
    ("frame-ancestors", "'none'"),
    ("upgrade-insecure-requests", ""),
]
# Issue #967: every /assets file gets a content version (?v=<hash>) in every URL that names it, so
# /assets can be cached for a year as immutable. Runs after all pages and assets are written.
ASSET_VERSIONS = asset_version.version_assets(DIST)
def _av(n):
    return f"/assets/{n}?v={ASSET_VERSIONS[n]}"
# Early Hints (on in Cloudflare): Pages sends these Link headers early for pages. Fonts need crossorigin,
# so Pages would not generate them from the HTML preload tags; listing them here covers both. The two
# fonts are the ones FONTS preloads in every page head.
EARLY_HINTS = ", ".join([f"<{_av('site.css')}>; rel=preload; as=style"] +
                        [f"<{_av('fonts/' + f)}>; rel=preload; as=font; type=\"font/woff2\"; crossorigin"
                         for f in ('lexend-400.woff2', 'bricolage-grotesque-800.woff2')])
headers_content = (
    "/*\n"
    "  Strict-Transport-Security: max-age=31536000; includeSubDomains; preload\n"
    "  X-Content-Type-Options: nosniff\n"
    "  X-Frame-Options: DENY\n"
    "  Referrer-Policy: strict-origin-when-cross-origin\n"
    "  Permissions-Policy: geolocation=(), microphone=(), camera=()\n"
    "  Cross-Origin-Opener-Policy: same-origin\n"
    "  Content-Security-Policy: " + "; ".join(f"{k} {v}".strip() for k, v in CSP_DIRECTIVES) + ";\n"
    "  Link: " + EARLY_HINTS + "\n"
    # Versioned assets: a year, immutable (a new version is a new URL). Pages are not matched here and keep
    # Cloudflare's default revalidation. Share images and guide PDFs are linked by plain URL from outside,
    # so they are not versioned and get a day instead.
    "\n/assets/*\n"
    "  ! Link\n"
    "  Cache-Control: public, max-age=31536000, immutable\n"
    + "".join(f"\n{path}\n  ! Cache-Control\n  Cache-Control: public, max-age=86400\n"
              for path in ('/assets/og/*', '/assets/og-image.png', '/assets/guides/*', '/assets/sheets/*')) +
    # #1750: sheet PDFs and pin images stay out of search results, so the HTML sheet is the page that ranks.
    ("\n/assets/sheets/*\n  X-Robots-Tag: noindex\n" if SHEET_PDF_FILES else '') +
    "\n/sw.js\n"
    "  Cache-Control: no-cache\n"
    "\n/site.webmanifest\n"
    "  Content-Type: application/manifest+json\n"
)
open(os.path.join(DIST, '_headers'), 'w').write(headers_content)

print(f'Built {len(FILES)} pages')
line_counts = ', '.join(f"{l} {sum(q['line'] == l for q in GEN)}" for l in LINES)
print(f'State applicability reviewed: {sum(bool(q["lines"]) for q in STATEQ)}/{len(STATEQ)}; unclassified state questions are combined-exam only')
for prefix, family in {x['prefix']: x['lines'] for x in EXAM_DEFS}.items():
    groups = [g for g in applicability_coverage(APPLICABILITY, STATE_ROWS, {x['prefix']: x['lines'] for x in EXAM_DEFS}) if g['family'] == prefix]
    missing = sum(len(g['unclassified']) for g in groups)
    lines = ', '.join(f'{line}: {sum(g["lines"][line] > 0 for g in groups)}/{len(groups)} states' for line in family)
    print(f'  {prefix} single-line coverage: {lines}; {missing} live questions await review. Details: python3 scripts/applicability_report.py --exam {prefix} --unclassified')
print(f'General questions: {N_GEN} ({line_counts})')
print(f'Sitemap lastmod: ' + ('per page from git history' if LM.ok else f'left out ({LM.reason})'))
print(f'State questions live: {N_STATE} across {len(states_js)} states; hidden as unverified: {HIDDEN}')
print(f'Skipped files: {SKIPPED or "none"}')
print(f'State licensing facts: {len(FACTS)} states; hidden as unverified: {HIDDEN_FACTS or "none"}')
