## 2026-10-21 - Protocol Sanitization for Client-Side HTML Links

**Vulnerability:** Sourced citation links (`q.url`) rendered into DOM `innerHTML` relied only on HTML entity escaping (`esc()`), which allowed `javascript:` URI schemes to bypass escaping and trigger DOM XSS when clicked.
**Learning:** `esc()` escapes `<`, `>`, `"`, and `&`, but does not validate URL schemes in `href` attributes.
**Prevention:** Always validate external URL schemes with `safeUrl()` (`/^https?:\/\//i`) before interpolating into `href` attributes or rendering links.
