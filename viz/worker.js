import {partnerIntake} from './partner-native.mjs';
import {statsIngest, statsHealth} from './stats.mjs';
import {resendMissed, tgHealth, notDelivered} from './resend.mjs';
import {siteSignal} from './signal.mjs';
/* Accenter — візуалізація кошика в інтер'єрі (Cloudflare Worker → Google Gemini, Nano Banana Pro).
   Сайт надсилає лише артикули й стиль; фото моделей Worker бере з accenter.agency сам.
   Основний (з 07.12.2026, безкоштовно): Cloudflare Workers AI, binding AI. Платні запасні: OPENROUTER_API_KEY (PROVIDER=openrouter) або GEMINI_API_KEY.
   Змінні: MODEL, PER_USER (3), DAILY_CAP (40). KV: VIZ (лічильники). */

const ORIGINS = ['https://accenter.agency', 'https://www.accenter.agency'];
const SITE = 'https://accenter.agency';
const ART = /^[A-Z]{2}-[A-Z0-9]{4,6}$/;
const MAX_ITEMS = 6; // Nano Banana Pro: до 6 об'єктів із високою точністю

const STYLES = {
  living: 'a bright modern living room, light warm-white walls, light oak herringbone floor, large window with soft daylight',
  bedroom: 'a calm modern bedroom, warm neutral walls, soft textured rug, daylight through linen curtains',
  dark: 'a moody contemporary living room, deep graphite walls, dark wood floor, warm evening lamp light',
  scandi: 'a Scandinavian-style living room, white walls, pale wood floor, plants, soft diffused daylight',
  classic: 'an elegant neoclassical apartment interior, wall mouldings, parquet floor, tall windows, soft daylight',
};

const cors = (o) => ({
  'Access-Control-Allow-Origin': ORIGINS.includes(o) ? o : ORIGINS[0],
  'Access-Control-Allow-Methods': 'POST, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type',
  'Vary': 'Origin',
});
const json = (o, body, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json', ...cors(o) } });

function b64(buf) {
  const u = new Uint8Array(buf); let s = '';
  for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
  return btoa(s);
}

function buildPrompt(items, style) {
  const list = items.map((x) => `Image ${x.i}: ${x.c} — "${x.n}"${x.s ? ', size ' + x.s : ''}. Use ONLY the main ${x.c.toLowerCase()} from this photo, ignore everything else around it.`);
  return `Create one photorealistic interior photograph of ${STYLES[style]}.
Place ALL of these exact furniture pieces together in the room, arranged naturally like a professional interior designer would:
${list.join('\n')}
Rules: keep each piece EXACTLY as in its reference photo — same shape, proportions, legs, colour, fabric, materials and details; do not redesign, recolour or add/remove parts. Respect realistic relative sizes. Do not add other large furniture. Small neutral decor (books, a plant, a rug) is allowed. No people, no text, no logos, no watermarks. Wide eye-level shot, magazine-quality, natural light and soft shadows.`;
}

/* Промпт для FLUX.2 klein (картинки нумеруються з 0). */
function kleinPrompt(items, style) {
  const list = items.map((x) => `image ${x.i}: the ${x.c.toLowerCase()} "${x.n}"${x.s ? ' (' + x.s + ')' : ''}`).join('; ');
  return `Photorealistic interior photograph of ${STYLES[style]}. Place these exact furniture pieces from the reference images together in the room, arranged naturally by a professional interior designer: ${list}. Keep every piece identical to its reference image: same shape, proportions, legs, colour, fabric and materials; use only the main item from each reference and ignore its background. Realistic relative sizes. No other large furniture, small neutral decor allowed. No people, no text, no logos. Wide eye-level shot, magazine quality, natural daylight, soft shadows, sharp details.`;
}

/* Безкоштовний аналіз фото (07.12.2026): Workers AI, коли OpenRouter недоступний або без коштів. */
async function cfVision(env, prompt, img) {
  const out = await env.AI.run(env.VIS_MODEL || '@cf/meta/llama-4-scout-17b-16e-instruct', {
    messages: [{ role: 'user', content: [{ type: 'text', text: prompt }, { type: 'image_url', image_url: { url: img } }] }],
    max_tokens: 400, temperature: 0,
  });
  const r = out && (out.response ?? out.result?.response ?? out.choices?.[0]?.message?.content);
  return typeof r === 'string' ? r : JSON.stringify(r || '');
}

/* Пошук моделей на готовій картинці (для міток із цінами). Сайт надсилає зменшену копію (≤ 640 px). */
async function locate(body, req, env, o) {
  const img = String(body.img || '');
  if (!/^data:image\/(jpeg|png|webp);base64,/.test(img) || img.length > 400000) return json(o, { error: 'img' }, 400);
  const names = (Array.isArray(body.items) ? body.items : []).slice(0, 6).map((x, i) => `${i + 1}. ${String(x.c || '').slice(0, 40)} — ${String(x.n || '').slice(0, 80)}`);
  if (!names.length || !(env.OPENROUTER_API_KEY || env.AI)) return json(o, { error: 'bad' }, 400);
  const ip = req.headers.get('CF-Connecting-IP') || 'x', k = 'l:' + ip + ':' + new Date().toISOString().slice(0, 10);
  const n = +(await env.VIZ.get(k) || 0);
  if (n >= 15) return json(o, { error: 'limit' }, 429);
  await kvPut(env, k, String(n + 1), { expirationTtl: 2 * 86400 });
  const prompt = `This interior photo contains these furniture pieces:\n${names.join('\n')}\nFor each piece, find it in the photo and return its bounding box as [ymin, xmin, ymax, xmax] normalized to 0-1000. Reply ONLY with JSON: [{"i":1,"box":[ymin,xmin,ymax,xmax]}, ...]. Omit pieces you cannot see.`;
  const models = (env.LOC_MODEL ? [env.LOC_MODEL] : []).concat(['google/gemini-omni-1.2-flash', 'google/gemini-3-flash-preview', 'google/gemini-2.5-flash', 'google/gemini-4-neon']);
  let r;
  for (const model of (env.OPENROUTER_API_KEY && env.PROVIDER === 'openrouter' ? models : [])) {
    r = await fetch('https://openrouter.ai/api/v1/chat/completions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + env.OPENROUTER_API_KEY, 'HTTP-Referer': SITE, 'X-Title': 'Accenter' },
      body: JSON.stringify({ model, temperature: 0, messages: [{ role: 'user', content: [{ type: 'text', text: prompt }, { type: 'image_url', image_url: { url: img } }] }] }),
    });
    if (r.status !== 404 && r.status !== 400) break;
  }
  let t;
  if (r && r.ok) t = String((await r.json()).choices?.[0]?.message?.content || '');
  else if (env.AI) t = await cfVision(env, prompt, img);
  else return json(o, { error: 'ai', status: r && r.status }, 502);
  const m = t.match(/\[[\s\S]*\]/);
  let arr = []; try { arr = JSON.parse(m ? m[0] : '[]'); } catch (_) {}
  const boxes = arr.filter((x) => x && Number.isInteger(x.i) && Array.isArray(x.box) && x.box.length === 4 && x.box.every((v) => typeof v === 'number'))
    .map((x) => ({ i: x.i, box: x.box.map((v) => Math.max(0, Math.min(1000, x.box.every((u) => u <= 1) ? v * 1000 : v))) }));
  return json(o, { boxes });
}


/* Підбір меблів за фото інтер'єру клієнта: стиль(і) і кольори з наших списків. Фото ≤ 640 px, не зберігаємо. */
async function match(body, req, env, o) {
  const img = String(body.img || '');
  if (!/^data:image\/(jpeg|png|webp);base64,/.test(img) || img.length > 400000) return json(o, { error: 'img' }, 400);
  const styles = (Array.isArray(body.styles) ? body.styles : []).slice(0, 20).map((x) => String(x).slice(0, 30));
  const colors = (Array.isArray(body.colors) ? body.colors : []).slice(0, 20).map((x) => String(x).slice(0, 30));
  if (!styles.length || !(env.OPENROUTER_API_KEY || env.AI)) return json(o, { error: 'bad' }, 400);
  const ip = req.headers.get('CF-Connecting-IP') || 'x', k = 'm:' + ip + ':' + new Date().toISOString().slice(0, 10);
  const n = +(await env.VIZ.get(k) || 0);
  if (n >= 20) return json(o, { error: 'limit' }, 429);
  await kvPut(env, k, String(n + 1), { expirationTtl: 2 * 86400 });
  const prompt = `You are an interior designer. Look at this interior photo and pick:\n"st": 1-2 interior styles that best describe it, ONLY from: ${styles.join(', ')}\n"cl": 2-3 dominant colors of the furniture and textiles, ONLY from: ${colors.join(', ')}\nReply ONLY with JSON: {"st":[...],"cl":[...]}`;
  const models = (env.LOC_MODEL ? [env.LOC_MODEL] : []).concat(['google/gemini-3-flash-preview', 'google/gemini-omni-1.2-flash', 'google/gemini-2.5-flash']);
  let r;
  for (const model of (env.OPENROUTER_API_KEY && env.PROVIDER === 'openrouter' ? models : [])) {
    r = await fetch('https://openrouter.ai/api/v1/chat/completions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + env.OPENROUTER_API_KEY, 'HTTP-Referer': SITE, 'X-Title': 'Accenter' },
      body: JSON.stringify({ model, temperature: 0, messages: [{ role: 'user', content: [{ type: 'text', text: prompt }, { type: 'image_url', image_url: { url: img } }] }] }),
    });
    if (r.status !== 404 && r.status !== 400) break;
  }
  let t;
  if (r && r.ok) t = String((await r.json()).choices?.[0]?.message?.content || '');
  else if (env.AI) t = await cfVision(env, prompt, img);
  else return json(o, { error: 'ai', status: r && r.status }, 502);
  const m = t.match(/\{[\s\S]*\}/);
  let v = {}; try { v = JSON.parse(m ? m[0] : '{}'); } catch (_) {}
  return json(o, { st: (v.st || []).filter((x) => styles.includes(x)).slice(0, 2), cl: (v.cl || []).filter((x) => colors.includes(x)).slice(0, 3) });
}

/* Панель менеджера й агента (02.12.2026). Дані в KV: m:<артикул>, коди — лише sha256-хеш у c:<хеш>.
   Ролі: owner і agent бачать постачальника (посилання 1688, фабрика), mgr — тільки ціни й собівартість. */
function shard(a) { let n = 0; for (const ch of a) n += ch.charCodeAt(0); return n % 16; }
async function kvPut(env, k, v, o) { try { await env.VIZ.put(k, v, o); } catch (_) { /* ліміт записів KV — не ламаємо сервіс */ } }
async function sha(t) {
  const h = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(t));
  return [...new Uint8Array(h)].map((b) => b.toString(16).padStart(2, '0')).join('');
}
/* Команда (05.12.2026): код → KV c:<sha> = {role, n, own, nocost}; вимкнений код → rv:<sha> (не воскресає при повторному завантаженні). */
async function member(env, code) {
  code = String(code || '').trim().toUpperCase().slice(0, 40);
  if (!code) return null;
  const h = await sha(code);
  if (await env.VIZ.get('rv:' + h)) return null;
  const r = await env.VIZ.get('c:' + h, 'json');
  if (r && r.role === 'ai') return { ...r, role: 'owner', ai: 1, h };   // ШІ-менеджер (06.12): права власника на дані, але не керує командою
  return r ? { ...r, h } : null;
}
const ROLES = ['mgr', 'agent', 'partner', 'ai'];
function newCode() {
  const A = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789', b = crypto.getRandomValues(new Uint8Array(12));
  let s = ''; for (let i = 0; i < 12; i++) { s += A[b[i] % A.length]; if (i === 3 || i === 7) s += '-'; }
  return s;
}
async function team(body, req, env, o) {
  const ip = req.headers.get('CF-Connecting-IP') || 'x', fk = 'f:' + ip + ':' + new Date().toISOString().slice(0, 13);
  const fails = +(await env.VIZ.get(fk) || 0);
  if (fails >= 20) return json(o, { error: 'limit' }, 429);
  const me = await member(env, body.code);
  if (!me) { await kvPut(env, fk, String(fails + 1), { expirationTtl: 7200 }); return json(o, { error: 'code' }, 403); }
  const H = /^[0-9a-f]{64}$/, act = body.act;
  if (act === 'rotate') {   // будь-хто може замінити СВІЙ код: новий код, старий одразу вимикається
    const code = newCode(), h = await sha(code), rec = await env.VIZ.get('c:' + me.h, 'json');
    await env.VIZ.put('c:' + h, JSON.stringify({ ...rec, t: new Date().toISOString().slice(0, 10) }));
    await env.VIZ.put('rv:' + me.h, '1'); await env.VIZ.delete('c:' + me.h);
    return json(o, { ok: 1, code });
  }
  if (me.role !== 'owner' || (me.ai && act)) return json(o, { error: 'role' }, 403);
  if (act === 'add') {
    const n = clean(body.n, 40), role = ROLES.includes(body.role) ? body.role : '';
    if (!n || !role) return json(o, { error: 'fields' }, 400);
    const code = newCode(), h = await sha(code);
    await env.VIZ.put('c:' + h, JSON.stringify({ role, n, own: !!body.own, nocost: !!body.nocost, t: new Date().toISOString().slice(0, 10), by: me.n || '' }));
    return json(o, { ok: 1, code, h });
  }
  if (act === 'set' || act === 'del') {
    const h = String(body.h || '');
    if (!H.test(h) || h === me.h) return json(o, { error: 'bad' }, 400);
    const r = await env.VIZ.get('c:' + h, 'json');
    if (!r || r.role === 'owner') return json(o, { error: 'bad' }, 400);
    if (act === 'del') { await env.VIZ.put('rv:' + h, '1'); await env.VIZ.delete('c:' + h); return json(o, { ok: 1 }); }
    if (body.n !== undefined) r.n = clean(body.n, 40) || r.n;
    if (ROLES.includes(body.role)) r.role = body.role;
    if (body.own !== undefined) r.own = !!body.own;
    if (body.nocost !== undefined) r.nocost = !!body.nocost;
    await env.VIZ.put('c:' + h, JSON.stringify(r));
    return json(o, { ok: 1 });
  }
  const ks = (await env.VIZ.list({ prefix: 'c:', limit: 1000 })).keys.map((k) => k.name);
  const rows = await Promise.all(ks.map(async (k) => { const h = k.slice(2); if (await env.VIZ.get('rv:' + h)) return null; const r = await env.VIZ.get(k, 'json'); return r ? { h, n: r.n || '', role: r.role, own: !!r.own, nocost: !!r.nocost, t: r.t || '', me: h === me.h } : null; }));
  return json(o, { ok: 1, team: rows.filter(Boolean) });
}
async function mgr(body, req, env, o) {
  const ip = req.headers.get('CF-Connecting-IP') || 'x', fk = 'f:' + ip + ':' + new Date().toISOString().slice(0, 13);
  const fails = +(await env.VIZ.get(fk) || 0);
  if (fails >= 20) return json(o, { error: 'limit' }, 429);
  const role = await member(env, body.code);
  if (!role) { await kvPut(env, fk, String(fails + 1), { expirationTtl: 7200 }); return json(o, { error: 'code' }, 403); }
  const who = { role: role.role, n: role.n, own: !!role.own, nocost: !!role.nocost, ...(role.ai ? { ai: 1 } : {}) };
  const a = String(body.a || '');
  if (!a) return json(o, who);
  if (!ART.test(a)) return json(o, { error: 'bad' }, 400);
  let m = null;
  const sh = await env.VIZ.get('ms:' + shard(a), 'json');   // 16 шматків замість 1500 ключів (ліміт записів KV)
  if (sh) m = sh[a] || null; else m = await env.VIZ.get('m:' + a, 'json');
  if (!m) return json(o, { ...who, none: 1 });
  if (role.role === 'mgr' || role.role === 'partner') delete m.s;
  if (role.nocost && Array.isArray(m.r)) m.r = m.r.map((x) => ({ l: x.l, pr: x.pr, psea: x.psea, w: x.w }));   // без собівартості: лише ціни клієнту
  return json(o, { ...who, ...m });
}

/* Заявки з кошика (04.12.2026): KV lead:<час>, сповіщення в Telegram (секрети TG_TOKEN, TG_CHAT). Чи дійшло в Telegram — ключ lt:<id> = {tg, e} (14.12.2026). */
const clean = (v, n) => String(v || '').replace(/[\u0000-\u001f<>]/g, ' ').trim().slice(0, n);
async function tg(env, text, st = {}) {
  if (!env.TG_TOKEN || !env.TG_CHAT) { st.e = 'no-secret'; return false; }
  try {
    const r = await fetch(`https://api.telegram.org/bot${env.TG_TOKEN}/sendMessage`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, signal: AbortSignal.timeout(8000),
      body: JSON.stringify({ chat_id: env.TG_CHAT, text, disable_web_page_preview: true }) });
    if (!r.ok) { try { st.e = String((await r.json()).description || r.status).slice(0, 120); } catch (_) { st.e = String(r.status); } }
    return r.ok;
  } catch (_) { st.e = 'fetch'; return false; }
}
const kyivTime = (t) => new Date(t).toLocaleString('uk-UA', { timeZone: 'Europe/Kyiv', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
function leadText(L) {
  let lines = '', n = 0;   // Телеграм не приймає понад 4096 знаків: довгий список обриваємо й кажемо про це, повний лежить у панелі
  for (const x of L.items) {
    const s = `${n + 1}. ${x.a} — ${x.n}${x.l ? ', ' + x.l : ''}${x.q > 1 ? ' ×' + x.q : ''}${x.p ? ' — ' + x.p : ''}`;
    if (lines.length + s.length > 2900) { lines += `\n… і ще ${L.items.length - n} поз., повний список у панелі заявок`; break; }
    lines += (n++ ? '\n' : '') + s;
  }
  return `🛎 Нова заявка з сайту · ${kyivTime(L.t)}\n${L.name}\n📞 ${L.phone}${L.via ? ' (' + L.via + ')' : ''}\n${lines || 'без моделей'}${L.tot ? '\nРазом: ' + L.tot : ''}${L.dm ? '\nДоставка: ' + L.dm : ''}${L.msg ? '\n💬 ' + L.msg : ''}\n#${L.id}`;
}
function partnerText(L) {
  const src = L.attribution && L.attribution.source;
  return [`🛎 Анкета дизайнера з сайту · ${kyivTime(L.t)}`, L.name, '📞 ' + L.phone, [L.role, L.studio, L.city].filter(Boolean).join(' · '), L.email && '✉️ ' + L.email, L.portfolio,
    L.segment && L.segment !== 'Не визначено' && 'Сегмент: ' + L.segment, L.interests.length && 'Цікавить: ' + L.interests.join(', '), L.comment && '💬 ' + L.comment, src && 'Звідки: ' + src, '#' + L.id].filter(Boolean).join('\n');
}
const anyText = (L) => (L.kind === 'designer' ? partnerText(L) : leadText(L));
/* Перше сповіщення. Заявку вже збережено, тож збій тут не показуємо людині: недоставлене повторить resend.mjs. */
async function notify(env, L) {
  try {
    const st = {}, ok = await tg(env, anyText(L), st);
    await kvPut(env, 'lt:' + L.id, JSON.stringify({ tg: ok, e: ok ? '' : (st.e || ''), n: 1, at: new Date().toISOString() }), { expirationTtl: 90 * 86400 }); // чи дійшло в Telegram (окремий ключ: KV не дає двічі писати той самий ключ за секунду)
  } catch (_) {}
}
/* Хто перший (28.12.2026). KV не має замка, тож кожен записує свою мітку, чекає й дивиться, чия лишилась: діє лише той, чия остання.
   Повертає false, коли справу вже взяв інший. Нема відповіді від KV — вважаємо, що ми перші: краще двічі, ніж ніколи.
   ВІДОМИЙ РИЗИК: KV доносить запис між регіонами до хвилини. Той самий запит у двох регіонах майже водночас може дати друге сповіщення.
   Заявка при цьому одна й ціла (номер = її дані). Точний замок дав би Durable Object (на безкоштовному тарифі є), але після його
   появи Cloudflare не дає повернути стару версію Worker, тому на час першої викладки його нема. */
async function first(env, key, me = crypto.randomUUID(), ttl = 86400) {
  const was = await env.VIZ.get(key); if (was) return was === me;
  await kvPut(env, key, me, { expirationTtl: ttl });
  await new Promise((r) => setTimeout(r, +(env.CLAIM_MS || 900)));
  const now = await env.VIZ.get(key); return !now || now === me;
}
/* Дві однакові заявки одночасно (подвійний дотик, повтор зв'язку): запис один, і сповіщення теж одне. Відповідь людині на це не чекає. */
async function notifyOnce(env, L, ctx) {
  const run = (async () => { try { if (!(await first(env, 'lk:' + L.id)) || await env.VIZ.get('lt:' + L.id)) return; } catch (_) {} await notify(env, L); })();
  if (ctx && ctx.waitUntil) ctx.waitUntil(run); else await run;
}
const MAX_LINES = 200;   // стільки позицій приймає заявка; більше — відмова зі зрозумілим текстом, а не тихе обрізання
async function lead(body, req, env, o, ctx) {
  if (body.hp) return json(o, { error: 'hp' }, 400);            // пастка для ботів; «прийнято» кажемо лише про збережену заявку (28.12.2026)
  const ip = req.headers.get('CF-Connecting-IP') || 'x', rk = 'lr:' + ip + ':' + new Date().toISOString().slice(0, 13);
  const name = clean(body.name, 60), phone = clean(body.phone, 30), digits = phone.replace(/\D/g, '');
  if (!name || digits.length < 9 || digits.length > 15) return json(o, { error: 'fields' }, 400);
  if (!body.agree) return json(o, { error: 'agree' }, 400);
  const list = Array.isArray(body.items) ? body.items : [];
  if (list.length > MAX_LINES) return json(o, { error: 'many', max: MAX_LINES }, 400);
  const items = list.map((x) => ({
    a: clean(x.a, 12), n: clean(x.n, 80), l: clean(x.l, 200), q: Math.max(1, Math.min(99, +x.q || 1)), p: clean(x.p, 30) }));
  /* Номер заявки виходить із номера спроби (rid) і самих даних. Та сама заявка ще раз (відповідь не дійшла, подвійний дотик), навіть двічі
     одночасно, завжди пише в один запис; виправлений телефон, кількість чи нова ціна — це інші дані, отже нова заявка, а не тиха втрата. */
  const ts = new Date(), via = clean(body.via, 20), msg = clean(body.msg, 600), dm = clean(body.dm, 20);
  const tot = clean(body.tot, 40), usd = Math.max(0, Math.round(+body.usd) || 0);
  const id = /^[a-z0-9]{16,40}$/.test(body.rid || '') ? 'w-' + (await sha(JSON.stringify([body.rid, name, digits, via, msg, dm, items.map((x) => [x.a, x.l, x.q, x.p]), tot, usd]))).slice(0, 12)
    : ts.toISOString().replace(/[-:T]/g, '').slice(2, 12) + '-' + Math.random().toString(36).slice(2, 5);
  if (id[0] === 'w' && await env.VIZ.get('lead:' + id)) return json(o, { ok: 1, id });
  const n = +(await env.VIZ.get(rk) || 0);
  if (n >= 6) return json(o, { error: 'limit' }, 429);
  const L = { id, t: ts.toISOString(), name, phone, via, msg, items,
    tot, usd, dm, page: clean(body.page, 200), cc: (req.cf && req.cf.country) || '' };
  try { await env.VIZ.put('lead:' + id, JSON.stringify(L), { metadata: { t: L.t } }); }
  catch (e) { if (!(await env.VIZ.get('lead:' + id).catch(() => null))) return json(o, { error: 'storage' }, 503); }   // KV не пише той самий ключ двічі за секунду: запис уже є
  try { await kvPut(env, 'leadnew', String(+(await env.VIZ.get('leadnew') || 0) + 1)); } catch (_) {}   // заявку вже збережено: далі помилок людині не показуємо
  await kvPut(env, rk, String(n + 1), { expirationTtl: 7200 });
  await notifyOnce(env, L, ctx);
  return json(o, { ok: 1, id });
}
// Статистика сайту (Google Analytics) — лише власник. Дані в KV ключ 'stats' щоранку кладе stats.mjs (з 28.12.2026).
async function stats(body, req, env, o) {
  const role = await member(env, body.code);
  if (!role) return json(o, { error: 'code' }, 403);
  if (role.role !== 'owner') return json(o, { role: role.role, stats: null });
  return json(o, { role: role.role, stats: await env.VIZ.get('stats', 'json') });
}

async function leads(body, req, env, o) {
  const role = await member(env, body.code);
  if (!role) return json(o, { error: 'code' }, 403);
  if (role.role === 'agent') return json(o, { role: role.role, leads: null });   // агент у Китаї не бачить контактів клієнтів
  if (body.count) return json(o, { n: +(await env.VIZ.get('leadnew') || 0) });
  if (body.take && /^[\w-]{6,30}$/.test(body.take)) {   // менеджер переносить заявку в CRM: двоє одночасно не створять двох угод
    const L = await env.VIZ.get('lead:' + body.take, 'json');
    if (!L || (L.kind === 'designer' && !['owner', 'mgr'].includes(role.role))) return json(o, { error: 'role' }, 403);
    return json(o, { take: L.st ? 'done' : await first(env, 'lm:' + body.take, clean(body.tk, 40) || undefined, 300) ? 'ok' : 'busy' });
  }
  if (body.done && /^[\w-]{6,30}$/.test(body.done)) {
    const L = await env.VIZ.get('lead:' + body.done, 'json');
    if (L) {
      if(L.kind==='designer'&&!['owner','mgr'].includes(role.role))return json(o,{error:'role'},403);
      const was = L.st || ''; L.st = body.st === 'new' ? '' : 'done'; L.by = role.n || role.role; await env.VIZ.put('lead:' + body.done, JSON.stringify(L), { metadata: { t: L.t } });
      if (was !== L.st) await kvPut(env, 'leadnew', String(Math.max(0, +(await env.VIZ.get('leadnew') || 0) + (L.st ? -1 : 1))));
    }
  }
  const del = body.del ? String(body.del) : '';   // видалити назавжди (25.12.2026) — лише власник, не ШІ-код
  if (del) {
    if (role.role !== 'owner' || role.ai) return json(o, { error: 'role' }, 403);
    if (!/^(?:\d{10}-[a-z0-9]{1,3}|p-[0-9a-f]{24}|w-[0-9a-f]{12})$/.test(del)) return json(o, { error: 'bad' }, 400);
    await env.VIZ.delete('lead:' + del); await env.VIZ.delete('lt:' + del);
  }
  const general=(await env.VIZ.list({prefix:'lead:',limit:1000})).keys.filter(k=>!k.name.startsWith('lead:p-'));
  const allowPartner=['owner','mgr'].includes(role.role);
  const partner=allowPartner?(await env.VIZ.list({prefix:'lead:p-',limit:1000})).keys:[];
  const order=k=>k.metadata&&k.metadata.t?String(k.metadata.t).replace(/[-:T]/g,'').slice(2,12):k.name.slice(5,15);
  const ks=general.concat(partner).filter(k=>k.name!=='lead:'+del).sort((a,b)=>order(b).localeCompare(order(a))||b.name.localeCompare(a.name)).slice(0,60);
  const out=(await Promise.all(ks.map(k=>env.VIZ.get(k.name,'json')))).filter(x=>x&&(allowPartner||x.kind!=='designer')).map(x=>{if(x.kind!=='designer')return x;const {fingerprint,...data}=x;return data;});
  await notDelivered(env,out);   // nt:1 — Telegram не прийняв сповіщення
  const nn=out.filter(x=>!x.st).length;if(allowPartner&&nn!==+(await env.VIZ.get('leadnew')||0))await kvPut(env,'leadnew',String(nn));
  return json(o, { role: role.role, leads: out });
}

export default {
  async scheduled(ev, env) { await resendMissed(env, (text, st) => tg(env, text, st), anyText); },
  async fetch(req, env, ctx) {
    const o = req.headers.get('Origin') || '';
    if (req.method === 'OPTIONS') return new Response(null, { headers: cors(o) });
    if(req.method==='GET'&&new URL(req.url).pathname==='/partner-health'){
      if(!ORIGINS.includes(o))return json(o,{error:'origin'},403);
      const ready=env.PARTNER_NATIVE_ENABLED==='1'&&!!env.VIZ&&(env.PARTNER_RATE_REQUIRED!=='1'||!!env.PARTNER_RATE);
      const res=json(o,{ready},ready?200:503);res.headers.set('Cache-Control','no-store');return res;
    }
    if (req.method === 'GET' && new URL(req.url).pathname === '/stats-health') return statsHealth(env);
    if (req.method === 'GET' && new URL(req.url).pathname === '/tg-health') return tgHealth(env);
    const ga = ['GET', 'POST'].includes(req.method) && new URL(req.url).pathname.match(/^\/stats-ga4\/([\w-]{40,60})$/);
    if (ga) return statsIngest(req, env, ga[1], sha);
    if (req.method !== 'POST') return json(o, { error: 'method' }, 405);
    if (new URL(req.url).pathname === '/site-signal') return siteSignal(req, env, tg);
    if (!ORIGINS.includes(o)) return json(o, { error: 'origin' }, 403);

    const path = new URL(req.url).pathname;
    if (path === '/partner-lead') {
      if(env.PARTNER_NATIVE_ENABLED!=='1')return json(o,{error:'disabled'},503);
      if(env.PARTNER_RATE_REQUIRED==='1'&&!env.PARTNER_RATE)return json(o,{error:'unavailable'},503);
      if(env.PARTNER_RATE){const ip=req.headers.get('CF-Connecting-IP');if(!ip)return json(o,{error:'client'},400);
        try{if(!(await env.PARTNER_RATE.limit({key:await sha(ip)})).success)return json(o,{error:'limit'},429);}catch(_){return json(o,{error:'unavailable'},503);}}
      if(Number(req.headers.get('Content-Length')||0)>8192)return json(o,{error:'size'},413);
      let b;try{const raw=await req.text();if(new TextEncoder().encode(raw).length>8192)return json(o,{error:'size'},413);b=JSON.parse(raw);}catch(_){return json(o,{error:'bad'},400);}
      const result=await partnerIntake(b,req,env);if(result.lead)await notifyOnce(env,result.lead,ctx);return json(o,result.data,result.status);
    }
    let body; try { body = await req.json(); } catch (_) { return json(o, { error: 'bad' }, 400); }
    if (path === '/locate') { try { return await locate(body, req, env, o); } catch (e) { return json(o, { error: 'locate', detail: String(e && e.message || e).slice(0, 300) }, 500); } }
    if (path === '/match') { try { return await match(body, req, env, o); } catch (e) { return json(o, { error: 'match' }, 500); } }
    if (path === '/mgr') return mgr(body, req, env, o);
    if (path === '/lead') return lead(body, req, env, o, ctx);
    if (path === '/leads') return leads(body, req, env, o);
    if (path === '/team') return team(body, req, env, o);
    if (path === '/stats') return stats(body, req, env, o);
    const items = (Array.isArray(body.items) ? body.items : [])
      .filter((x) => x && ART.test(String(x.a || '')))
      .slice(0, MAX_ITEMS)
      .map((x) => ({ a: String(x.a), n: String(x.n || '').slice(0, 80), c: String(x.c || '').slice(0, 40), s: String(x.s || '').slice(0, 80) }));
    if (items.length < 1) return json(o, { error: 'empty' }, 400);
    const style = STYLES[body.style] ? body.style : 'living';

    // ліміти: на людину (IP, 30 днів) і загальний на день — щоб не перевищити бюджет
    const ip = req.headers.get('CF-Connecting-IP') || 'x';
    const day = new Date().toISOString().slice(0, 10);
    const perUser = +(env.PER_USER || 3), cap = +(env.DAILY_CAP || 40);
    const uKey = 'u:' + ip, gKey = 'g:' + day;
    const used = +(await env.VIZ.get(uKey) || 0), today = +(await env.VIZ.get(gKey) || 0);
    if (used >= perUser) return json(o, { error: 'limit', left: 0 }, 429);
    if (today >= cap) return json(o, { error: 'busy' }, 503);

    // Безкоштовно (07.12.2026): Cloudflare Workers AI, FLUX.2 klein 4B — 10 000 «нейронів» на день без оплати.
    // Модель бере до 4 фото-референсів, кожне менше 512×512 — тому фото зменшуємо через безкоштовний проксі wsrv.nl.
    if ((env.PROVIDER || 'cf') === 'cf' && env.AI) {
      const form = new FormData(), used4 = [];
      // фото моделі на білому фоні (catalog/vzref.json, scripts/vzref.py) — так ШІ не копіює чужий інтер'єр із фото
      let ref = {};
      try { const rr = await fetch(`${SITE}/catalog/vzref.json`, { cf: { cacheTtl: 3600 } }); if (rr.ok) ref = await rr.json(); } catch (_) {}
      for (const it of items) {
        if (used4.length >= 4) break;
        const src = `${SITE}/catalog/img/` + (ref[it.a] ? ref[it.a].split('/').map(encodeURIComponent).join('/') : `${encodeURIComponent(it.a)}.jpg`);
        let r = await fetch(`https://wsrv.nl/?url=${encodeURIComponent(src)}&w=500&h=500&fit=inside&output=jpg&q=88`, { cf: { cacheTtl: 86400 } }).catch(() => null);
        if (!r || !r.ok) r = await fetch(src, { cf: { cacheTtl: 86400 } }).catch(() => null);
        if (!r || !r.ok) continue;
        form.append('input_image_' + used4.length, new Blob([await r.arrayBuffer()], { type: 'image/jpeg' }));
        it.i = used4.length; used4.push(it);
      }
      if (!used4.length) return json(o, { error: 'img' }, 502);
      form.append('prompt', kleinPrompt(used4, style));
      form.append('width', '1280'); form.append('height', '960');
      const fr = new Response(form);
      let out;
      try {
        out = await env.AI.run('@cf/black-forest-labs/flux-2-klein-4b', { multipart: { body: fr.body, contentType: fr.headers.get('content-type') } });
      } catch (e) { return json(o, { error: 'ai', detail: String(e && e.message || e).slice(0, 300) }, 502); }
      const img = out && (out.image || (out.result && out.result.image));
      if (!img) return json(o, { error: 'ai', detail: 'no image' }, 502);
      await kvPut(env, uKey, String(used + 1), { expirationTtl: 30 * 86400 });
      await kvPut(env, gKey, String(today + 1), { expirationTtl: 3 * 86400 });
      return new Response(JSON.stringify({ data: [{ b64_json: img, media_type: 'image/jpeg' }], used: used4.map((x) => x.a) }),
        { headers: { 'Content-Type': 'application/json', 'X-Viz-Left': String(perUser - used - 1), 'Access-Control-Expose-Headers': 'X-Viz-Left', ...cors(o) } });
    }

    // OpenRouter (платно, лише якщо PROVIDER=openrouter): фото передаємо посиланнями
    if (env.OPENROUTER_API_KEY && env.PROVIDER === 'openrouter') {
      const refs = items.map((it, i) => { it.i = i + 1; return { type: 'image_url', image_url: { url: `${SITE}/catalog/img/${encodeURIComponent(it.a)}.jpg` } }; });
      const r = await fetch('https://openrouter.ai/api/v1/images', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + env.OPENROUTER_API_KEY, 'HTTP-Referer': SITE, 'X-Title': 'Accenter' },
        body: JSON.stringify({ model: env.OR_MODEL || 'google/gemini-3-pro-image', prompt: buildPrompt(items, style), input_references: refs, aspect_ratio: '4:3', resolution: '1K' }),
      });
      if (!r.ok) return json(o, { error: 'ai', status: r.status, detail: (await r.text()).slice(0, 300) }, 502);
      await kvPut(env, uKey, String(used + 1), { expirationTtl: 30 * 86400 });
      await kvPut(env, gKey, String(today + 1), { expirationTtl: 3 * 86400 });
      return new Response(r.body, { headers: { 'Content-Type': 'application/json', 'X-Viz-Left': String(perUser - used - 1), 'Access-Control-Expose-Headers': 'X-Viz-Left', ...cors(o) } });
    }

    // фото моделей з сайту (прямий Gemini API)
    const parts = [];
    for (const [i, it] of items.entries()) {
      const r = await fetch(`${SITE}/catalog/img/${encodeURIComponent(it.a)}.jpg`, { cf: { cacheTtl: 86400 } });
      if (!r.ok) continue;
      parts.push({ inline_data: { mime_type: 'image/jpeg', data: b64(await r.arrayBuffer()) } });
      it.i = parts.length;
    }
    if (!items.some((x) => x.i)) return json(o, { error: 'img' }, 502);
    const prompt = buildPrompt(items.filter((x) => x.i), style);
    parts.push({ text: prompt });

    const model = env.MODEL || 'gemini-3-pro-image';
    const g = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'x-goog-api-key': env.GEMINI_API_KEY },
      body: JSON.stringify({
        contents: [{ role: 'user', parts }],
        generationConfig: { responseModalities: ['IMAGE'], imageConfig: { aspectRatio: '4:3', imageSize: '1K' } },
      }),
    });
    if (!g.ok) return json(o, { error: 'ai', status: g.status, detail: (await g.text()).slice(0, 300) }, 502);

    await kvPut(env, uKey, String(used + 1), { expirationTtl: 30 * 86400 });
    await kvPut(env, gKey, String(today + 1), { expirationTtl: 3 * 86400 });
    // відповідь Google віддаємо потоком без розбору (економія CPU на безкоштовному тарифі); зображення дістає сайт
    return new Response(g.body, { headers: { 'Content-Type': 'application/json', 'X-Viz-Left': String(perUser - used - 1), 'Access-Control-Expose-Headers': 'X-Viz-Left', ...cors(o) } });
  },
};
