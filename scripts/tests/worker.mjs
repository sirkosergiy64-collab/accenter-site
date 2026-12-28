/* Сервер заявок: збереження, сповіщення, повтори без дублів. Запуск: node scripts/tests/worker.mjs */
import fs from 'node:fs'; import vm from 'node:vm';
import { ROOT, backend, checker } from './env.mjs';
const b = await backend(), ok = checker('сервер');
const post = async (p, o, h) => { const r = await b.call(p, { body: typeof o === 'string' ? o : JSON.stringify(o), headers: h }); return [r.status, await r.json().catch(() => null)]; };
const long = 'Дуже довга назва розміру з трьома частинами 240×100×75 см, стільниця кераміка, основа латунь' + ', горіх темний'.repeat(4);
const L = { name: 'TEST кошик', phone: '+380000000000', via: 'Дзвінок', msg: 'коментар', agree: 1, rid: 'abcdefgh12345678', tot: 'від 198 880 ₴', dm: 'морем', page: 'https://accenter.agency/catalog/?fav',
  items: [{ a: 'SB-01001', n: 'Комод Мілано', l: '160 см', q: 2, p: 'від 72 320 ₴ за шт.' }, { a: 'CT-01001', n: 'Стіл', l: long, q: 1, p: '47 460 ₴' }] };
let r = await post('/lead', L), x = (await b.leads())[0];
ok('заявку збережено, людина бачить «отримано»', r[0] === 200 && r[1].ok);
ok('у панелі всі моделі, розміри, кількість, сума, доставка, контакти', x.items.length === 2 && x.items[0].l === '160 см' && x.items[0].q === 2 && x.items[1].l === long && x.tot === L.tot && x.dm === 'морем' && x.phone === L.phone && x.msg === L.msg, x);
ok('у Телеграм пішло одне повідомлення з кількістю й сумою', b.tgSent.length === 1 && /SB-01001.*160 см ×2 — від 72 320 ₴ за шт\./.test(b.tgSent[0]) && b.tgSent[0].includes('Разом: від 198 880 ₴') && b.tgSent[0].includes('морем'), b.tgSent);
const again = await post('/lead', L);
ok('та сама спроба ще раз: той самий номер, без другої заявки й сповіщення', again[1].id === r[1].id && (await b.leads()).length === 1 && b.tgSent.length === 1, again);
await post('/lead', { ...L, rid: 'zzzzzzzz12345678' });
ok('нова спроба: нова заявка', (await b.leads()).length === 2);
await post('/lead', { ...L, rid: undefined });
ok('без номера спроби (стара сторінка з кешу) працює', (await b.leads()).length === 3);
ok('без телефону не приймає', (await post('/lead', { ...L, rid: 'yyyyyyyy12345678', phone: '1' }))[0] === 400);
ok('без згоди не приймає', (await post('/lead', { ...L, rid: 'yyyyyyyy12345678', agree: 0 }))[0] === 400);
b.reset(); b.tg.mode = 'down';
r = await post('/lead', L);
ok('Телеграм лежить: заявку збережено', r[1].ok && (await b.leads()).length === 1);
b.age(5); await b.cron();
ok('повтор теж не дійшов: у панелі мітка, лічильник недоставлених 1', (await b.leads())[0].nt === 1 && (await (await b.call('/tg-health', { method: 'GET' })).json()).undelivered === 1);
b.tg.mode = 'ok'; await b.cron(); await b.cron();
ok('Телеграм ожив: рівно одне повідомлення, заявка одна', b.tgSent.length === 1 && /^🔁 Повторно/.test(b.tgSent[0]) && (await b.leads()).length === 1, b.tgSent);
b.reset();
const P = { requestId: crypto.randomUUID(), name: 'TEST дизайнер', phone: '+380000000000', city: 'Львів', role: 'designer', segment: 'premium', interests: ['soft'], operationalConsent: true, marketingConsent: false, attribution: {} };
r = await post('/partner-lead', P); await post('/partner-lead', P);
ok('анкета двічі з тим самим номером: одна заявка, одне сповіщення', r[1].committed && (await b.leads()).length === 1 && b.tgSent.length === 1);
b.reset(); P.requestId = crypto.randomUUID();
await Promise.all([1, 2, 3].map(() => post('/partner-lead', P)));
ok('три анкети одночасно: одна заявка, одне сповіщення', (await b.leads()).length === 1 && b.tgSent.length === 1, b.tgSent.length);
b.reset(); r = await Promise.all([1, 2, 3].map(() => post('/lead', L)));
ok('три однакові заявки одночасно: один запис, одне сповіщення, той самий номер', (await b.leads()).length === 1 && b.tgSent.length === 1 && new Set(r.map((y) => y[1].id)).size === 1, [r, b.tgSent.length]);
await post('/lead', { ...L, phone: '+380501112233', items: [{ ...L.items[0], q: 3 }] });
x = await b.leads(); ok('виправили телефон і кількість після обриву: нові дані в панелі й у Телеграмі', x.some((y) => y.phone === '+380501112233' && y.items[0].q === 3) && b.tgSent.some((t) => t.includes('+380501112233') && t.includes('×3')), x);
b.reset(); const T1 = { ...L, tot: '85 880 ₴', usd: 1900, items: [{ a: 'SB-02008', n: 'Буфет Турин', l: '160 см', q: 1, p: '85 880 ₴' }] }, T2 = { ...T1, tot: '86 000 ₴', usd: 1903, items: [{ ...T1.items[0], p: '86 000 ₴' }] };
await post('/lead', T1); r = await post('/lead', T2); await post('/lead', T2); x = await b.leads();
ok('ціна змінилась після обриву: клієнтові підтверджено саме нову, стара теж ціла, повтор без дубля', x.length === 2 && (x.find((y) => y.id === r[1].id) || {}).usd === 1903 && x.find((y) => y.id === r[1].id).items[0].p === '86 000 ₴' && x.some((y) => y.usd === 1900), x);
/* два регіони Cloudflare: кожен бачить лише свої записи, спільне сховище лишає останній (модель Dot) */
{ const far = async (path, bodies) => { const end = new Map(), out = [];
    for (const d of bodies) { b.reset(); const y = await post(path, d); out.push(y); for (const [k, v] of b.m) if (k.startsWith('lead:')) end.set(k, JSON.parse(v)); } return [out, [...end.values()]]; };
  let [o, e] = await far('/lead', [L, { ...L, phone: '+380501112233' }]); ok('два регіони, виправлений телефон у заявці: обидва записи цілі', o.every((y) => y[1].ok) && e.length === 2 && new Set(e.map((y) => y.phone)).size === 2, e);
  [o, e] = await far('/partner-lead', [P, { ...P, phone: '+380501112233' }]); ok('два регіони, той самий номер анкети з іншим телефоном: обидві цілі, різні номери', o.every((y) => y[1].committed) && e.length === 2 && o[0][1].id !== o[1][1].id, [o, e]);
  [o, e] = await far('/lead', [L, L]); ok('два регіони, та сама заявка: запис один', e.length === 1 && o[0][1].id === o[1][1].id, e); }
b.reset(); const many = (n) => ({ ...L, items: Array.from({ length: n }, (_, i) => ({ a: 'SB-0' + (1000 + i), n: 'Комод із довгою назвою', l: long, q: 1, p: 'від 72 320 ₴' })) });
await post('/lead', many(41)); x = (await b.leads())[0];
ok('41 позиція: у панелі всі 41, повідомлення в межах Телеграму й каже, що список довший', x.items.length === 41 && b.tgSent[0].length <= 4096 && /і ще \d+ поз\./.test(b.tgSent[0]) && b.tgSent[0].includes('Разом'), [x.items.length, b.tgSent[0].length]);
r = await post('/lead', many(201)); ok('понад 200 позицій: відмова, а не тихе обрізання', r[0] === 400 && r[1].error === 'many' && (await b.leads()).length === 1, r);

/* заявка → угода: справжній код офісу (office/index.html) із підставною таблицею */
const html = fs.readFileSync(ROOT + 'office/index.html', 'utf8'), src = html.slice(html.indexOf('async function confirmPartnerDone('), html.indexOf('function drawCrm()'));
const F = { id: 0, created: 1, client: 2, contact: 3, channel: 4, type: 5, req: 6, src: 7, models: 8, sum: 9, status: 13, next: 14, date: 15, who: 16, ship: 17, city: 18, note: 20 };
const sheet = [], manager = async () => {   // кожен менеджер має свою сторінку, таблиця спільна
  const c = { LEADS: await b.leads(), W: 32, F, window: {}, ME: () => ({ n: 'Т' }), T0: new Date(), toIso: (y) => y, DB: { deals: { rows: [] } }, S: { code: 'TEST-OWNR' }, can: () => true, byPhone: () => '', said: [], fail: 0, Set, Math,
    office: async (act, d) => { await new Promise((y) => setTimeout(y, 60)); if (act === 'boot') return { deals: { rows: sheet.slice() } }; const v = d.deal.v.slice(); v[0] = 'CRM-' + (sheet.length + 1); sheet.push({ v }); if (c.fail) { c.fail = 0; throw { code: 'net' }; } return { deal: { v } }; },
    worker: async (path, d) => ({ j: (await post(path, d))[1] }), drawLeads() {}, drawCrm() {}, opened: [], openDeal: (y) => c.opened.push(y), errText: () => 'помилка' };
  c.alert = (y) => c.said.push(y); vm.createContext(c); vm.runInContext(src, c); return c;
};
b.reset(); await post('/lead', { ...L, usd: 4400 }); const id = (await b.leads())[0].id;
let m1 = await manager(), m2 = await manager();
await Promise.all([m1.leadToDeal(id, {}), m1.leadToDeal(id, {}), m2.leadToDeal(id, {})]);
ok('подвійний дотик і два менеджери одночасно: одна угода', sheet.length === 1 && m1.said.length + m2.said.length === 1, [sheet.length, m1.said, m2.said]);
ok('сума угоди в доларах, гривнева лишилась у примітці', sheet[0].v[F.sum] === '4400' && sheet[0].v[F.note].includes('від 198 880 ₴ ($4400)'), sheet[0].v);
m2 = await manager(); m2.LEADS.forEach((y) => { y.st = ''; }); await m2.leadToDeal(id, {}); ok('уже перенесену заявку вдруге не переносить, а відкриває її угоду', sheet.length === 1 && m2.opened[0] === 'CRM-1', [m2.said, m2.opened]);
{ const w = m2.worker; m2 = await manager(); m2.LEADS.forEach((y) => { y.st = ''; }); m2.worker = async (p, d) => d.take ? { j: { take: 'ok' } } : w(p, d);   // інший регіон ще не бачить мітки першого менеджера
  await m2.leadToDeal(id, {}); ok('мітка між регіонами запізнилась: другої угоди все одно нема, бо список угод свіжий', sheet.length === 1 && m2.opened[0] === 'CRM-1', [sheet.length, m2.opened]); }
sheet.length = 0; b.reset(); await post('/lead', { ...L, tot: '$4 400' }); m1 = await manager(); m1.fail = 1; const id2 = m1.LEADS[0].id;
await m1.leadToDeal(id2, {}); await m1.leadToDeal(id2, {}); ok('таблиця записала, а відповідь загубилась: повтор знаходить угоду', sheet.length === 1 && m1.said.length === 1, [sheet.length, m1.said]);
ok('стара заявка без суми в доларах: сума зі знака $', sheet[0].v[F.sum] === '4400', sheet[0].v[F.sum]);
process.exit(ok.end() ? 1 : 0);
