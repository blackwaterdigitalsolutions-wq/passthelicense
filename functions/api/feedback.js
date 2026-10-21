// POST /api/feedback  {rating: "good" | "needs work", note, page, score, website}
// Saves test feedback to the D1 database bound as DB (issue #91). No email app, no account.

const SCHEMA = [
  "CREATE TABLE IF NOT EXISTS feedback (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')), page TEXT, rating TEXT NOT NULL, score INTEGER, note TEXT)",
  "CREATE TABLE IF NOT EXISTS hits (ip_hash TEXT NOT NULL, kind TEXT NOT NULL, at INTEGER NOT NULL)",
  "CREATE INDEX IF NOT EXISTS hits_lookup ON hits (ip_hash, kind, at)",
];
const LIMIT_PER_HOUR = 20;
const RATINGS = ["good", "needs work"];

function reply(status, body) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "Content-Type": "application/json",
      "Cache-Control": "no-store",
      "X-Content-Type-Options": "nosniff",
      "X-Frame-Options": "DENY",
      "Referrer-Policy": "strict-origin-when-cross-origin",
      "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
      "Cross-Origin-Opener-Policy": "same-origin",
      "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    },
  });
}

function allowedOrigin(request) {
  const origin = request.headers.get("Origin");
  if (!origin) return true;
  try {
    const host = new URL(origin).hostname;
    return host === "passthelicense.com" || host === "www.passthelicense.com" ||
      host.endsWith(".passthelicense.pages.dev") || host === "passthelicense.pages.dev" ||
      host === "localhost" || host === "127.0.0.1";
  } catch (e) { return false; }
}

async function ipHash(request) {
  const ip = request.headers.get("CF-Connecting-IP") || "unknown";
  const day = new Date().toISOString().slice(0, 10);
  const data = new TextEncoder().encode(ip + "|" + day + "|ptl");
  const buf = await crypto.subtle.digest("SHA-256", data);
  return [...new Uint8Array(buf)].slice(0, 12).map(b => b.toString(16).padStart(2, "0")).join("");
}

export async function onRequestPost({ request, env }) {
  if (!env.DB) return reply(503, { ok: false, error: "not_configured" });
  if (!allowedOrigin(request)) return reply(403, { ok: false, error: "forbidden" });

  let body;
  try { body = await request.json(); } catch (e) { return reply(400, { ok: false, error: "bad_request" }); }
  if (body && body.website) return reply(200, { ok: true });

  const rating = String((body && body.rating) || "").toLowerCase();
  if (!RATINGS.includes(rating)) return reply(400, { ok: false, error: "bad_rating" });
  const note = String((body && body.note) || "").trim().slice(0, 1000);
  const page = String((body && body.page) || "").slice(0, 200);
  let score = parseInt(body && body.score, 10);
  if (!(score >= 0 && score <= 100)) score = null;

  await env.DB.batch(SCHEMA.map(s => env.DB.prepare(s)));
  const now = Math.floor(Date.now() / 1000);
  const hash = await ipHash(request);
  await env.DB.prepare("DELETE FROM hits WHERE at < ?").bind(now - 86400).run();
  const recent = await env.DB.prepare("SELECT COUNT(*) AS n FROM hits WHERE ip_hash = ? AND kind = 'feedback' AND at > ?")
    .bind(hash, now - 3600).first();
  if (recent && recent.n >= LIMIT_PER_HOUR) return reply(429, { ok: false, error: "slow_down" });

  await env.DB.batch([
    env.DB.prepare("INSERT INTO hits (ip_hash, kind, at) VALUES (?, 'feedback', ?)").bind(hash, now),
    env.DB.prepare("INSERT INTO feedback (page, rating, score, note) VALUES (?, ?, ?, ?)").bind(page, rating, score, note),
  ]);
  return reply(200, { ok: true });
}

export async function onRequest() {
  return reply(405, { ok: false, error: "method_not_allowed" });
}
