/* Відкат сайту: людина зібрала кошик на новому сайті, сайт повернули до старого (зі scripts/vidkat/koshyk.patch), потім знову виклали новий.
   Запуск: node scripts/tests/vidkat.mjs <папка відкоченого сайту, її готує vidkat-git.sh>   (потрібен playwright). Сервер заявок завжди новий. */
import fs from 'node:fs';
import { chromium } from 'playwright';
import { ROOT, backend, checker } from './env.mjs';
const OLD = process.argv[2].replace(/\/?$/, '/'), SITE = 'https://accenter.agency', ok = checker('відкат'), b = await backend(), br = await chromium.launch();
const MIME = { html: 'text/html; charset=utf-8', js: 'text/javascript', mjs: 'text/javascript', css: 'text/css', json: 'application/json', jpg: 'image/jpeg', svg: 'image/svg+xml', txt: 'text/plain' };
let root = ROOT;
const c = await br.newContext({ serviceWorkers: 'block', locale: 'uk-UA', viewport: { width: 1400, height: 900 } });
await c.route('**/*', async (rt) => {
  const q = rt.request(), u = new URL(q.url());
  if (u.hostname.endsWith('.workers.dev')) { const r = await b.call(u.pathname, { method: q.method(), body: q.postData() || undefined }); return rt.fulfill({ status: r.status, headers: Object.fromEntries(r.headers), body: await r.text() }); }
  if (u.origin !== SITE) return rt.abort();
  let f = root + decodeURIComponent(u.pathname).slice(1); if (f.endsWith('/')) f += 'index.html';
  return fs.existsSync(f) ? rt.fulfill({ contentType: MIME[f.split('.').pop()] || 'application/octet-stream', body: fs.readFileSync(f) }) : rt.fulfill({ status: 404, body: '' });
});
const p = await c.newPage(), errs = []; p.setDefaultTimeout(15000); p.on('pageerror', (e) => errs.push(e.message));
const go = (u) => p.goto(SITE + u, { waitUntil: 'load' }), row = (a) => p.locator(`.fvi[data-a="${a}"]`);
const cart = async () => { await go('/catalog/?fav'); await p.waitForSelector('.fvi'); };
const val = (a, k) => row(a).locator(k).evaluate((s) => s.selectedOptions[0].textContent);
const set = async (a, k, t) => row(a).locator(k).selectOption(await row(a).locator(k + ' option').evaluateAll((o, t) => o.find((x) => x.value !== '-1' && x.textContent.startsWith(t)).value, t));
const W = [['SB-01001', '160 см'], ['CT-01001', '120×120×30 см']];
for (const [a, s] of W) { await go(`/catalog/m/${a}/`); await p.locator('.vsel[data-k="i"] button', { hasText: new RegExp('^' + s + '$') }).click(); await p.click('.mfav'); }
await cart(); ok('новий сайт: обидва розміри в кошику', (await val(...['SB-01001', '.fvs'])).startsWith('160 см') && (await val('CT-01001', '.fvs')).startsWith('120×120×30'));
await p.evaluate(() => localStorage.setItem('accFavQ', JSON.stringify({ 'SB-01001': { i: 0, c: 0, q: 1 } })));   // старий номер, який міг лишитися

root = OLD; await cart();
const s1 = [await val('SB-01001', '.fvs'), await val('CT-01001', '.fvs')];
ok('після відкату старий кошик просить вибрати розмір, свого не підставляє', s1.every((x) => x === 'Оберіть розмір'), s1);
ok('ціни до вибору нема', !(await p.$('.fvi .fvpr')) && !(await p.$('.ftot b')));
const send = async () => { await p.click('#fsend'); await p.fill('#lf [name=name]', 'TEST відкат'); await p.fill('#lf [name=phone]', '+380000000000'); await p.check('#lf [name=agree]'); await p.click('#lfb'); };
await send(); await p.waitForFunction(() => document.querySelector('#lfe').textContent);
ok('заявка без розміру не йде, людині сказано чому', /Оберіть розмір ще раз/.test(await p.textContent('#lfe')) && !(await b.leads()).length, await p.textContent('#lfe'));
await cart();
for (const [a, s] of W) { await set(a, '.fvs', s); if (await row(a).locator('.fvc').count()) await set(a, '.fvc', ''); }
await cart(); ok('вибране тримається після перезавантаження', (await val('SB-01001', '.fvs')).startsWith('160 см') && (await val('CT-01001', '.fvs')).startsWith('120×120×30'));
await send(); await p.waitForSelector('#lfok:not([hidden])'); const L = await b.leads();
ok('заявка зі старого сайту на новий сервер: розміри ті, що вибрала людина', L.length === 1 && W.every(([a, s]) => L[0].items.some((x) => x.a === a && x.l.startsWith(s))), L);

root = ROOT; await cart();
ok('новий сайт виклали знову: розміри, вибрані на старому, на місці', (await val('SB-01001', '.fvs')).startsWith('160 см') && (await val('CT-01001', '.fvs')).startsWith('120×120×30'));
ok('помилок на сторінках нема', !errs.length, errs);
await br.close(); process.exit(ok.end() ? 1 : 0);
