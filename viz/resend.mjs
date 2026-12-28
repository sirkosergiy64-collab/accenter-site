// Недоставлені сповіщення про заявки (28.12.2026). Заявка завжди в KV lead:<id>; lt:<id> каже, чи прийняв сповіщення Telegram.
// Раз на 10 хвилин (cron у wrangler.toml) шукаємо нові заявки за тиждень, про які Telegram не сказав «прийнято», і надсилаємо ще раз.
const MIN = 60e3, FRESH = 3 * MIN, WINDOW = 7 * 86400e3, HOUR = 60 * MIN, TTL = { expirationTtl: 90 * 86400 };
const FAST = 7, PER_RUN = 10;   // перші спроби щоразу, далі раз на годину

// час заявки з ключа: у звичайної він в id (UTC), в анкети — у metadata
function when(k) {
  if (k.metadata && k.metadata.t) return Date.parse(k.metadata.t);
  const m = k.name.match(/^lead:(\d\d)(\d\d)(\d\d)(\d\d)(\d\d)-/);
  return m ? Date.UTC(2000 + +m[1], m[2] - 1, +m[3], +m[4], +m[5]) : NaN;
}
async function missed(env, now) {
  const keys = []; let cursor;
  do { const r = await env.VIZ.list({ prefix: 'lead:', cursor }); keys.push(...r.keys); cursor = r.list_complete === false ? r.cursor : ''; } while (cursor);
  const out = [];
  for (const k of keys) {
    const t = when(k); if (!(now - t >= FRESH && now - t <= WINDOW)) continue;
    const lt = await env.VIZ.get('lt:' + k.name.slice(5), 'json'); if (lt && lt.tg) continue;
    const L = await env.VIZ.get(k.name, 'json'); if (!L || L.st) continue;   // видалена чи опрацьована: сповіщення вже не потрібне
    out.push({ L, t, lt: lt || {} });
  }
  return out.sort((a, b) => a.t - b.t);
}
export async function resendMissed(env, send, text, now = Date.now(), pause = 1100) {
  const list = await missed(env, now); let sent = 0, tried = 0;
  for (const x of list) {
    const n = x.lt.n || 0;
    if (n >= FAST && now - Date.parse(x.lt.at) < HOUR - MIN) continue;
    if (tried++ >= PER_RUN) break;
    const key = 'lt:' + x.L.id, rec = { tg: false, e: x.lt.e || '', n: n + 1, at: new Date(now).toISOString() };
    try { await env.VIZ.put(key, JSON.stringify(rec), TTL); } catch (_) { break; }   // не можемо записати спробу — не надсилаємо, щоб не слати без кінця
    const st = {}, ok = await send('🔁 Повторно: перше сповіщення могло не дійти.\n' + text(x.L), st);
    x.ok = ok; if (ok) sent++;
    if (!ok && (st.e || '') === rec.e) continue;
    for (let i = 0; i < 2; i++) {   // KV: той самий ключ не частіше разу на секунду
      await new Promise((r) => setTimeout(r, pause));
      try { await env.VIZ.put(key, JSON.stringify({ ...rec, tg: ok, e: ok ? '' : (st.e || '') }), TTL); break; } catch (_) {}
    }
  }
  const left = list.filter((x) => !x.ok), meta = { n: left.length, old: left.length ? new Date(left[0].t).toISOString() : '', at: new Date(now).toISOString() };
  const was = await env.VIZ.get('tgmeta', 'json');
  if (!was || was.n !== meta.n || was.old !== meta.old || now - Date.parse(was.at) >= HOUR - MIN) await env.VIZ.put('tgmeta', JSON.stringify(meta));
  return { sent, left: left.length };
}
/* Для панелі: nt = 1 у нових заявок, про які Telegram не сказав «прийнято». */
export async function notDelivered(env, leads, now = Date.now()) {
  await Promise.all(leads.map(async (L) => {
    if (L.st) return;
    const lt = await env.VIZ.get('lt:' + L.id, 'json'), age = now - Date.parse(L.t);
    if (lt ? !lt.tg : age >= FRESH && age <= WINDOW) L.nt = 1;
  }));
}
/* Публічна перевірка для ранкового аудиту: лише кількість і час, без жодних даних клієнтів. */
export async function tgHealth(env, now = Date.now()) {
  const m = await env.VIZ.get('tgmeta', 'json'), fresh = !!m && now - Date.parse(m.at) < 2.5 * HOUR;
  return new Response(JSON.stringify({ ok: fresh && !m.n, undelivered: m ? m.n : null, oldest_hours: m && m.old ? Math.round((now - Date.parse(m.old)) / 360e3) / 10 : null, checked: m ? m.at : null }),
    { status: 200, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store', 'Access-Control-Allow-Origin': '*' } });
}
