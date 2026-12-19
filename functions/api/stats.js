// Aggregate click counts for the site check. Public, counts only.
export async function onRequestGet({ request, env }) {
  const h = { "content-type": "application/json", "cache-control": "no-store", "access-control-allow-origin": "*" };
  try {
    if (!env.DB) return new Response(JSON.stringify({ error: "no database" }), { status: 200, headers: h });
    const days = Math.max(1, Math.min(90, parseInt(new URL(request.url).searchParams.get("days") || "7", 10) || 7));
    const since = new Date(Date.now() - days * 864e5).toISOString().slice(0, 10);
    await env.DB.prepare("CREATE TABLE IF NOT EXISTS clicks (day TEXT, venue TEXT, kind TEXT, page TEXT, host TEXT, n INTEGER DEFAULT 0, PRIMARY KEY (day, venue, kind, page, host))").run();
    const tot = await env.DB.prepare("SELECT COALESCE(SUM(n),0) AS n FROM clicks WHERE day >= ?1").bind(since).first();
    const venues = await env.DB.prepare("SELECT venue, SUM(n) AS n FROM clicks WHERE day >= ?1 GROUP BY venue ORDER BY n DESC LIMIT 15").bind(since).all();
    const pages = await env.DB.prepare("SELECT page, SUM(n) AS n FROM clicks WHERE day >= ?1 GROUP BY page ORDER BY n DESC").bind(since).all();
    const daily = await env.DB.prepare("SELECT day, SUM(n) AS n FROM clicks WHERE day >= ?1 GROUP BY day ORDER BY day").bind(since).all();
    return new Response(JSON.stringify({ days, since, total: tot.n, venues: venues.results, pages: pages.results, daily: daily.results }), { headers: h });
  } catch (e) {
    return new Response(JSON.stringify({ error: String(e) }), { status: 200, headers: h });
  }
}
