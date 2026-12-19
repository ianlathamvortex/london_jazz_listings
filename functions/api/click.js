// Counts outbound ticket/booking clicks. Aggregate counts only: no cookies, no IPs, no user ids.
// Needs a D1 binding named DB on the Pages project.
const BOT = /bot|crawl|spider|slurp|headless|preview|monitor|curl|wget|python|node-fetch/i;

export async function onRequestPost({ request, env }) {
  const ok = new Response(null, { status: 204 });
  try {
    if (!env.DB) return ok;
    if (BOT.test(request.headers.get("user-agent") || "")) return ok;
    const origin = request.headers.get("origin") || "";
    if (origin && !/^https:\/\/(www\.)?londonjazzlist\.co\.uk$/.test(origin) && !/\.pages\.dev$/.test(origin)) return ok;
    const b = await request.json();
    const clean = (v, n) => String(v || "").replace(/[\u0000-\u001f]/g, "").trim().slice(0, n);
    const venue = clean(b.venue, 80) || "(unknown)";
    const kind = ["gig", "brunch", "free", "other"].includes(b.kind) ? b.kind : "other";
    const page = clean(b.page, 40);
    const host = clean(b.host, 80);
    const day = new Date().toISOString().slice(0, 10);
    await env.DB.prepare("CREATE TABLE IF NOT EXISTS clicks (day TEXT, venue TEXT, kind TEXT, page TEXT, host TEXT, n INTEGER DEFAULT 0, PRIMARY KEY (day, venue, kind, page, host))").run();
    await env.DB.prepare("INSERT INTO clicks (day, venue, kind, page, host, n) VALUES (?1, ?2, ?3, ?4, ?5, 1) ON CONFLICT(day, venue, kind, page, host) DO UPDATE SET n = n + 1")
      .bind(day, venue, kind, page, host).run();
  } catch (e) { /* never break the page */ }
  return ok;
}
