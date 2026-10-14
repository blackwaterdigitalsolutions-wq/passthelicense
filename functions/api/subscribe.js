// POST /api/subscribe  {email, page, website}
// Saves an email address to the D1 database bound as DB (issue #91).
// "website" is a hidden honeypot field: real people leave it empty, bots fill it.

const SCHEMA = [
  "CREATE TABLE IF NOT EXISTS subscribers (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL UNIQUE COLLATE NOCASE, source_page TEXT, created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')), status TEXT NOT NULL DEFAULT 'active')",
  "CREATE TABLE IF NOT EXISTS hits (ip_hash TEXT NOT NULL, kind TEXT NOT NULL, at INTEGER NOT NULL)",
  "CREATE INDEX IF NOT EXISTS hits_lookup ON hits (ip_hash, kind, at)",
];
const LIMIT_PER_HOUR = 5;
const EMAIL_RE = /^[^\s@<>,;"]+@[^\s@<>,;"]+\.[A-Za-z]{2,}$/;

function reply(status, body) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
  });
}

function allowedOrigin(request) {
  const origin = request.headers.get("Origin");
  if (!origin) return true; // some privacy tools strip it; the other checks still apply
  try {
    const host = new URL(origin).hostname;
    return host === "passthelicense.com" || host === "www.passthelicense.com" ||
      host.endsWith(".passthelicense.pages.dev") || host === "passthelicense.pages.dev" ||
      host === "localhost" || host === "127.0.0.1";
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
  // TEMPORARY DEBUG (remove before merge): with ?debug=1, only run the
  // Buttondown call and report the result. Never includes the key.
  const debug = new URL(request.url).searchParams.get("debug") === "1";
  let body;
  try { body = await request.json(); } catch (e) { return reply(400, { ok: false, error: "bad_request" }); }
  const email = String((body && body.email) || "").trim().toLowerCase();
  if (debug) {
    if (!env.BUTTONDOWN_API_KEY) return reply(200, { ok: true, bd: { status: "no_key" } });
    try {
      const ip = request.headers.get("CF-Connecting-IP");
      const bdBody = { email_address: email };
      if (ip) bdBody.ip_address = ip; // lets Buttondown's firewall validate the signup
      const r = await fetch("https://api.buttondown.com/v1/subscribers", {
        method: "POST",
        headers: {
          "Authorization": "Token " + env.BUTTONDOWN_API_KEY,
          "Content-Type": "application/json",
          "X-Buttondown-Bypass-Firewall": "true",
        },
        body: JSON.stringify(bdBody),
      });
      const t = await r.text();
      return reply(200, { ok: true, bd: { status: r.status, body: t.slice(0, 300) } });
    } catch (e) {
      return reply(200, { ok: true, bd: { status: "fetch_failed", body: String(e).slice(0, 300) } });
    }
  }

  if (!env.DB) return reply(503, { ok: false, error: "not_configured" });
  if (!allowedOrigin(request)) return reply(403, { ok: false, error: "forbidden" });

  if (body && body.website) return reply(200, { ok: true }); // honeypot: pretend it worked

  if (email.length > 120 || !EMAIL_RE.test(email)) return reply(400, { ok: false, error: "invalid_email" });
  const page = String((body && body.page) || "").slice(0, 200);

  await env.DB.batch(SCHEMA.map(s => env.DB.prepare(s)));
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

  // Sync the signup to the Buttondown newsletter (issue #91). D1 stays the
  // source of truth: a Buttondown failure must never break the signup.
  // Buttondown defaults to double opt-in, so the subscriber gets a
  // confirmation email. Skipped entirely when the key is not configured.
  if (env.BUTTONDOWN_API_KEY) {
    try {
      await fetch("https://api.buttondown.com/v1/subscribers", {
        method: "POST",
        headers: {
          "Authorization": "Token " + env.BUTTONDOWN_API_KEY,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ email_address: email }),
      });
      // Response intentionally ignored: 201 = created, 400 = already
      // subscribed. Either way the signup itself already succeeded.
    } catch (e) { /* newsletter sync must never break signup */ }
  }

  return reply(200, { ok: true });
}

export async function onRequest() {
  return reply(405, { ok: false, error: "method_not_allowed" });
}
