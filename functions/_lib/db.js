// Shared database setup for the private stats. The table is created on first use,
// so the only setup needed in Cloudflare is a D1 database bound to the name DB.
export async function ready(env) {
  if (!env.DB) throw new Error('No D1 database is bound as DB');
  await env.DB.prepare(`CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts INTEGER NOT NULL,
    day TEXT NOT NULL,
    n INTEGER,
    type TEXT NOT NULL,
    won INTEGER,
    tries INTEGER,
    posters INTEGER,
    streak INTEGER,
    ret INTEGER,
    method TEXT,
    country TEXT
  )`).run();
  await env.DB.prepare('CREATE INDEX IF NOT EXISTS events_day_type ON events(day, type)').run();
}
