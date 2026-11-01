## 2026-10-21 - Protocol Sanitization for Client-Side HTML Links

**Vulnerability:** Sourced citation links (`q.url`) rendered into DOM `innerHTML` relied only on HTML entity escaping (`esc()`), which allowed `javascript:` URI schemes to bypass escaping and trigger DOM XSS when clicked.
**Learning:** `esc()` escapes `<`, `>`, `"`, and `&`, but does not validate URL schemes in `href` attributes.
**Prevention:** Always validate external URL schemes with `safeUrl()` (`/^https?:\/\//i`) before interpolating into `href` attributes or rendering links.

## 2026-10-24 - Backslash Protocol-Relative URL Bypass in safeHref

**Vulnerability:** `safeHref()` used regex `/^(\/(?!\/)|(?:\.\.\/)+|(?:\.\/)+|https?:\/\/|#)/i` to ensure internal paths began with `/` but not `//`. Browsers and URL parsers normalize `/\` and `/\` to `//`, treating `/\evil.com` as a protocol-relative external URL. This enabled open redirect and external navigation when assigning to `location.href` or rendering link anchors.
**Learning:** Negative lookahead `(?!\/)` prevents double slashes `//` but fails to account for backslashes `\` that modern browsers normalize into slashes when resolving relative paths and network requests.
**Prevention:** Use negative lookahead `(?![\\\/])` when validating path-relative URLs (`/^(\/(?![\\\/])|...)/i`) to ensure both forward slash and backslash protocol-relative variations are blocked.
