## 2026-10-21 - Protocol Sanitization for Client-Side HTML Links

**Vulnerability:** Sourced citation links (`q.url`) rendered into DOM `innerHTML` relied only on HTML entity escaping (`esc()`), which allowed `javascript:` URI schemes to bypass escaping and trigger DOM XSS when clicked.
**Learning:** `esc()` escapes `<`, `>`, `"`, and `&`, but does not validate URL schemes in `href` attributes.
**Prevention:** Always validate external URL schemes with `safeUrl()` (`/^https?:\/\//i`) before interpolating into `href` attributes or rendering links.

## 2026-10-24 - Backslash Protocol-Relative URL Bypass in safeHref

**Vulnerability:** `safeHref()` used regex `/^(\/(?!\/)|(?:\.\.\/)+|(?:\.\/)+|https?:\/\/|#)/i` to ensure internal paths began with `/` but not `//`. Browsers and URL parsers normalize `/\` and `/\` to `//`, treating `/\evil.com` as a protocol-relative external URL. This enabled open redirect and external navigation when assigning to `location.href` or rendering link anchors.
**Learning:** Negative lookahead `(?!\/)` prevents double slashes `//` but fails to account for backslashes `\` that modern browsers normalize into slashes when resolving relative paths and network requests.
**Prevention:** Use negative lookahead `(?![\\\/])` when validating path-relative URLs (`/^(\/(?![\\\/])|...)/i`) to ensure both forward slash and backslash protocol-relative variations are blocked.

## 2026-10-24 - Insecure Origin Protocol Handling in API Functions

**Vulnerability:** `allowedOrigin` in Cloudflare Functions permitted `http:` schemes universally on matching hostnames, allowing insecure unencrypted origins (`http://passthelicense.com` or `http://*.passthelicense.pages.dev`) to execute cross-origin requests against D1 API endpoints.
**Learning:** Origin checks that only validate hostnames while allowing `http:` permit downgrade attacks or compromised insecure network contexts to make authenticated or state-altering requests.
**Prevention:** Disallow plaintext `http:` schemes on production domains in origin validation, permitting `http:` only for local development (`localhost` and `127.0.0.1`).

## 2026-11-02 - Origin Port Validation and CSP form-action Directives

**Vulnerability:** `allowedOrigin` in Cloudflare Functions checked `u.hostname` and `u.protocol` but omitted port validation (`u.port`), allowing cross-origin requests originating from non-standard ports on matching hostnames (e.g. `https://passthelicense.com:8443`). Concurrently, the Content-Security-Policy lacked a `form-action` directive, which does not fall back to `default-src` in CSP Level 3, leaving forms susceptible to destination hijacking.
**Learning:** Checking URL hostname without verifying `u.port` allows origin bypasses if a malicious process or proxy listens on an alternate port on the same domain. Additionally, `form-action` and `frame-ancestors` do not inherit fallback protections from `default-src` and must be explicitly declared.
**Prevention:** Always verify `u.port` is empty or matches standard scheme ports (`443` for HTTPS) during origin validation, and explicitly include `form-action 'self'` in Content-Security-Policy configurations.
