# Pass the License -- notes for Claude

Read `WORKFLOW.md` before doing anything. It is the shared process with Muse
(the other agent on this repo) and Trevor (the owner). `README.md` covers the
layout and content rules.

Short version:

- `main` is the source of truth. Google Drive and the claude.ai Project are
  copies and notes only.
- Check GitHub Issues first. Pick up issues labeled `claude`, comment when
  you start and finish, and link pull requests with `Closes #N`.
- Question waves go in as a pull request on a `wave-N-<states>` branch that
  adds one file, `incoming/Wave_N_<states>.csv`. Never commit waves straight
  to `main` and never merge wave pull requests yourself.
- Keep at most two wave pull requests open at once.
- Before opening a pull request, run locally:
  `python3 scripts/validate_wave.py` and `python3 scripts/check_duplicates.py`
- Plain ASCII only. Every state-law fact needs an official Source URL. If it
  can't be verified, set Source Type to `Secondary - <description>`.
- Site code (`site/build.py`, `site/src/`) belongs to Muse. Open an issue
  labeled `muse` instead of editing it, unless Trevor asks you to.
- Never commit `site/dist/`. Don't remove `ads.txt` or the AdSense snippet.
