// GET /stats?key=YOUR_KEY — private stats page. The key is set in Cloudflare as STATS_KEY.
import { ready } from './_lib/db.js';

const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const pct = (a, b) => (b ? Math.round((a / b) * 100) + '%' : '–');

export async function onRequestGet({ request, env }) {
  const url = new URL(request.url);
  if (!env.STATS_KEY || url.searchParams.get('key') !== env.STATS_KEY) {
    return new Response('Not found', { status: 404 });
  }
  await ready(env);
  const q = (sql, ...b) => env.DB.prepare(sql).bind(...b).all().then(r => r.results);

  const daily = await q(`SELECT day, MAX(n) AS n,
      SUM(type='open') AS opens,
      SUM(type='start') AS starts,
      SUM(type='start' AND ret=1) AS ret,
      SUM(type='finish') AS fin,
      SUM(type='finish' AND won=1) AS wins,
      AVG(CASE WHEN type='finish' AND won=1 THEN tries END) AS avgt,
      SUM(type='finish' AND posters=1) AS post,
      SUM(type='share') AS shares
    FROM events GROUP BY day ORDER BY day DESC LIMIT 400`);
  const dist = await q(`SELECT CASE WHEN won=1 THEN tries ELSE 0 END AS k, COUNT(*) AS c
    FROM events WHERE type='finish' GROUP BY k ORDER BY k`);
  const share = await q(`SELECT method, COUNT(*) AS c FROM events WHERE type='share' GROUP BY method`);
  const countries = await q(`SELECT country, COUNT(*) AS c FROM events WHERE type='start' GROUP BY country ORDER BY c DESC LIMIT 15`);
  const tot = daily.reduce((a, d) => {
    for (const k of ['opens', 'starts', 'ret', 'fin', 'wins', 'post', 'shares']) a[k] = (a[k] || 0) + (d[k] || 0);
    return a;
  }, {});
  const totalFin = dist.reduce((a, d) => a + d.c, 0);
  const maxD = Math.max(1, ...daily.map(d => d.starts || 0));

  const rows = daily.map(d => `<tr><td>${esc(d.day)}</td><td>${esc(d.n)}</td><td>${d.opens}</td>
    <td><span class="b" style="width:${Math.round(((d.starts || 0) / maxD) * 80)}px"></span>${d.starts}</td>
    <td>${pct(d.ret, d.starts)}</td><td>${d.fin}</td><td>${pct(d.wins, d.fin)}</td>
    <td>${d.avgt ? d.avgt.toFixed(2) : '–'}</td><td>${pct(d.post, d.fin)}</td><td>${d.shares}</td></tr>`).join('');
  const distRows = dist.map(d => `<tr><td>${d.k ? 'Solved in ' + d.k : 'Not solved'}</td><td>${d.c}</td><td>${pct(d.c, totalFin)}</td></tr>`).join('');

  const html = `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><title>Timeframes stats</title><style>
body{font:15px/1.45 system-ui,sans-serif;margin:0;padding:24px 16px 48px;background:#FAF9F5;color:#111;max-width:980px;margin:auto}
h1{font-size:26px;margin:0 0 4px}h2{font-size:17px;margin:28px 0 8px}p.m{color:#5f5b52;margin:0 0 18px}
.k{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px}
.k div{background:#fff;border:1px solid #dcd8cc;border-radius:12px;padding:12px}
.k b{display:block;font-size:26px;color:#1F3C96}.k span{font-size:13px;color:#5f5b52}
table{border-collapse:collapse;width:100%;background:#fff;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:7px 9px;border-bottom:1px solid #e6e2d6;white-space:nowrap}th{font-size:12px;color:#5f5b52}
.w{overflow-x:auto;border:1px solid #dcd8cc;border-radius:12px}
.b{display:inline-block;height:9px;background:#1F3C96;border-radius:3px;margin-right:6px;vertical-align:middle}
</style></head><body>
<h1>Timeframes stats</h1><p class="m">Anonymous counts since launch. "Plays" counts people who submitted at least one guess.</p>
<div class="k">
<div><b>${tot.starts || 0}</b><span>Plays</span></div>
<div><b>${tot.fin || 0}</b><span>Finished</span></div>
<div><b>${pct(tot.wins, tot.fin)}</b><span>Win rate</span></div>
<div><b>${pct(tot.ret, tot.starts)}</b><span>Plays by returning players</span></div>
<div><b>${pct(tot.post, tot.fin)}</b><span>Used posters</span></div>
<div><b>${tot.shares || 0}</b><span>Shares</span></div>
<div><b>${tot.opens || 0}</b><span>Page loads</span></div>
</div>
<h2>Results</h2><div class="w"><table><tr><th>Outcome</th><th>Count</th><th>Share</th></tr>${distRows}</table></div>
<h2>Shares</h2><p>${share.map(s => `${s.method === 'sheet' ? 'Phone share menu' : s.method === 'copy' ? 'Copied' : 'Other'}: ${s.c}`).join(' · ') || 'None yet'}</p>
<h2>Countries (plays)</h2><p>${countries.map(c => `${esc(c.country || '??')} ${c.c}`).join(' · ') || 'None yet'}</p>
<h2>By day</h2><div class="w"><table><tr><th>Day</th><th>No.</th><th>Loads</th><th>Plays</th><th>Returning</th><th>Finished</th><th>Win %</th><th>Avg tries (wins)</th><th>Posters</th><th>Shares</th></tr>${rows}</table></div>
</body></html>`;
  return new Response(html, { headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' } });
}
