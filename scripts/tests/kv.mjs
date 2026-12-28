/* Гонки в справжньому рушії Cloudflare (workerd) з його локальним сховищем KV. Телеграм підставний, назовні нічого.
   Запуск: node scripts/tests/kv.mjs   (потрібен miniflare; MF = тека, де він лежить) */
import { createRequire } from 'node:module'; import { randomUUID } from 'node:crypto';
import { ROOT, checker } from './env.mjs';
const { Miniflare } = createRequire((process.env.MF || ROOT) + '/')('miniflare');
const ok = checker('Cloudflare'), sent = [];
const mf = new Miniflare({ modulesRoot: ROOT + 'viz', modules: ['worker.js', 'partner-native.mjs', 'resend.mjs', 'stats.mjs', 'signal.mjs'].map((f) => ({ type: 'ESModule', path: ROOT + 'viz/' + f })),
  compatibilityDate: '2026-08-01', kvNamespaces: ['VIZ'], bindings: { PARTNER_NATIVE_ENABLED: '1', TG_TOKEN: 'x', TG_CHAT: '1' },
  outboundService: async (q) => { const u = new URL(q.url); if (u.hostname === 'api.telegram.org') sent.push((await q.json()).text); return new Response('{"ok":true}'); } });
try {
  const kv = await mf.getKVNamespace('VIZ'), n = async () => (await kv.list({ prefix: 'lead:' })).keys.length, pause = (t) => new Promise((r) => setTimeout(r, t));
  const post = async (p, d) => { const r = await mf.dispatchFetch('http://w.test' + p, { method: 'POST', headers: { Origin: 'https://accenter.agency', 'Content-Type': 'application/json', 'CF-Connecting-IP': '192.0.2.' + (1 + sent.length) }, body: JSON.stringify(d) }); return [r.status, await r.json()]; };
  let leads = 0, tg = 0;
  for (const wait of [0, 0, 0, 15, 60, 300]) {   // однакові запити одночасно й один за одним
    const L = { name: 'TEST', phone: '+380000000000', agree: 1, rid: randomUUID().replace(/-/g, ''), items: [{ a: 'SB-01001', n: 'Комод', l: '160 см', q: 1, p: '1 ₴' }] };
    const r = await Promise.all([0, 1, 2].map(async (i) => { await pause(i * wait); return post('/lead', L); }));
    await pause(1300); leads++; tg++; ok(`заявка тричі через ${wait} мс: один запис, одне сповіщення`, r.every((x) => x[1].ok && x[1].id === r[0][1].id) && await n() === leads && sent.length === tg, [r, await n(), sent.length]);
  }
  for (const wait of [0, 0, 60]) {
    const P = { requestId: randomUUID(), name: 'TEST', phone: '+380000000000', city: 'Львів', role: 'designer', operationalConsent: true, marketingConsent: false, attribution: {} };
    const r = await Promise.all([0, 1, 2].map(async (i) => { await pause(i * wait); return post('/partner-lead', P); }));
    await pause(1300); leads++; tg++; ok(`анкета тричі через ${wait} мс: один запис, одне сповіщення`, r.every((x) => x[1].committed) && await n() === leads && sent.length === tg, [r, await n(), sent.length]);
  }
} finally { await mf.dispose(); }
process.exit(ok.end() ? 1 : 0);
