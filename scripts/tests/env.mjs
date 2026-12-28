/* Спільне для перевірок: справжній код сервера заявок (viz/worker.js) зі сховищем у пам'яті й підставним Телеграмом. Нічого назовні. */
import { fileURLToPath, pathToFileURL } from 'node:url';
export const ROOT = fileURLToPath(new URL('../../', import.meta.url));
export async function backend() {
  const worker = (await import(pathToFileURL(ROOT + 'viz/worker.js'))).default;
  const m = new Map(), meta = new Map(), tgSent = [], tg = { mode: 'ok' }, slow = () => new Promise((r) => setTimeout(r, 2));   // сховище відповідає не миттєво, як справжнє: так видно гонки
  const VIZ = {
    get: async (k, t) => { await slow(); const v = m.get(k); return v === undefined ? null : t === 'json' ? JSON.parse(v) : v; },
    put: async (k, v, o) => { await slow(); m.set(k, v); if (o && o.metadata) meta.set(k, o.metadata); },
    delete: async (k) => { m.delete(k); },
    list: async ({ prefix }) => ({ keys: [...m.keys()].filter((k) => k.startsWith(prefix)).sort().map((name) => ({ name, metadata: meta.get(name) })), list_complete: true }),
  };
  const real = globalThis.fetch;
  globalThis.fetch = async (u, i) => {
    if (!String(u).startsWith('https://api.telegram.org/')) return real(u, i);
    if (tg.mode !== 'ok') return new Response('{"ok":false,"description":"Bad Gateway"}', { status: 502 });
    tgSent.push(JSON.parse(i.body).text); return new Response('{"ok":true}');
  };
  const code = 'TEST-OWNR', h = Buffer.from(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(code))).toString('hex');
  m.set('c:' + h, JSON.stringify({ role: 'owner', n: 'Тест' }));
  const env = { VIZ, TG_TOKEN: 'x', TG_CHAT: '1', PARTNER_NATIVE_ENABLED: '1', CLAIM_MS: '40' };
  let ip = 0;
  const call = async (path, { method = 'POST', body, headers = {} } = {}) => { const later = [], r = await worker.fetch(new Request('https://w.test' + path, { method, body: method === 'GET' || method === 'OPTIONS' ? undefined : body,
    headers: { Origin: 'https://accenter.agency', 'CF-Connecting-IP': '10.0.' + (++ip >> 8) + '.' + (ip & 255), ...headers } }), env, { waitUntil: (p) => later.push(p) }); await Promise.all(later); return r; };
  return { env, m, tg, tgSent, call, cron: () => worker.scheduled({}, env),
    leads: async () => (await (await call('/leads', { body: JSON.stringify({ code }) })).json()).leads,
    age: (min) => { for (const [k, v] of [...m]) if (k.startsWith('lead:')) { const L = JSON.parse(v); if (L.kind === 'designer' || L.id.startsWith('w-')) meta.set(k, { t: new Date(Date.parse(meta.get(k).t) - min * 6e4).toISOString() }); else if (!L.old) {   // «минуло min хвилин»: ключ і номер звичайної заявки містять час
      const t = new Date(Date.parse(L.t) - min * 6e4).toISOString(), id = t.replace(/[-:T]/g, '').slice(2, 12) + L.id.slice(10); m.delete(k); m.set('lead:' + id, JSON.stringify({ ...L, id, t, old: 1 })); const lt = m.get('lt:' + L.id); m.delete('lt:' + L.id); if (lt) m.set('lt:' + id, lt); } } },
    reset: () => { for (const k of [...m.keys()]) if (!k.startsWith('c:')) m.delete(k); tgSent.length = 0; tg.mode = 'ok'; } };
}
export function checker(name) {
  let bad = 0, n = 0;
  const ok = (t, c, d) => { n++; if (!c) bad++; console.log(`${c ? 'OK  ' : 'ПОМИЛКА'} [${name}] ${t}${d !== undefined && !c ? ' → ' + (typeof d === 'string' ? d : JSON.stringify(d)) : ''}`); };
  ok.end = () => { console.log(`[${name}] перевірок ${n}, помилок ${bad}`); return bad; };
  return ok;
}
