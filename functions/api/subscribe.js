// POST /api/subscribe  {email, page, website}
// Saves an email address to the D1 database bound as DB (issue #91).
// "website" is a hidden honeypot field: real people leave it empty, bots fill it.

const LIMIT_PER_HOUR = 5;
const MAX_BODY = 16384; // 16 KB payload limit prevents memory exhaustion DoS
// Disallow whitespace, quotes/delimiters, ASCII control chars, and null bytes to prevent injection down the line.
const EMAIL_RE = /^[^\s@<>,;"\x00-\x1F\x7F]+@[^\s@<>,;"\x00-\x1F\x7F]+\.[A-Za-z]{2,}$/;

function reply(status, body) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "Content-Type": "application/json",
      "Cache-Control": "no-store",
      "Strict-Transport-Security": "max-age=31536000; includeSubDomains; preload",
      "X-Content-Type-Options": "nosniff",
      "X-Frame-Options": "DENY",
      "Referrer-Policy": "strict-origin-when-cross-origin",
      "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
      "Cross-Origin-Opener-Policy": "same-origin",
      "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    },
  });
}

// Tables come from db/schema.sql (applied once to the production D1). If they are
// missing, answer 503 with a clear error instead of re-creating them on every request.
function dbNotReady(e) {
  return /no such table/i.test(String((e && e.message) || e));
}

// Strip control characters and newlines from page to prevent log/CRLF injection.
function cleanPage(p) {
  return String(p || "").replace(/[\x00-\x1F\x7F]/g, " ").trim().slice(0, 200);
}

function allowedOrigin(request) {
  const origin = request.headers.get("Origin");
  if (!origin) return true; // some privacy tools strip it; the other checks still apply
  try {
    const u = new URL(origin);
    const host = u.hostname;
    if (host === "localhost" || host === "127.0.0.1") {
      return u.protocol === "http:" || u.protocol === "https:";
    }
    if (u.protocol !== "https:" || (u.port && u.port !== "443")) return false;
    return host === "passthelicense.com" || host === "www.passthelicense.com" ||
      host === "passthelicense.pages.dev" || /^[a-z0-9-]+\.passthelicense\.pages\.dev$/i.test(host);
  } catch (e) { return false; }
}

async function ipHash(request) {
  // One-way hash of IP + today's date. The raw IP is never stored, and the hash changes daily.
  const ip = request.headers.get("CF-Connecting-IP") || "unknown";
  const day = new Date().toISOString().slice(0, 10);
  const data = new TextEncoder().encode(ip + "|" + day + "|ptl");
  const buf = await crypto.subtle.digest("SHA-256", data);
  return [...new Uint8Array(buf)].slice(0, 12).map(b => b.toString(16).padStart(2, "0")).join("");
}

export async function onRequestPost({ request, env }) {
  if (!env.DB) return reply(503, { ok: false, error: "not_configured" });
  if (!allowedOrigin(request)) return reply(403, { ok: false, error: "forbidden" });

  // Require explicit JSON content type to block cross-origin simple form submissions (CSRF defense-in-depth).
  const contentType = request.headers.get("Content-Type") || "";
  if (!/^application\/json\b/i.test(contentType)) return reply(415, { ok: false, error: "unsupported_media_type" });

  const contentLength = parseInt(request.headers.get("Content-Length"), 10);
  if (contentLength > MAX_BODY) return reply(413, { ok: false, error: "payload_too_large" });

  const text = await request.text();
  if (text.length > MAX_BODY) return reply(413, { ok: false, error: "payload_too_large" });

  let body;
  try { body = JSON.parse(text); } catch (e) { return reply(400, { ok: false, error: "bad_request" }); }
  if (body && body.website) return reply(200, { ok: true }); // honeypot: pretend it worked

  const email = String((body && body.email) || "").trim().toLowerCase();
  if (email.length > 120 || !EMAIL_RE.test(email)) return reply(400, { ok: false, error: "invalid_email" });
  const page = cleanPage(body && body.page);

  try {
    const now = Math.floor(Date.now() / 1000);
    const hash = await ipHash(request);
    await env.DB.prepare("DELETE FROM hits WHERE at < ?").bind(now - 86400).run();
    const recent = await env.DB.prepare("SELECT COUNT(*) AS n FROM hits WHERE ip_hash = ? AND kind = 'subscribe' AND at > ?")
      .bind(hash, now - 3600).first();
    if (recent && recent.n >= LIMIT_PER_HOUR) return reply(429, { ok: false, error: "slow_down" });

    await env.DB.batch([
      env.DB.prepare("INSERT INTO hits (ip_hash, kind, at) VALUES (?, 'subscribe', ?)").bind(hash, now),
      // Signing up again with the same address re-activates it instead of making a duplicate.
      env.DB.prepare("INSERT INTO subscribers (email, source_page) VALUES (?, ?) ON CONFLICT(email) DO UPDATE SET status = 'active'")
        .bind(email, page),
    ]);
  } catch (e) {
    if (dbNotReady(e)) return reply(503, { ok: false, error: "db_not_ready" });
    return reply(500, { ok: false, error: "server_error" });
  }

  // Sync the signup to the Buttondown newsletter (issue #91, #352). D1 stays the
  // source of truth: a Buttondown problem never loses the signup. The outcome is
  // recorded on the subscribers row (sync_status: synced / pending / failed) so a
  // failed or skipped enrollment can be found and recovered later.
  // Buttondown defaults to double opt-in, so a successful enrollment sends the
  // visitor a confirmation email and the address is not active until they click it.
  const sync = await syncToButtondown(env, request, email);
  await recordSync(env, email, sync);

  return reply(200, { ok: true, sync: sync.status === "synced" ? "confirm" : "saved" });
}

// Pure outcome mapping, kept separate so it can be tested with a mocked fetch.
// 201 created and "already subscribed" both count as synced; 401/403 and other
// 4xx are failed (a person has to fix the key or the address); 429, 5xx and
// timeouts are pending (transient) and get one quick retry first.
export async function syncToButtondown(env, request, email) {
  if (!env.BUTTONDOWN_API_KEY) return { status: "pending", error: "no_api_key" };
  // Pass the subscriber's IP so Buttondown's firewall can validate the signup
  // (their docs recommend it for server-created subscribers). It is sent to
  // Buttondown only and never stored in D1; see the privacy policy.
  const ip = request.headers.get("CF-Connecting-IP");
  const bdBody = { email_address: email };
  if (ip) bdBody.ip_address = ip;
  let last = "unknown";
  for (let attempt = 0; attempt < 2; attempt++) {
    if (attempt) await new Promise(r => setTimeout(r, 300));
    try {
      const res = await fetch("https://api.buttondown.com/v1/subscribers", {
        method: "POST",
        headers: {
          "Authorization": "Token " + env.BUTTONDOWN_API_KEY,
          "Content-Type": "application/json",
        },
        body: JSON.stringify(bdBody),
        signal: AbortSignal.timeout(5000),
      });
      if (res.status === 201 || res.status === 200) return { status: "synced", error: null };
      let text = "";
      try { text = await res.text(); } catch (e) { /* ignore */ }
      if ((res.status === 400 || res.status === 409) && /already|exist|subscribed/i.test(text)) {
        return { status: "synced", error: null }; // duplicate: they are already on the list
      }
      if (res.status === 429 || res.status >= 500) { last = "http_" + res.status; continue; }
      return { status: "failed", error: "http_" + res.status }; // 400 other, 401, 403, 404...
    } catch (e) {
      last = e && e.name === "TimeoutError" ? "timeout" : "network";
    }
  }
  return { status: "pending", error: last };
}

async function recordSync(env, email, sync) {
  try {
    await env.DB.prepare(
      "UPDATE subscribers SET sync_status = ?, sync_error = ?, sync_attempts = COALESCE(sync_attempts, 0) + 1, " +
      "synced_at = CASE WHEN ? = 'synced' THEN strftime('%Y-%m-%dT%H:%M:%SZ','now') ELSE synced_at END WHERE email = ?"
    ).bind(sync.status, sync.error, sync.status, email).run();
  } catch (e) {
    // Columns missing (migration not applied yet): the signup is still saved.
  }
}


export async function onRequest() {
  return reply(405, { ok: false, error: "method_not_allowed" });
}
