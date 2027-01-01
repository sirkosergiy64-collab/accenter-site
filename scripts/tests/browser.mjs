/* Шлях клієнта у справжньому браузері на копії сайту. Адреса accenter.agency підміняється файлами репозиторію, сервер заявок
   і Телеграм підставні, Google, Meta й tawk.to відрізані: справжніх заявок, конверсій і повідомлень немає.
   Запуск: node scripts/tests/browser.mjs desktop|mobile|iphone|scan [папка для знімків]   (потрібен playwright) */
import fs from 'node:fs';
import { chromium, webkit, devices } from 'playwright';
import { ROOT, backend, checker } from './env.mjs';
const [, , KIND = 'desktop', SHOTS = ''] = process.argv, SITE = 'https://accenter.agency';
const ok = checker(KIND), b = await backend();
const DATA = JSON.parse(fs.readFileSync(ROOT + 'catalog/data.json')), RATE = JSON.parse(fs.readFileSync(ROOT + 'catalog/rates.json')).USD;
const by = (a) => DATA.find((d) => d.a === a), uah = (v) => Math.round(v * RATE / 10) * 10, num = (t) => +String(t).replace(/\D/g, '');
const br = await (KIND === 'iphone' ? webkit : chromium).launch();
const opt = KIND === 'mobile' ? devices['Pixel 7'] : KIND === 'iphone' ? devices['iPhone 14'] : { viewport: { width: 1400, height: 900 } };
const MIME = { html: 'text/html; charset=utf-8', js: 'text/javascript', mjs: 'text/javascript', css: 'text/css', json: 'application/json', jpg: 'image/jpeg', png: 'image/png', svg: 'image/svg+xml', txt: 'text/plain', pdf: 'application/pdf', webmanifest: 'application/json' };

let last, data = DATA, drop = 0;   // drop: скільки відповідей сервера «загубити» після збереження
async function client(ls = {}) {
  const c = await br.newContext({ ...opt, serviceWorkers: 'block', locale: 'uk-UA' });
  await c.route('**/*', async (rt) => {
    const rq = rt.request(), u = new URL(rq.url());
    if (u.hostname.endsWith('.workers.dev')) {
      if (rq.method() === 'OPTIONS') { const r = await b.call(u.pathname, { method: 'OPTIONS' }); return rt.fulfill({ status: 200, headers: Object.fromEntries(r.headers) }); }
      const r = await b.call(u.pathname, { method: rq.method(), body: rq.postData() || undefined, headers: { Origin: SITE } });
      if (drop && /^\/(partner-)?lead$/.test(u.pathname)) { drop--; return rt.abort(); }
      return rt.fulfill({ status: r.status, headers: Object.fromEntries(r.headers), body: await r.text() });
    }
    if (u.hostname === 'connect.facebook.net') return rt.fulfill({ contentType: 'text/javascript', body: 'window.FB=window.fbq.queue.map(a=>[].slice.call(a));window.fbq.callMethod=function(){window.FB.push([].slice.call(arguments))};' });
    if (u.origin !== SITE) return rt.abort();
    if (u.pathname === '/catalog/data.json' && data !== DATA) return rt.fulfill({ contentType: MIME.json, body: JSON.stringify(data) });
    let f = ROOT + decodeURIComponent(u.pathname).replace(/^\//, ''); if (f.endsWith('/')) f += 'index.html';
    if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) return /\.(jpg|png|webp)$/.test(f) ? rt.fulfill({ contentType: 'image/svg+xml', body: '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"><rect width="8" height="8" fill="#ddd"/></svg>' }) : rt.fulfill({ status: 404, body: '' });
    return rt.fulfill({ contentType: MIME[f.split('.').pop()] || 'application/octet-stream', body: fs.readFileSync(f) });
  });
  await c.addInitScript((s) => { if (location.hostname === 'accenter.agency' && !sessionStorage.seed) { sessionStorage.seed = 1; for (const k in s) localStorage.setItem(k, JSON.stringify(s[k])); } }, ls);
  const p = last = await c.newPage(); p.errs = []; p.on('pageerror', (e) => p.errs.push(e.message)); p.setDefaultTimeout(15000);
  return p;
}
const go = async (p, u) => { await p.goto(SITE + u, { waitUntil: 'load' }); if (u.startsWith('/catalog/?') || u === '/catalog/') await ready(p); };
const ready = (p) => p.waitForFunction(() => document.querySelector('.fvi,.sth,article.c.t,#favp'));
const cart = async (p) => { await go(p, '/catalog/?fav'); return rows(p); };
const rows = (p) => p.$$eval('.fvi', (x) => x.map((f) => ({ a: f.dataset.a, s: f.querySelector('.fvs') ? f.querySelector('.fvs').value : (f.querySelectorAll('.fva')[1] || {}).textContent || '', c: f.querySelector('.fvc') ? f.querySelector('.fvc').value : '', q: +(f.querySelector('.fvq span') || {}).textContent, pr: (f.querySelector('.fvpr') || {}).textContent || '', w: (f.querySelector('.fvw') || {}).textContent || '' })));
const total = async (p) => num((await p.$('.ftot b')) ? await p.textContent('.ftot b') : '0');
const card = (p, a) => go(p, `/catalog/m/${a}/`);
const pick = (p, k, t) => p.locator(`.vsel[data-k="${k}"] button`, { hasText: new RegExp('^' + t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '$') }).click();
const on = (p, k) => p.textContent(`.vsel[data-k="${k}"] button.on`);
const ev = (p) => p.evaluate(() => (window.dataLayer || []).map((x) => x.event ? 'dl:' + x.event : x[0] === 'event' ? (x[1] === 'conversion' ? 'ads:' + x[2].send_to : 'ga:' + x[1]) : '').filter(Boolean));
const shot = async (p, n) => { if (SHOTS) { fs.mkdirSync(SHOTS, { recursive: true }); await p.waitForTimeout(900); const i = await p.screenshot({ path: `${SHOTS}/${KIND}-${n}.jpg`, type: 'jpeg', quality: 60, scale: KIND === 'desktop' ? 'css' : 'device' }); if (process.env.SHOT_LOG) console.log(`ЗНІМОК ${KIND}-${n} ${i.toString('base64')}`); } };
const T = {};

T['розмір не підміняється (пункт 1 аудиту)'] = async () => {
  const p = await client(), W = [['SB-01001', '160 см', 1], ['SB-02006', '160×40×90 см', 2], ['CT-01001', '120×120×30 см', 2]];
  for (const [a, s] of W) { await card(p, a); await pick(p, 'i', s); await p.click('.mfav'); }
  let r = await cart(p); const want = W.map((x) => x[0] + x[1]).sort().join(), got = (r) => r.map((x) => x.a + x.s).sort().join(), t0 = await total(p);
  ok('три моделі лежать із вибраним розміром', got(r) === want, r);
  ok('сума морем збігається з цінами каталогу', t0 === W.reduce((t, [a, , i]) => t + uah(by(a).ps[i][0]), 0), t0);
  for (const [a, s] of W) {
    await card(p, a); await p.goto(SITE + '/catalog/?fav'); await ready(p);
    await p.click(`.fvi[data-a="${a}"] .fvx`); await p.goBack({ waitUntil: 'load' });
    ok(`${a}: прибрали, «Назад», на картці далі ${s}`, await on(p, 'i') === s && /\+ У кошик/.test(await p.textContent('.mfav')), await on(p, 'i'));
    await p.click('.mfav');
  }
  r = await cart(p); ok('додали знову: ті самі розміри й сума', got(r) === want && await total(p) === t0, r);
  await p.click('[data-dm=r]'); const rail = await total(p); ok('сума залізницею за тими самими розмірами', rail === W.reduce((t, [a, , i]) => t + uah(by(a).p[i][1]), 0), rail);
  await p.reload(); await ready(p); ok('після перезавантаження та сама доставка й сума', await total(p) === rail && got(await rows(p)) === want);
  await card(p, 'SB-01001'); await pick(p, 'i', '140 см');
  ok('глянули інший розмір на картці: кошик не змінився', /\+ У кошик/.test(await p.textContent('.mfav')) && got(await cart(p)) === want);
  ok('без помилок на сторінці', !p.errs.length, p.errs); await p.context().close();
};

T['оновлення каталогу не міняє вибраного'] = async () => {
  const p = await client();
  for (const [a, s] of [['SB-01001', '160 см'], ['SB-02006', '160×40×90 см'], ['CT-01001', '120×120×30 см'], ['CN-12007', '']]) { await card(p, a); if (s) await pick(p, 'i', s); await p.click('.mfav'); }
  data = structuredClone(DATA).filter((d) => d.a !== 'CN-12007'); const f = (a) => data.find((d) => d.a === a);
  f('SB-01001').p.unshift(['100 см', 1000, 1000]); f('SB-01001').ps.unshift([900, 900]);            // новий розмір на початку
  f('SB-02006').p.reverse(); f('SB-02006').ps.reverse();                                             // інший порядок
  f('CT-01001').p.pop(); f('CT-01001').ps.pop();                                                     // розміру більше нема
  const r = await cart(p), g = (a) => r.find((x) => x.a === a);
  ok('новий розмір у списку: лишився 160 см', g('SB-01001').s === '160 см' && num(g('SB-01001').pr.split('₴')[0]) === uah(by('SB-01001').ps[1][0]), g('SB-01001'));
  ok('інший порядок: лишився 160 см', g('SB-02006').s === '160×40×90 см' && num(g('SB-02006').pr.split('₴')[0]) === uah(by('SB-02006').ps[2][0]), g('SB-02006'));
  ok('розмір зник: сказано прямо, ціни нема', /120×120×30.*вже нема/.test(g('CT-01001').w) && !g('CT-01001').pr, g('CT-01001'));
  ok('моделі нема: сказано прямо', /вже нема в каталозі/.test(g('CN-12007').w), g('CN-12007'));
  ok('сума лише за чинними варіантами', await total(p) === uah(by('SB-01001').ps[1][0]) + uah(by('SB-02006').ps[2][0]));
  await p.selectOption('.fvi[data-a="CT-01001"] .fvs', '90×90×30 см'); ok('обрали інший розмір: ціна є', num((await rows(p)).find((x) => x.a === 'CT-01001').pr.split('₴')[0]) === uah(by('CT-01001').ps[0][0]));
  data = DATA; await p.context().close();
};

T['старі кошики переносяться'] = async () => {
  const p = await client({ accFav: ['SB-01001', 'SB-02006', 'CT-01001', 'CH-02016'], accFavQ: { 'SB-01001': { i: 1, q: 1 }, 'SB-02006': { i: 7, q: 1 }, 'CH-02016': { i: 1, c: 2, q: 1 }, 'CT-12082': { i: 0, q: 1 } } });
  await go(p, '/'); ok('лічильник у шапці той самий', await p.textContent('#axkn') === '4');
  await card(p, 'SB-01001'); ok('картка знає, що в кошику 160 см', await on(p, 'i') === '160 см' && /✓/.test(await p.textContent('.mfav')));
  await p.route('**/catalog/legacy.json', async (r) => { await new Promise((f) => setTimeout(f, 1500)); await r.fallback(); });   // повільний зв'язок
  await p.addInitScript(() => { window.__ask = false; new MutationObserver(() => { const f = document.querySelector('.fvi[data-a="CH-02016"] .fvw'); if (f && /Оберіть/.test(f.textContent)) window.__ask = true; }).observe(document, { childList: true, subtree: true }); });
  const r = await cart(p), g = (a) => r.find((x) => x.a === a);
  ok('розмір видно одразу, без проміжного «Оберіть»', await p.evaluate(() => window.__ask) === false);
  ok('усі чотири моделі на місці, по одній', r.length === 4 && r.every((x) => x.q === 1), r);
  ok('розмір і колір ті самі', g('SB-01001').s === '160 см' && g('CH-02016').s === by('CH-02016').p[1][0] && g('CH-02016').c === by('CH-02016').o[2], r);
  ok('розмір не вибирали: найдешевший, як у каталозі', g('CT-01001').s === '90×90×30 см');
  ok('невідомий номер: просимо обрати, не підставляємо', /Оберіть розмір/.test(g('SB-02006').w) && !g('SB-02006').pr, g('SB-02006'));
  ok('«Обране» порожнє, старе сховище не стерто', await p.evaluate(() => !localStorage.accLike && JSON.parse(localStorage.accFavQ)['SB-01001'].i === 1));
  await p.reload(); await ready(p); ok('після перезавантаження нічого не подвоїлось', (await rows(p)).length === 4);
  await p.context().close();
};

T['старий вибір розміру після зміни каталогу'] = async () => {
  data = structuredClone(DATA); for (const a of ['SB-01001', 'CH-02016']) { const d = data.find((x) => x.a === a); d.p.reverse(); d.ps.reverse(); d.o.reverse(); }   // порядок у каталозі змінився вже після вибору
  const Q = { 'SB-01001': { i: 1, q: 2 }, 'CH-02016': { i: 1, c: 2, q: 1 }, 'SB-09001': { i: 0, q: 1 } }; let p = await client({ accFav: Object.keys(Q), accFavQ: Q });
  await cart(p); await p.waitForFunction(() => document.querySelector('.fvi[data-a="SB-01001"] .fvs').value === '160 см'); let r = await rows(p), g = (a) => r.find((x) => x.a === a);
  ok('старий кошик, інший порядок: лишився 160 см і кількість', g('SB-01001').s === '160 см' && g('SB-01001').q === 2, r);
  ok('колір теж той самий', g('CH-02016').s === by('CH-02016').p[1][0] && g('CH-02016').c === by('CH-02016').o[2], g('CH-02016'));
  ok('номер означав різне: просимо обрати, ціни нема', /Оберіть розмір/.test(g('SB-09001').w) && !g('SB-09001').pr, g('SB-09001')); await p.context().close();
  p = await client({ accFavQ: { 'SB-01001': { i: 1, q: 1 } } }); await go(p, '/catalog/komody/'); await p.locator('.hf[data-a="SB-01001"]').click(); r = await cart(p); await p.waitForFunction(() => document.querySelector('.fvs').value); r = await rows(p);
  ok('розмір обрано ще на старому сайті, у кошик кладуть із категорії: 160 см', r.length === 1 && r[0].s === '160 см', r); await p.context().close();
  p = await client({ accFavQ: { 'SB-01001': { i: 1, q: 1 } } }); await go(p, '/catalog/'); await p.fill('#q', 'SB-01001'); await p.waitForFunction(() => document.querySelectorAll('#main article').length === 1); await p.locator('article[data-a="SB-01001"] .fav').click(); await p.waitForTimeout(400); r = await cart(p);
  ok('те саме із загального каталогу', r[0].s === '160 см', r); await p.context().close();
  data = DATA; p = await client({ accFavQ: { 'SB-01001': { i: 1, q: 1 } } }); await card(p, 'SB-01001'); await p.waitForFunction(() => document.querySelector('.vsel[data-k="i"] button.on').textContent.trim() === '160 см'); ok('картка показує старий вибір', true); await shot(p, 'kartka-milano');
  ok('без помилок', !p.errs.length, p.errs); await p.context().close();
};

T['кількість, видалення, підсумок'] = async () => {
  const p = await client(); await card(p, 'SB-01001'); await pick(p, 'i', '160 см'); await p.click('.mfav'); await pick(p, 'i', '140 см'); await p.click('.mfav');
  let r = await cart(p); ok('два розміри однієї моделі: два рядки', r.length === 2 && await p.textContent('#axkn') === '2', r);
  const q = (s) => p.locator('.fvi').filter({ has: p.locator(`option[selected][value="${s}"]`) }), sea = by('SB-01001').ps.map((x) => uah(x[0])), rail = by('SB-01001').p.map((x) => uah(x[1]));
  await q('160 см').locator('[data-q="1"]').click(); await q('160 см').locator('[data-q="1"]').click();
  r = await rows(p); ok('3 шт.: ціна за штуку й за рядок', r.find((x) => x.s === '160 см').q === 3 && r.find((x) => x.s === '160 см').pr.replace(/\s/g, '').includes(String(sea[1] * 3)), r);
  ok('разом морем', await total(p) === sea[1] * 3 + sea[0], await total(p));
  const dm = await p.$$eval('.dmt button small', (x) => x.map((y) => +y.textContent.replace(/\D/g, ''))); ok('обидві суми видно на перемикачі', dm[0] === rail[1] * 3 + rail[0] && dm[1] === sea[1] * 3 + sea[0], dm);
  await p.click('[data-dm=r]'); ok('разом залізницею', await total(p) === rail[1] * 3 + rail[0]);
  if (KIND !== 'desktop') { await p.locator('.fvl').scrollIntoViewIfNeeded(); await p.evaluate(() => scrollTo(0, document.querySelector('.fvl').getBoundingClientRect().top + scrollY - 190)); } await shot(p, 'koshyk');
  await p.reload(); await ready(p); ok('кількість пам\'ятається', (await rows(p)).find((x) => x.s === '160 см').q === 3);
  await q('160 см').locator('.fvs').selectOption('140 см'); r = await rows(p); ok('поміняли 160 на 140, що вже є: один рядок, 4 шт.', r.length === 1 && r[0].q === 4, r);
  for (let i = 0; i < 3; i++) await p.click('[data-q="-1"]'); ok('менше однієї не буває', (await rows(p))[0].q === 1 && await p.isDisabled('[data-q="-1"]'));
  await p.click('.fvx'); ok('прибрали останнє: кошик порожній', /Кошик порожній/.test(await p.textContent('#favp')) && await p.isHidden('#axkn'));
  for (const c of ['USD', 'EUR']) { await p.evaluate((c) => localStorage.setItem('accCur', JSON.stringify(c)), c); await card(p, 'CH-02016'); await pick(p, 'i', by('CH-02016').p[1][0]); if (c === 'USD') await p.click('.mfav'); await cart(p); if (c === 'USD') await p.click('[data-q="1"]');
    const u = await p.textContent('.fvpr'), m = u.match(/[$€][\d\s\u00a0]+/g).map(num); ok(`${c}: рядок = ціна × 2 = разом`, m[1] * 2 === m[0] && m[0] === await total(p), u); }
  ok('без помилок', !p.errs.length, p.errs); await p.context().close();
};

T['«Обране» окремо від кошика'] = async () => {
  const p = await client(); await go(p, '/catalog/komody/');
  const H = (a) => p.locator(`.hl[data-a="${a}"], .hl[data-l="${a}"]`).first();
  await H('SB-01001').click(); ok('сердечко в категорії: в обраному 1, кошик порожній', await p.textContent('.axh2 span') === '1' && await p.isHidden('#axkn') && await H('SB-01001').getAttribute('aria-pressed') === 'true');
  await p.locator('.hf[data-a="SB-01001"]').click(); ok('кошик окремо', await p.textContent('#axkn') === '1' && await p.textContent('.axh2 span') === '1'); await shot(p, 'katehoriia');
  await card(p, 'CH-02016'); await H('CH-02016').click(); ok('сердечко на картці', await p.textContent('.axh2 span') === '2' && /\+ У кошик/.test(await p.textContent('.mfav'))); await shot(p, 'kartka');
  await go(p, '/catalog/'); await p.fill('#q', 'Мілано'); await p.waitForSelector('article[data-a="SB-01001"]'); await shot(p, 'kataloh'); await p.locator('#fbtn').click(); await p.locator('#fpr').scrollIntoViewIfNeeded(); await shot(p, 'filtr'); await p.locator('#fdone').click(); ok('у каталозі сердечко вже стоїть', await H('SB-01001').getAttribute('aria-pressed') === 'true');
  await go(p, '/catalog/?like'); ok('сторінка «Обране»: обидві моделі', (await p.$$eval('#main article', (x) => x.map((y) => y.dataset.a).sort().join())) === 'CH-02016,SB-01001'); await p.waitForTimeout(300); const y = await p.evaluate(() => document.querySelector('#main article').getBoundingClientRect().top / innerHeight); const z = await p.evaluate(() => document.querySelector('#banner').getBoundingClientRect().top - document.querySelector('.bar').getBoundingClientRect().bottom); ok('моделі «Обраного» й заголовок видно одразу', y > 0 && y < 0.7 && z >= -2 && await p.isHidden('#vb'), { y, z }); await shot(p, 'obrane');
  await H('SB-01001').click(); ok('прибрали з обраного: у кошику лишилась', await p.locator('#main article').count() === 1 && await p.textContent('#axkn') === '1');
  await p.locator('article[data-a="CH-02016"] .fav').click(); ok('з обраного в кошик', await p.textContent('#axkn') === '2');
  await p.reload(); await ready(p); ok('після перезавантаження лишаємось в обраному', await p.locator('#main article').count() === 1 && /Обране/.test(await p.textContent('#banner')));
  await H('CH-02016').click(); ok('порожнє «Обране» пояснює, що робити', /В обраному поки нічого/.test(await p.textContent('#main')));
  ok('без помилок', !p.errs.length, p.errs); await p.context().close();
};

T['«Назад» і перезавантаження в каталозі'] = async () => {
  const p = await client(); await go(p, '/catalog/'); await p.fill('#q', 'комод'); await p.waitForTimeout(600);
  const n = await p.locator('#main article').count(); const t = p.locator('#main article').nth(5), a = await t.getAttribute('data-a'); await t.locator('.fav').click();
  await p.locator('#ffab').click(); await p.waitForSelector('.fvi'); ok('кошик має свою адресу', p.url().endsWith('/catalog/?fav'));
  await p.goBack(); await p.waitForSelector('#main article'); ok('«Назад»: той самий пошук і список', await p.inputValue('#q') === 'комод' && await p.locator('#main article').count() >= Math.min(n, 40), await p.locator('#main article').count());
  await p.goForward(); await p.waitForSelector('.fvi'); ok('«Вперед»: знову кошик', (await rows(p))[0].a === a);
  await p.click('.fvx'); await p.goBack(); await p.waitForSelector(`article[data-a="${a}"]`); ok('прибрали й повернулись: кнопка «+ У кошик»', /\+ У кошик/.test(await p.locator(`article[data-a="${a}"] .fav`).textContent()));
  ok('без помилок', !p.errs.length, p.errs); await p.context().close();
};

const fill = async (p, name) => { await p.click('#fsend'); await p.fill('#lf [name=name]', name); await p.fill('#lf [name=phone]', '+38 000 000 00 00'); await p.check('#lf [name=agree]'); };
T['покупець: комод → обране → світло → столик → кошик → заявка → CRM → сповіщення'] = async () => {
  b.reset(); const p = await client(); await go(p, '/');
  await p.click('.axb'); ok('меню відкривається, є «Обране» і «Кошик»', await p.locator('.axp a[href="/catalog/?like"]').isVisible() && await p.locator('.axp a[href="/catalog/?fav"]').isVisible());
  await p.locator('.axp summary', { hasText: 'Корпусні меблі' }).click(); await p.locator('.axp a[href="/catalog/komody/"]').click(); await p.waitForLoadState('load');
  await p.locator('.hl[data-a="SB-01001"]').click(); await p.locator('article.c a[href="/catalog/m/SB-01001/"]').first().click(); await p.waitForURL('**/SB-01001/'); await pick(p, 'i', '160 см'); await p.click('.mfav');
  await go(p, '/catalog/svitylnyky/'); const lamp = await p.locator('.hf').first().getAttribute('data-a'); await p.locator('.hf').first().click();
  await go(p, '/catalog/'); await p.fill('#q', 'CT-01001'); await p.locator('article[data-a="CT-01001"] a.nm').click(); await p.waitForURL('**/CT-01001/'); await pick(p, 'i', '120×120×30 см'); await p.click('.mfav');
  await cart(p); await p.locator('.fvi[data-a="CT-01001"] [data-q="1"]').click(); const tot = await total(p);
  await fill(p, 'TEST покупець'); drop = 1; await p.click('#lfb'); await p.waitForFunction(() => document.getElementById('lfe').textContent); ok('зв\'язок обірвався після збереження: людина бачить, що треба повторити', /Не вдалося/.test(await p.textContent('#lfe')));
  await p.click('#lfb'); await p.waitForSelector('#lfok:not([hidden])'); await shot(p, 'zaiavka');
  const L = await b.leads(), x = L[0], g = (a) => x.items.find((i) => i.a === a);
  ok('у панелі одна заявка попри повтор', L.length === 1, L.length);
  ok('у заявці всі моделі, розміри, кількість', x.items.length === 3 && g('SB-01001').l === '160 см' && g('CT-01001').l === '120×120×30 см' && g('CT-01001').q === 2 && !!g(lamp), x.items);
  ok('сума, доставка й контакти', num(x.tot) === tot && x.dm === 'морем' && x.phone === '+38 000 000 00 00', x);
  ok('одне сповіщення в Телеграм', b.tgSent.length === 1 && b.tgSent[0].includes('×2'), b.tgSent);
  const e = await ev(p); ok('TEST: конверсій нема', e.includes('ga:test_lead') && !e.some((y) => /^ads:|generate_lead|lead_submit/.test(y)), e);
  ok('без помилок', !p.errs.length, p.errs); await p.context().close();
};

T['обрив після збереження: ні дубля, ні втрачених правок'] = async () => {
  const err = (p) => p.waitForFunction(() => document.getElementById('lfe').textContent), done = (p) => p.waitForSelector('#lfok:not([hidden])');
  b.reset(); let p = await client({ accCart: [{ a: 'SB-01001', s: '160 см', c: '', q: 1 }], accFav: ['SB-01001'] }); await cart(p); await fill(p, 'TEST обрив'); await p.fill('#lf [name=msg]', 'під вікно'); drop = 1; await p.click('#lfb'); await err(p);
  await cart(p); await p.click('#fsend'); await p.waitForSelector('#lf:not([hidden])'); ok('після перезавантаження форма пам\'ятає ім\'я, телефон і коментар', await p.inputValue('#lf [name=name]') === 'TEST обрив' && await p.inputValue('#lf [name=msg]') === 'під вікно');
  await p.check('#lf [name=agree]'); await p.click('#lfb'); await done(p); ok('та сама заявка після перезавантаження: одна', (await b.leads()).length === 1 && b.tgSent.length === 1, await b.leads());
  b.reset(); await cart(p); await fill(p, 'TEST правка'); drop = 1; await p.click('#lfb'); await err(p); await p.click('#lfx'); await p.locator('[data-q="1"]').click(); await p.locator('[data-q="1"]').click(); await fill(p, 'TEST правка'); await p.fill('#lf [name=phone]', '+38 050 111 22 33'); await p.click('#lfb'); await done(p);
  let L = await b.leads(); ok('змінили кількість і телефон після обриву: нові дані в панелі й Телеграмі', L.some((x) => x.phone === '+38 050 111 22 33' && x.items[0].q === 3) && b.tgSent.some((t) => t.includes('050 111 22 33') && t.includes('×3')), L); await p.context().close();
  b.reset(); p = await client({ accCart: [{ a: 'SB-01001', s: '160 см', c: '', q: 1 }], accFav: ['SB-01001'] }); await cart(p); const t0 = await total(p); await fill(p, 'TEST ціна'); drop = 1; await p.click('#lfb'); await err(p);
  data = DATA.map((d) => d.a !== 'SB-01001' ? d : { ...d, p: d.p.map((r) => [r[0], r[1] + 30, r[2] + 30, ...r.slice(3)]), ps: d.ps.map((r) => r && [r[0] + 30, r[1] + 30, ...r.slice(2)]) });
  await cart(p); const t1 = await total(p); await fill(p, 'TEST ціна'); await p.click('#lfb'); await done(p); data = DATA; L = await b.leads(); const no2 = (await p.textContent('#lfokm')).match(/w-[0-9a-f]+/);
  ok('ціна змінилась після обриву: під номером, який бачить людина, лежить ціна, яку вона бачила', t1 !== t0 && num((L.find((x) => x.id === (no2 || [])[0]) || {}).tot) === t1 && L.some((x) => num(x.tot) === t0), [t0, t1, no2, L.map((x) => [x.id, x.tot])]); await p.context().close();
  b.reset(); p = await client(); const form = async (ph) => { await card(p, 'SB-01001'); await p.click('.alo'); await p.fill('.alf [name=name]', 'TEST форма'); await p.fill('.alf [name=phone]', ph); await p.click('.alb'); }, no = () => p.waitForFunction(() => /Не вдалося/.test(document.querySelector('.alf').textContent));
  drop = 1; await form('0501112233'); await no(); await form('0501112233'); await p.waitForSelector('.alok:not([hidden])'); ok('форма на картці після перезавантаження: одна заявка', (await b.leads()).length === 1 && b.tgSent.length === 1);
  drop = 1; await form('0502223344'); await no(); await p.fill('.alf [name=phone]', '0503334455'); await p.click('.alb'); await p.waitForSelector('.alok:not([hidden])'); ok('форма на картці: виправлений телефон не губиться', (await b.leads()).some((x) => x.phone === '0503334455'), await b.leads());
  ok('без помилок', !p.errs.length, p.errs); await p.context().close();
};

T['великий кошик'] = async () => {
  const M = (n) => { const A = DATA.slice(0, n).map((d) => ({ a: d.a, s: d.p[0][0], c: d.o.length > 1 ? d.o[0] : '', q: 1 })); return { accCart: A, accFav: A.map((l) => l.a) }; };
  b.reset(); let p = await client(M(41)); await cart(p); const tot = await total(p); await fill(p, 'TEST 41'); await p.click('#lfb'); await p.waitForSelector('#lfok:not([hidden])');
  const x = (await b.leads())[0]; ok('41 модель: у панелі всі 41 і та сама сума', x.items.length === 41 && num(x.tot) === tot && b.tgSent.length === 1, [x.items.length, x.tot, tot]); await p.context().close();
  b.reset(); p = await client(M(201)); await cart(p); await fill(p, 'TEST 201'); await p.click('#lfb'); await p.waitForFunction(() => document.getElementById('lfe').textContent); ok('201 модель: зрозуміла відмова до надсилання', /до 200 позицій/.test(await p.textContent('#lfe')) && !(await b.leads()).length, await p.textContent('#lfe')); await p.context().close();
};

T['справжня заявка рахується рівно раз'] = async () => {
  b.reset(); const p = await client(); await card(p, 'SB-01001'); await p.click('.mfav'); await cart(p); await fill(p, 'Олена'); await p.dblclick('#lfb'); await p.waitForSelector('#lfok:not([hidden])');
  let e = (await ev(p)).filter((x) => /^ads:|generate_lead|lead_submit/.test(x)); ok('кошик: по одній події Ads, GA4 і dataLayer, заявка одна', e.length === 3 && new Set(e).size === 3 && (await b.leads()).length === 1, e);
  await card(p, 'SB-01001'); await p.click('.alo'); await p.fill('.alf [name=name]', 'Тестова Марія'); await p.fill('.alf [name=phone]', '0501112233'); await p.click('.alb'); await p.waitForSelector('.alok:not([hidden])');
  e = (await ev(p)).filter((x) => /^ads:|generate_lead|lead_submit/.test(x)); ok('форма на картці: так само, прізвище «Тестова» не є тестом', e.length === 3 && new Set(e).size === 3, e);
  await go(p, '/'); await p.click('.alo'); await p.fill('.alf [name=name]', 'ТЕСТ форма'); await p.fill('.alf [name=phone]', '0501112233'); await p.click('.alb'); await p.waitForSelector('.alok:not([hidden])');
  e = await ev(p); ok('форма на головній, ТЕСТ: конверсій нема', !e.some((x) => /^ads:|generate_lead|lead_submit|lead_sent/.test(x)), e); await p.context().close();
};

T['гарантійна форма й лічильник чату'] = async () => {
  b.reset(); const p = await client(); await go(p, '/garantiya/'); await p.fill('#rf [name=name]', 'TEST гарантія'); await p.fill('#rf [name=phone]', '0501112233'); await p.fill('#rf [name=ord]', 'SB-01001'); await p.fill('#rf [name=msg]', 'Подряпина на фасаді'); await p.check('#rf [name=agree]'); await p.click('#rf button'); await p.waitForSelector('#rfm.ok');
  const L = await b.leads(); ok('звернення з гарантії: одне в панелі й одне в Телеграмі', L.length === 1 && /ГАРАНТІЯ.*SB-01001.*Подряпина/.test(L[0].msg) && b.tgSent.length === 1 && /Подряпина/.test(b.tgSent[0]), { L, t: b.tgSent });
  ok('це не продаж: конверсій нема', !(await ev(p)).some((x) => /^ads:|generate_lead|lead_submit/.test(x)));
  if (KIND !== 'iphone') { let n = 0; for (const u of ['/', '/catalog/', '/faq/']) { await go(p, u); await p.waitForFunction(() => window.Tawk_API && Tawk_API.onChatStarted, null, { timeout: 15000 }); await p.evaluate(() => Tawk_API.onChatStarted()); n += (await ev(p)).filter((x) => x === 'ga:chat_start').length; } ok('одна розмова в чаті рахується один раз на всіх сторінках', n === 1, n);
    await p.evaluate(() => Tawk_API.onOfflineSubmit({ name: 'TEST чат' })); const t = await ev(p); await p.evaluate(() => Tawk_API.onOfflineSubmit({ name: 'Олена' })); const r = await ev(p); ok('форма чату поза робочим часом: TEST не конверсія, справжня одна', !t.includes('ga:generate_lead') && r.filter((x) => x === 'ga:generate_lead').length === 1, r); }
  await p.context().close();
};

T['дизайнер: анкета → гайд → CRM → сповіщення'] = async () => {
  b.reset(); const send = async (name, meta) => { const p = await client(); await go(p, '/designers/?utm_source=ig&fbclid=TestClickId_12345'); await p.waitForSelector('#partner-submit:not([disabled])');
    await p.fill('#partner-native-form [name=name]', name); await p.fill('#partner-native-form [name=phone]', '+380000000000'); await p.fill('#partner-native-form [name=city]', 'Львів'); await p.selectOption('#partner-native-form [name=role]', 'designer');
    await p.check('[name=operationalConsent]'); if (meta) await p.check('[name=marketingConsent]'); await p.click('#partner-submit'); await p.waitForSelector('#partner-success:not([hidden])'); await p.waitForTimeout(500); return p; };
  let p = await send('TEST дизайнер', true); await p.locator('#partner-success').scrollIntoViewIfNeeded(); await shot(p, 'anketa');
  const href = await p.getAttribute('#partner-success .pn-download', 'href'), pdf = fs.readFileSync(ROOT + href.slice(1)); ok('після анкети є гайд, файл справжній PDF', pdf.subarray(0, 5).toString() === '%PDF-' && pdf.length > 1e5, href);
  const L = await b.leads(); ok('одна заявка дизайнера в панелі', L.length === 1 && L[0].kind === 'designer' && L[0].city === 'Львів' && L[0].attribution.source === 'instagram', L);
  ok('одне сповіщення', b.tgSent.length === 1 && /Анкета дизайнера/.test(b.tgSent[0]));
  let e = await ev(p), fb = await p.evaluate(() => window.FB || null); ok('TEST: ні Ads, ні GA4, ні Meta, навіть зі згодою', !e.some((x) => /^ads:|generate_lead/.test(x)) && !fb, { e, fb }); await p.context().close();
  b.reset(); p = await client(); await go(p, '/designers/'); await p.waitForSelector('#partner-submit:not([disabled])'); await p.fill('#partner-native-form [name=name]', 'TEST правка'); await p.fill('#partner-native-form [name=phone]', '+380000000000'); await p.fill('#partner-native-form [name=city]', 'Львів'); await p.selectOption('#partner-native-form [name=role]', 'designer'); await p.check('[name=operationalConsent]');
  drop = 1; await p.click('#partner-submit'); await p.waitForFunction(() => /Не вдалося/.test(document.body.innerText)); await p.fill('#partner-native-form [name=phone]', '+380501112233'); await p.click('#partner-submit'); await p.waitForSelector('#partner-success:not([hidden])');
  ok('анкета: виправлений після обриву телефон доходить, гайд відкривається', (await b.leads()).some((x) => x.phone === '+380501112233') && b.tgSent.some((t) => t.includes('+380501112233')), await b.leads()); await p.context().close();
  p = await send('Олена', false); e = (await ev(p)).filter((x) => /^ads:|generate_lead/.test(x)); fb = await p.evaluate(() => window.FB || null); ok('справжня без згоди Meta: Ads і GA4 по разу, Meta нічого', e.length === 2 && !fb, { e, fb }); await p.context().close();
  p = await send('Олена', true); fb = await p.evaluate(() => window.FB || null); const lead = (fb || []).filter((x) => x.includes('Lead')); ok('справжня зі згодою: один Lead у Meta', lead.length === 1, fb);
  ok('у Meta не йдуть ім\'я, телефон, місто', !/Олена|380000000|Львів/.test(JSON.stringify(fb)) && !/Олена|380000000|Львів/.test(p.url())); await p.context().close();
};

T['сторінка дизайнерів і облік дій (список від 28.12)'] = async () => {
  b.reset(); let p = await client(); await go(p, '/designers/'); await p.waitForSelector('#partner-submit:not([disabled])');
  const cta = await p.$$eval('main a, header a', (x) => x.filter((e) => /партнер|анкет|гайд/i.test(e.textContent) && e.offsetParent).map((e) => e.getAttribute('href')));
  ok('усі кнопки дизайнера ведуть до однієї анкети', cta.length >= 3 && cta.every((h) => h === '#partner-form'), cta);
  const tb = await p.$$eval('.mt tr', (x) => x.map((r) => [...r.children].map((c) => c.textContent.trim()))); ok('таблиця «Закупівля / Комісія», без відсотків і сум', tb.length === 5 && tb.every((r) => r.length === 3) && !/%|\$|грн|₴/.test(tb.flat().join()), tb);
  await p.locator('.mt').scrollIntoViewIfNeeded(); await shot(p, 'tablytsia');
  await p.fill('#partner-native-form [name=name]', 'Олена'); await p.fill('#partner-native-form [name=phone]', '+380000000000'); await p.fill('#partner-native-form [name=city]', 'Львів'); await p.selectOption('#partner-native-form [name=role]', 'studio'); await p.check('[name=operationalConsent]'); await p.click('#partner-submit'); await p.waitForSelector('#partner-success:not([hidden])');
  ok('після анкети видно підтвердження, номер і Telegram менеджера', await p.isVisible('#partner-success a[href="https://t.me/accentrua"]') && /^p-/.test(await p.textContent('[data-receipt]')) && await p.isHidden('#partner-native-form').catch(() => true)); await shot(p, 'pidtverdzhennia');
  const n0 = (await ev(p)).filter((x) => /^ads:/.test(x)).length; await p.evaluate(() => { const a = document.querySelector('#partner-success a[href*="t.me"]'); a.addEventListener('click', (e) => e.preventDefault()); a.click(); });
  let e = await ev(p); ok('Telegram після анкети: подія є, другої конверсії Ads нема', e.includes('ga:contact_click') && e.filter((x) => /^ads:/.test(x)).length === n0, e); await p.context().close();
  b.reset(); p = await client(); const lead = async () => { await p.click('.alo'); await p.fill('.alf [name=name]', 'TEST звідки'); await p.fill('.alf [name=phone]', '0501112233'); await p.click('.alb'); await p.waitForSelector('.alok:not([hidden])'); };
  await go(p, '/catalog/komody/'); await lead(); let L = await b.leads(); ok('заявка з категорії каже менеджеру, з якої вона сторінки', L.length === 1 && /Зі сторінки: .*комоди/i.test(L[0].msg) && /комоди/i.test(b.tgSent[0]), { L, t: b.tgSent });
  b.reset(); await go(p, '/catalog/'); await p.click('#fbtn'); await p.locator('#fr .chip', { hasText: 'Спальня' }).click(); await p.click('#fdone'); await p.waitForTimeout(400); await lead(); L = await b.leads(); ok('заявка з каталогу несе вибраний фільтр', L.length === 1 && /Каталог \(.*Спальня.*\)/.test(L[0].msg), L);
  b.reset(); await card(p, 'SB-01001'); await pick(p, 'i', '160 см'); await p.locator('#curs [data-c=EUR]').click(); await p.waitForFunction(() => /€/.test(document.querySelector('table.t .tot').textContent)); await lead(); L = await b.leads();
  ok('заявка з картки: назва, артикул, розмір і ціна в тій валюті, яку бачила людина', L.length === 1 && L[0].items[0].a === 'SB-01001' && L[0].items[0].n === 'Комод Мілано' && L[0].items[0].l === '160 см' && /залізницею від €\d.*морем від €\d/.test(L[0].msg) && /SB-01001 — Комод Мілано, 160 см/.test(b.tgSent[0]) && /€/.test(b.tgSent[0]), { L, t: b.tgSent });
  ok('біля ціни видно «Під замовлення» і строк, головне фото першочергове, решта ледачі', /Під замовлення: до 3 тижнів .*30–40 днів.*2–2,5 місяця/.test(await p.textContent('.pi .ptm')) && await p.locator('.gs img').first().getAttribute('fetchpriority') === 'high' && await p.$$eval('.gs img', (x) => x.slice(1).every((i) => i.loading === 'lazy' && i.width)));
  await p.evaluate(() => scrollTo(0, 0)); await p.locator('.pi .ptm').scrollIntoViewIfNeeded(); await shot(p, 'kartka-strok'); await p.locator('#curs [data-c=UAH]').click();
  for (const [store, art, size, row, n] of [[{}, 'SB-01001', '140 см', 0, 'розміру не торкались'], [{ accFavQ: { 'SB-01001': { i: 1, q: 1 } } }, 'SB-01001', '160 см', 1, 'розмір вибрано минулого разу, зараз не торкались'], [{}, 'SB-02001', '120 см', 0, 'у моделі один розмір']]) {   // Дред, 28.12: без дотику ціна губилась
    b.reset(); const q = await client(store); await card(q, art); await q.waitForFunction(() => /₴/.test(document.querySelector('table.t .tot').textContent));
    const c = await q.$$eval('table.t tbody tr', (x, i) => [...x[i].querySelectorAll('.tot')].map((y) => y.textContent.trim()), row); await q.click('.alo'); await q.fill('.alf [name=name]', 'TEST без дотику'); await q.fill('.alf [name=phone]', '0501112233'); await q.click('.alb'); await q.waitForSelector('.alok:not([hidden])');
    L = await b.leads(); ok('ціна й розмір у заявці, ' + n, L.length === 1 && L[0].items[0].a === art && L[0].items[0].l === size && L[0].msg === `На картці: залізницею ${c[0]}, морем ${c[1]}` && b.tgSent[0].includes(c[0]) && b.tgSent[0].includes(c[1]), { L, c, t: b.tgSent }); await q.context().close();
  }
  /* Dot, 1.01: одна ціна в таблиці, кнопок розміру нема, розмір губився; обидві валюти, колір і той самий товар через кошик */
  const two = DATA.find((d) => d.p.length === 1 && d.o.length > 1 && d.p[0][1] != null);
  for (const [art, cur] of [['CH-13003', 'UAH'], ['CH-13003', 'EUR'], ['CT-01002', 'UAH'], ['CT-01002', 'EUR'], [two.a, 'EUR']]) {
    b.reset(); const d = by(art), col = d.o.length > 1 ? d.o.at(-1) : '', q = await client(), sg = { UAH: '₴', EUR: '€' }[cur]; await card(q, art); if (col) await pick(q, 'c', col); await q.click(`#curs [data-c=${cur}]`); await q.waitForFunction((s) => document.querySelector('table.t .tot').textContent.includes(s), sg);
    const c = await q.$$eval('table.t tbody tr .tot', (x) => x.map((y) => y.textContent.trim())); await q.click('.alo'); await q.fill('.alf [name=name]', 'TEST один розмір'); await q.fill('.alf [name=phone]', '0501112233'); await q.click('.alb'); await q.waitForSelector('.alok:not([hidden])');
    const l = [d.p[0][0], col].filter(Boolean).join(', '); L = await b.leads(); ok(`${art}, ${cur}: розмір «${l}» і ціна в заявці з картки`, L.length === 1 && L[0].items[0].l === l && L[0].msg === `На картці: залізницею ${c[0]}, морем ${c[1]}` && b.tgSent[0].includes(l), { L, c, t: b.tgSent }); if (art === 'CH-13003' && cur === 'EUR') await shot(q, 'odyn-rozmir');
    if (cur === 'EUR') { b.reset(); await q.click('.mfav'); await cart(q); await q.click('#fsend'); await q.fill('#lf [name=name]', 'TEST один розмір'); await q.fill('#lf [name=phone]', '0501112233'); await q.check('#lf [name=agree]'); await q.click('#lfb'); await q.waitForSelector('#lfok:not([hidden])'); L = await b.leads(); ok(`${art}: через кошик той самий розмір і колір`, L.length === 1 && L[0].items[0].l === l && !!L[0].items[0].p, L); }
    await q.context().close();
  }
  await card(p, 'SB-01001'); await p.click('.mfav'); await cart(p); await p.click('#fsend'); await p.waitForSelector('#lfs:not([hidden])'); e = await ev(p); ok('відкрили заявку в кошику: одна подія begin_checkout, конверсій нема', e.filter((x) => x === 'ga:begin_checkout').length === 1 && !e.some((x) => /^ads:|generate_lead|lead_submit/.test(x)), e);
  await p.click('#lfx'); if (await p.locator('#vizgo').count()) { await p.click('#vizgo'); e = await ev(p); ok('«Створити інтер\'єр»: одна подія open_ai_interior', e.filter((x) => x === 'ga:open_ai_interior').length === 1, e); }
  ok('без помилок', !p.errs.length, p.errs); await p.context().close();
};

if (KIND !== 'desktop') T['360 і 390 px: плаваючі кнопки нічого не ховають'] = async () => {
  const p = await client({ accCart: [{ a: 'SB-01001', s: '160 см', c: '', q: 1 }], accFav: ['SB-01001'] });
  for (const w of [360, 390]) for (const u of ['/designers/', '/catalog/komody/', '/catalog/m/SB-01001/']) {
    await p.setViewportSize({ width: w, height: 740 }); await go(p, u); if (u === '/designers/') await p.waitForSelector('#partner-submit:not([disabled])'); await p.waitForTimeout(900);
    ok(`${w} px ${u}: нічого не вилазить убік`, await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), await p.evaluate(() => document.documentElement.scrollWidth));
    const hid = await p.evaluate(async () => {   // чи можна докрутити так, щоб кнопку, поле чи посилання було видно й натиснути
      const out = [], fix = (e) => { for (; e && e !== document.body; e = e.parentElement) if (/fixed|sticky/.test(getComputedStyle(e).position)) return true; return false; };
      for (const e of document.querySelectorAll('main a,main button,main input,main select,.alf button,footer a,footer button')) {
        const r0 = e.getBoundingClientRect(); if (!r0.width || !r0.height || r0.width < 8 || fix(e) || e.closest('[hidden],[aria-hidden=true],details:not([open])') || getComputedStyle(e).visibility === 'hidden') continue;
        e.scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' }); await new Promise(requestAnimationFrame);
        const r = e.getBoundingClientRect(), pts = [.5, .15, .85, .98].map((k) => document.elementFromPoint(Math.min(innerWidth - 2, r.left + r.width * k), r.top + r.height / 2));
        const cov = pts.filter((t) => t && !e.contains(t) && !t.contains(e) && fix(t)); if (cov.length) out.push((e.textContent.trim() || e.name || e.getAttribute('aria-label') || e.tagName).slice(0, 40) + ' ← ' + cov.map((t) => t.className || t.tagName).join() + ' @' + Math.round(r.top));
      } return out; });
    ok(`${w} px ${u}: кожну кнопку, поле й посилання видно цілими`, !hid.length, hid);
    await p.evaluate(() => scrollTo(0, 1e6)); await p.waitForTimeout(400); if (w === 360) await shot(p, 'nyz' + u.replace(/\W/g, '-').slice(0, 14));
  }
  await p.context().close();
};

T['пошук, фільтри, кнопки'] = async () => {
  const p = await client(); await go(p, '/catalog/'); await p.click('#fbtn'); await p.locator('#fr .chip', { hasText: 'Спальня' }).click(); await p.click('#fdone'); await p.waitForFunction(() => document.querySelector('#main article'));
  ok('фільтр «Спальня»', (await p.$$eval('#main h2', (x) => x.map((y) => y.textContent))).every((t) => !/Обідні|Сантехніка/.test(t)) && /1/.test(await p.textContent('#fcnt')));
  await p.click('#fbtn'); await p.click('#freset'); await p.click('#fdone'); await p.fill('#q', 'йййй'); await p.waitForFunction(() => /Нічого не знайдено/.test(document.getElementById('main').textContent)); ok('порожній пошук пояснює', true);
  await p.fill('#q', 'SB-01001'); await p.waitForFunction(() => document.querySelectorAll('#main article').length === 1); ok('пошук за артикулом', true);
  await p.locator('.cur [data-c=USD]').click(); ok('валюта $', /\$/.test(await p.textContent('.tp'))); await p.locator('.askb').click(); ok('«Запитати» відкриває контакти', await p.isVisible('#sheet')); await p.click('#shx');
  for (const u of ['/ru/catalog/komody/', '/stil/loft/', '/materialy/', '/vidguky/', '/dostavka/', '/interier/', '/faq/', '/kontakty/', '/404.html']) { await go(p, u); ok(`${u}: шапка має «Обране» і кошик`, await p.locator('.axh2').count() === 1 && await p.locator('.axk').count() === 2); }
  await go(p, '/ru/catalog/komody/'); ok('російська сторінка: підпис російською', await p.getAttribute('.axh2', 'aria-label') === 'Избранное');
  ok('без помилок', !p.errs.length, p.errs); await p.context().close();
};

if (KIND !== 'desktop') T['шапка на телефоні: логотип нічого не накриває'] = async () => {
  const p = await client({ accLike: ['SB-01001'], accCart: [{ a: 'SB-01001', s: '160 см', c: '', q: 1 }], accFav: ['SB-01001'] });
  for (const w of [360, 390, 430]) for (const u of ['/', '/catalog/', '/catalog/komody/', '/catalog/m/SB-01001/']) {
    await p.setViewportSize({ width: w, height: 800 }); await go(p, u); await p.waitForTimeout(900);
    const x = await p.evaluate(() => { const r = (e) => e.getBoundingClientRect(), l = r(document.querySelector('.axl')); return [...document.querySelectorAll('.axw button,.axc a,.axw>.axh2')].filter((e) => r(e).width && r(e).left < l.right && r(e).right > l.left).map((e) => e.getAttribute('aria-label') + ' ' + Math.round(r(e).left) + '–' + Math.round(r(e).right) + ' логотип ' + Math.round(l.left) + '–' + Math.round(l.right)); });
    if (u !== '/') { const f = await p.evaluate(() => { const e = document.querySelector('.acb.on,.ffab.show'), r = e.getBoundingClientRect(), c = document.querySelector('.achat'), k = c && c.getBoundingClientRect(); return { w: r.width, h: r.height, gap: k ? k.top - r.bottom : 99, n: e.querySelector('b').textContent, l: e.getAttribute('aria-label') }; }); ok(`${w} px ${u}: «Кошик» круглий, не торкається чату, читається вголос`, f.w === 48 && f.h === 48 && f.gap >= 6 && f.n === '1' && /^Кошик.*1$/.test(f.l), f); }
    ok(`${w} px ${u}: шапка не накладається`, !x.length, x); if (w === 390) await shot(p, 'shapka' + u.replace(/\W/g, '-').slice(0, 15));
  }
  await p.context().close();
};

T['усі моделі каталогу: останній розмір і колір'] = async () => {
  const L = DATA.map((d) => ({ a: d.a, s: d.p.at(-1)[0], c: d.o.length > 1 ? d.o.at(-1) : '', q: 1 }));
  const p = await client({ accCart: L, accFav: L.map((l) => l.a) }); p.setDefaultTimeout(60000); const r = await cart(p), bad = r.filter((x, i) => { const d = by(x.a), v = d.p.at(-1), sea = d.ps.at(-1)[0]; return x.s !== v[0] || x.c !== L[i].c || (v[1] == null ? !/запитом/.test(x.pr) : num(x.pr.split('₴')[0]) !== uah(sea)); });
  ok(`${DATA.length} моделей: розмір, колір і ціна ті самі`, r.length === DATA.length && !bad.length, bad.slice(0, 5));
  ok('сума всіх рядків', await total(p) === DATA.reduce((t, d) => t + (d.p.at(-1)[1] == null ? 0 : uah(d.ps.at(-1)[0])), 0));
  const q = await client({ accFav: DATA.map((d) => d.a), accFavQ: Object.fromEntries(DATA.map((d) => [d.a, { i: d.p.length - 1, c: Math.max(0, d.o.length - 1), q: 1 }])) }); q.setDefaultTimeout(60000);
  const old = JSON.parse(fs.readFileSync(ROOT + 'catalog/legacy.json')), Z = (k, a, i, v) => { const d = by(a), now = k === 'p' ? d.p.map((r) => r[0]) : d.o, was = old[k][a] ? old[k][a][i] || '' : now.length > 1 ? '' : v; return now.includes(was) ? was : ''; };   // файл заморожено 28.12: про змінене після того кошик питає
  await cart(q); await q.waitForFunction(() => accCart.get().every((l) => l.s !== undefined)); const o = await rows(q), wr = o.filter((x, i) => { const d = by(x.a); return x.s !== Z('p', x.a, d.p.length - 1, L[i].s) || x.c !== (d.o.length > 1 ? Z('o', x.a, d.o.length - 1, L[i].c) : '') || (x.s !== '' && x.s !== L[i].s) || (x.c !== '' && x.c !== L[i].c); });
  const ask = o.filter((x) => /Оберіть/.test(x.w)).length; ok(`старий кошик з номерами: той самий варіант або прохання обрати (${ask} моделей), жодного чужого`, o.length === DATA.length && !wr.length && ask > 0 && ask < 200, wr.slice(0, 5));
  await p.context().close(); await q.context().close();
};

T['усі моделі каталогу: заявка з картки'] = async () => {   // кожна картка відкривається, форму надіслано без дотику до розміру; моделі з одним розміром ще раз з останнім кольором
  const one = (d) => d.p.length === 1, J = DATA.flatMap((d) => [[d, 0], ...(one(d) && d.o.length > 1 ? [[d, Math.min(d.o.length, 12) - 1]] : [])]), bad = [], Q = [...J]; let n1 = 0, done = 0;   // на картці щонайбільше 12 кнопок кольору (products.py)
  await Promise.all([...Array(6)].map(async () => {
    const p = await client(); let got; await p.route(/\.(jpg|png|webp|svg|mp4)(\?|$)/, (r) => r.abort());
    await p.route(/workers\.dev\/lead$/, (r) => { const q = r.request(); if (q.method() === 'POST') got = JSON.parse(q.postData()); return r.fulfill({ status: 200, headers: { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*' }, contentType: MIME.json, body: '{"ok":1,"id":"w-1"}' }); });
    for (let j; (j = Q.shift());) {
      const [d, k] = j; got = null;
      try {
        await p.goto(`${SITE}/catalog/m/${d.a}/`, { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => document.querySelector('.alo') && !/\$\s?\d/.test(document.querySelector('table.t').textContent));
        await p.evaluate((k) => { if (k) document.querySelectorAll('.vsel[data-k="c"] button')[k].click(); document.querySelector('.alo').click(); const f = (s) => document.querySelector('.alf ' + s); f('[name=name]').value = 'TEST усі'; f('[name=phone]').value = '0501112233'; document.querySelector('.alb').click(); }, k);
        await p.waitForSelector('.alok:not([hidden])', { state: 'attached' });
      } catch (e) { bad.push([d.a, String(e.message).split('\n')[0]]); continue; }
      const it = got && got.items[0], l = [d.p[0][0], d.o.length > 1 ? d.o[k] : ''].filter(Boolean).join(', '), pr = (got ? got.msg : '').split(', морем').map(num), r = d.p[0][1], s = ((d.ps || [])[0] || [])[0];
      if (!it || it.a !== d.a || it.l !== l || (r == null ? got.msg !== '' : !(pr[0] === uah(r) && pr[1] === uah(s)))) bad.push([d.a, l, got && got.msg, it]);
      done++; if (one(d)) n1++;
    }
    await p.context().close();
  }));
  ok(`${DATA.length} карток, ${done} заявок (${DATA.filter(one).length} карток з одним розміром, ${n1} заявок): артикул, розмір, колір і ціна в кожній`, done === J.length && !bad.length, [bad.length, bad.slice(0, 8)]);
};

const scan = /^усі моделі каталогу/;
for (const [n, f] of Object.entries(T)) {
  if (scan.test(n) !== (KIND === 'scan')) continue;
  console.log('— ' + n); data = DATA; drop = 0;
  try { await f(); } catch (e) { ok(n + ': не дійшла до кінця', false, String(e.message).split('\n').slice(0, 14).join(' | ') + ' | ' + last.url() + ' | ' + last.errs.join(' | ')); await shot(last, 'pomylka-' + n.replace(/[^а-яіїєґa-z0-9]+/gi, '-').slice(0, 30)).catch(() => {}); }
}
await br.close(); process.exit(ok.end() ? 1 : 0);
