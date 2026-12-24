// POST /api/responses  {attempt, exam, mode, items: [{id, p, m}]}
// Anonymous NCLEX answer data for item calibration (issue #1607). One request per finished practice exam,
// topic quiz or case study set. Stores the item ID and the points earned out of the maximum, nothing else:
// no IP address, no IP hash, no answer text. attempt_id is a random value the browser makes for that one
// attempt; it ties the items of the attempt together (calibration needs that) and nothing more.
// Also takes {exam, kind, mode, n, answered, correct} (issue #1836): one finished practice test on any other exam,
// stored in exam_attempts as counts only. No attempt number, question IDs or state, so rows cannot be tied together.
// Off unless the Pages project sets RESPONSES_ENABLED to "1" (Trevor approves, Muse deploys).

const MAX_BODY = 16384;
const MAX_ITEMS = 160;  // a 150-item practice exam plus slack
const LIMIT_PER_HOUR = 30;  // finished attempts per visitor per hour, counted on the daily-salted hash in hits
const MODES = ["sim85", "sim150", "quiz", "cases"];
const ITEM_ID = /^(RN|PN)-(?:CS-\d{3}-\d|NGN-\d{4}|\d{4})$/;

const TEST_KINDS = ["test", "topic", "state", "review"];
const TEST_MODES = ["practice", "exam"];
const MAX_QUESTIONS = 2000;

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

function dbNotReady(e) {
  return /no such table/i.test(String((e && e.message) || e));
}

function allowedOrigin(request) {
  const origin = request.headers.get("Origin");
  if (!origin) return true;
  try {
    const u = new URL(origin);
    const host = u.hostname;
    if (host === "localhost" || host === "127.0.0.1") return u.protocol === "http:" || u.protocol === "https:";
    if (u.protocol !== "https:" || (u.port && u.port !== "443")) return false;
    return host === "passthelicense.com" || host === "www.passthelicense.com" ||
      host === "passthelicense.pages.dev" || /^[a-z0-9-]+\.passthelicense\.pages\.dev$/i.test(host);
  } catch (e) { return false; }
}

// Same daily-salted hash the feedback form uses; it lives only in the hits table and is cleared after a day.
async function ipHash(request) {
  const ip = request.headers.get("CF-Connecting-IP") || "unknown";
  const day = new Date().toISOString().slice(0, 10);
  const data = new TextEncoder().encode(ip + "|" + day + "|ptl");
  const buf = await crypto.subtle.digest("SHA-256", data);
  return [...new Uint8Array(buf)].slice(0, 12).map(b => b.toString(16).padStart(2, "0")).join("");
}

// Returns the cleaned rows, or null if anything in the body is off (the whole attempt is then refused).
function cleanAttempt(body) {
  if (!body || typeof body !== "object") return null;
  const attempt = String(body.attempt || "");
  const exam = String(body.exam || "");
  const mode = String(body.mode || "");
  if (!/^[0-9a-f]{32}$/.test(attempt) || (exam !== "RN" && exam !== "PN") || !MODES.includes(mode)) return null;
  const items = body.items;
  if (!Array.isArray(items) || items.length < 1 || items.length > MAX_ITEMS) return null;
  const seen = new Set();
  const rows = [];
  for (const it of items) {
    if (!it || typeof it !== "object") return null;
    const id = String(it.id || "");
    const p = it.p, m = it.m;
    if (!ITEM_ID.test(id) || id.slice(0, 2) !== exam || seen.has(id)) return null;
    if (!Number.isInteger(p) || !Number.isInteger(m) || m < 1 || m > 50 || p < 0 || p > m) return null;
    seen.add(id);
    rows.push([attempt, exam, mode, id, p, m]);
  }
  return rows;
}

// One finished practice test as counts, or null if anything is off. NCLEX is refused: it is counted from its items.
function cleanTest(body) {
  const exam = String(body.exam || ""), mode = String(body.mode || ""), kind = String(body.kind || "");
  if (!/^[a-z][a-z0-9-]{1,39}$/.test(exam) || exam.startsWith("nclex") || !TEST_MODES.includes(mode) || !TEST_KINDS.includes(kind)) return null;
  const { n, answered, correct } = body;
  if (![n, answered, correct].every(Number.isInteger)) return null;
  if (n < 1 || n > MAX_QUESTIONS || answered < 1 || answered > n || correct < 0 || correct > answered) return null;
  return [exam, mode, kind, n, answered, correct];
}

export async function onRequestPost({ request, env }) {
  if (!env || env.RESPONSES_ENABLED !== "1") return reply(503, { ok: false, error: "collection_off" });
  if (!env.DB) return reply(503, { ok: false, error: "not_configured" });
  if (!allowedOrigin(request)) return reply(403, { ok: false, error: "forbidden" });
  const contentType = request.headers.get("Content-Type") || "";
  if (!/^application\/json\b/i.test(contentType)) return reply(415, { ok: false, error: "unsupported_media_type" });
  const contentLength = parseInt(request.headers.get("Content-Length"), 10);
  if (contentLength > MAX_BODY) return reply(413, { ok: false, error: "payload_too_large" });
  const text = await request.text();
  if (text.length > MAX_BODY) return reply(413, { ok: false, error: "payload_too_large" });

  let body;
  try { body = JSON.parse(text); } catch (e) { return reply(400, { ok: false, error: "bad_request" }); }
  const test = body && typeof body === "object" && "kind" in body ? cleanTest(body) : null;
  const rows = test ? [test] : cleanAttempt(body);
  if (!rows) return reply(400, { ok: false, error: "bad_attempt" });

  try {
    const now = Math.floor(Date.now() / 1000);
    const hash = await ipHash(request);
    await env.DB.prepare("DELETE FROM hits WHERE at < ?").bind(now - 86400).run();
    const recent = await env.DB.prepare("SELECT COUNT(*) AS n FROM hits WHERE ip_hash = ? AND kind = 'responses' AND at > ?")
      .bind(hash, now - 3600).first();
    if (recent && recent.n >= LIMIT_PER_HOUR) return reply(429, { ok: false, error: "slow_down" });
    const insert = test
      ? "INSERT INTO exam_attempts (exam, mode, kind, questions, answered, correct) VALUES (?, ?, ?, ?, ?, ?)"
      : "INSERT OR IGNORE INTO item_responses (attempt_id, exam, mode, item_id, points, max_points) VALUES (?, ?, ?, ?, ?, ?)";
    await env.DB.batch([
      env.DB.prepare("INSERT INTO hits (ip_hash, kind, at) VALUES (?, 'responses', ?)").bind(hash, now),
      ...rows.map(r => env.DB.prepare(insert).bind(...r)),
    ]);
  } catch (e) {
    if (dbNotReady(e)) return reply(503, { ok: false, error: "db_not_ready" });
    return reply(500, { ok: false, error: "server_error" });
  }
  return reply(200, { ok: true, saved: rows.length });
}

export async function onRequest() {
  return reply(405, { ok: false, error: "method_not_allowed" });
}
