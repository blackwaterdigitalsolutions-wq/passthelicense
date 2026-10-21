# Issue #241: saved attempt discovery and storage feedback

The homepage shows the most recently saved valid unfinished attempt, including its exam/page and answered count. It links to the original quiz page, where the existing same-page Resume action still loads the saved state questions on demand. The homepage loads a small generated ID/choice-count index only when saved keys exist; it does not download question banks. Invalid, expired, removed-question, or unavailable-route attempts do not receive a shortcut. Per-page attempts remain separate.

The quiz now checks whether a write can be read back. If storage fails, a visible live warning explains that leaving or refreshing may lose the attempt. The leave dialog says the same thing, and Save and leave stays open when saving fails. Answering and scoring continue.

Phone captures:

- [Homepage continuation](continue-phone.png)
- [Storage failure and leave dialog](storage-failure-phone.png)

Verification: `python3 site/build.py` (118 pages); `node scripts/test_saved_discovery_browser.cjs` with local Chromium; existing setup, applicability, accessibility, history, and results-copy checks. The browser check covers state-page save through homepage and resume, multiple per-page saves, newest valid selection, removed/expired question entries, discard, finish, denied storage, and scoring after failure.

No new personal data or storage key was introduced. Saved attempt data stays on the device. The homepage hierarchy issue #243 can adjust placement separately.
