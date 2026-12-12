// POST /api/event — records one anonymous game event (open, start, finish, share).
// No cookies, no IP addresses, no user IDs are stored.
import { ready } from '../_lib/db.js';

const TYPES = new Set(['open', 'start', 'finish', 'share']);
const int = (v, lo, hi) => (Number.isInteger(v) && v >= lo && v <= hi ? v : null);

export async function onRequestPost({ request, env }) {
  try {
    const raw = await request.text();
    if (raw.length > 1000) return new Response(null, { status: 413 });
    const e = JSON.parse(raw);
    if (!TYPES.has(e.type) || !/^\d{4}-\d{2}-\d{2}$/.test(e.day || '')) return new Response(null, { status: 400 });
    await ready(env);
    await env.DB.prepare(
      'INSERT INTO events (ts, day, n, type, won, tries, posters, streak, ret, method, country) VALUES (?,?,?,?,?,?,?,?,?,?,?)'
    ).bind(
      Date.now(), e.day, int(e.n, 0, 100000), e.type,
      int(e.won, 0, 1), int(e.tries, 1, 10), int(e.posters, 0, 1), int(e.streak, 0, 100000),
      int(e.returning, 0, 1), ['sheet', 'copy'].includes(e.method) ? e.method : null,
      (request.cf && request.cf.country) || null
    ).run();
    return new Response(null, { status: 204 });
  } catch {
    return new Response(null, { status: 204 });   // never break the game over stats
  }
}
