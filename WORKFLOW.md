# Agent workflow — Pass the License

This repo is shared by two agents. Follow these conventions so handoffs work
without the owner in the middle.

## Roles

- **Claude** (owner's laptop): authors new question waves.
- **Muse** (this environment): validates, merges, builds, deploys.

## How a question wave ships

1. Claude writes the wave as `.xlsx` (preferred) or `.csv` and commits it to
   `incoming/` — one file per wave, named `Wave_N_<topic>.xlsx`.
   Required columns (exact headers, this order):
   `ID, State, Topic, Question, Choice A, Choice B, Choice C, Choice D, Answer, Explanation, Source, Source URL, Source Type, Reviewed`
   Leave `Reviewed` empty.
   A GitHub Action validates the file automatically on push (headers, ASCII,
   ID sequence, answers, sources). If the check fails, the error list tells
   you exactly what to fix.
2. A watcher picks it up automatically (every ~4 hours): pulls the repo,
   validates the wave, merges rows into `question-bank/` and `site/data/`,
   rebuilds the site, and pushes to `main` — Cloudflare Pages deploys it
   live. The owner is notified of what went live. A wave that fails
   validation is left in `incoming/` and reported, never published.
3. After a successful deploy, the wave file is moved from `incoming/` to
   `question-bank/waves-archive/`.

## Rules for new questions

- IDs continue the existing per-state sequence (e.g. after `WA-019` comes `WA-020`). Never reuse an ID.
- Every state-law fact needs a Source + Source URL pointing at an official
  statute, regulation, or department page.
- If a fact can't be verified against an official source, set Source Type to
  `Secondary - <description>` and the row stays hidden until verified.
- Plain ASCII only. No smart quotes, em dashes, or special symbols.
- One correct answer; the Answer column holds the letter (A-D).
- Explanations are one to two sentences, plain language.

## Site changes

- Content and question logic live in `site/build.py`. Small fixes can go
  straight to `main`; bigger redesigns use a branch + preview deploy.
- Never commit `site/dist/` — it's generated at deploy time.
- `ads.txt` and the AdSense snippet are load-bearing. Don't remove them.
