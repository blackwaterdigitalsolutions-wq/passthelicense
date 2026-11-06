// POST /api/feedback  {rating: "good" | "needs work" | "question report", note, page, score, question_id, website}
// Saves test feedback to the D1 database bound as DB (issue #91). No email app, no account.

const LIMIT_PER_HOUR = 20;
const MAX_BODY = 16384; // 16 KB payload limit prevents memory exhaustion DoS
const RATINGS = ["good", "needs work", "question report"];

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

// Strip null bytes and non-printable control chars from note (preserve newlines/tabs).
function cleanNote(n) {
  return String(n || "").replace(/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/g, "").trim();
}

function allowedOrigin(request) {
  const origin = request.headers.get("Origin");
  if (!origin) return true;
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
  if (body && body.website) return reply(200, { ok: true });

  const rating = String((body && body.rating) || "").toLowerCase();
  if (!RATINGS.includes(rating)) return reply(400, { ok: false, error: "bad_rating" });
  let note = cleanNote(body && body.note).slice(0, 1000);
  const page = cleanPage(body && body.page);
  if (rating === "question report") {
    const id = String((body && body.question_id) || "").trim();
    if (!/^[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*-[0-9]{1,5}$/.test(id) || id.length > 32 || !note)
      return reply(400, { ok: false, error: "bad_report" });
    // The existing feedback.note column carries the stable ID and text together.
    note = "Question ID: " + id + "\n" + note.slice(0, 900);
  }
  let score = parseInt(body && body.score, 10);
  if (!(score >= 0 && score <= 100) || rating === "question report") score = null;

  try {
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
  } catch (e) {
    if (dbNotReady(e)) return reply(503, { ok: false, error: "db_not_ready" });
    return reply(500, { ok: false, error: "server_error" });
  }
  return reply(200, { ok: true });
}

export async function onRequest() {
  return reply(405, { ok: false, error: "method_not_allowed" });
}
