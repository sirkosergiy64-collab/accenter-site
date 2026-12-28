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
const go = (u) => p.goto(SITE + u, { waitUntil: 'load' });
const cart = async () => { await go('/catalog/?fav'); await p.waitForSelector('.fvi'); };
const ls = (k) => p.evaluate((k) => JSON.parse(localStorage.getItem(k) || 'null'), k), put = (m) => p.evaluate((m) => { for (const k in m) localStorage.setItem(k, JSON.stringify(m[k])); }, m);
const D = JSON.parse(fs.readFileSync(ROOT + 'catalog/data.json')), one = D.find((d) => d.p.length === 1 && d.p[0][1] != null && !(d.o && d.o.length > 1)).a;
/* рядки, як їх бачить людина: артикул, розмір, кількість */
const rows = () => p.$$eval('.fvi', (x) => x.map((f) => { const s = f.querySelector('.fvs'), q = f.querySelector('.fvq span'), t = [...f.querySelectorAll('.fva')].map((y) => y.textContent.match(/^Кількість: (\d+)$/)).find(Boolean); return [f.dataset.a.split('#')[0], s ? s.selectedOptions[0].textContent.split(' — ')[0] : '', q ? +q.textContent : t ? +t[1] : 1].join(' '); }));
const total = async () => ((await p.textContent('.ftot b')) || '').replace(/\D/g, ''), same = (x, y) => JSON.stringify([...x].sort()) === JSON.stringify([...y].sort());
const send = async () => { await p.click('#fsend'); await p.fill('#lf [name=name]', 'TEST відкат'); await p.fill('#lf [name=phone]', '+380000000000'); await p.check('#lf [name=agree]'); await p.click('#lfb'); };
const units = (L) => L.items.reduce((t, x) => t + x.q, 0);

/* 3 рядки, 9 одиниць (приклад Dot): модель з одним розміром ×4, та сама модель у двох розмірах ×2 і ×3 */
const L0 = [{ a: one, s: D.find((d) => d.a === one).p[0][0], c: '', q: 4 }, { a: 'SB-01001', s: '160 см', c: '', q: 2 }, { a: 'SB-01001', s: '140 см', c: '', q: 3 }];
const W = [one + '  4', 'SB-01001 160 см 2', 'SB-01001 140 см 3'];
await go('/catalog/'); await put({ accCart: L0, accFav: [one, 'SB-01001'], accFavQ: { 'SB-01001': { i: 0, c: 0, q: 1 } } });
await cart(); const r0 = await rows(), t0 = await total(); ok('новий сайт: 3 рядки, 9 одиниць', same(r0, W), r0);

root = OLD; await cart(); const r1 = await rows();
ok('після відкату ті самі 3 рядки, розміри й 9 одиниць', same(r1, W), r1); const t1 = await total(); ok('сума та сама (старий сайт заокруглює разом, а не по рядках)', +t0 > 0 && Math.abs(t1 - t0) <= 50, [t0, t1]);
await send(); await p.waitForSelector('#lfok:not([hidden])'); let L = (await b.leads())[0];
ok('у заявці 3 рядки, 9 одиниць і та сама сума', L.items.length === 3 && units(L) === 9 && L.tot.replace(/\D/g, '') === t1 && L.items.some((x) => x.l === '160 см' && x.q === 2) && L.items.some((x) => x.l === '140 см' && x.q === 3), L);
await cart(); ok('після перезавантаження нічого не змінилось', same(await rows(), W), await rows());

root = ROOT; await cart(); ok('повторна викладка: 3 рядки, 9 одиниць, та сама сума', same(await rows(), W) && await total() === t0, await rows());

/* новий сайт змінив кошик, а тоді ще один відкат; одного розміру в каталозі вже нема */
await put({ accCart: [{ ...L0[0], q: 5 }, L0[1], { ...L0[2], s: '777 см' }] }); root = OLD; b.reset(); await cart(); const r2 = await rows();
ok('другий відкат бере зміни з нового сайту, зниклий розмір просить обрати', same(r2, [one + '  5', 'SB-01001 160 см 2', 'SB-01001 Оберіть розмір 3']), r2);
await send(); await p.waitForFunction(() => document.querySelector('#lfe').textContent);
ok('заявка без розміру не йде, людині сказано чому', /Оберіть розмір ще раз/.test(await p.textContent('#lfe')) && !(await b.leads()).length, await p.textContent('#lfe'));
await cart(); await p.locator('.fvi[data-a="SB-01001#1"] .fvs').selectOption('0'); await cart(); const r3 = await rows();
ok('обраний розмір тримається, кількість на місці', same(r3, [one + '  5', 'SB-01001 160 см 2', 'SB-01001 140 см 3']), r3);
await p.click('.fvi[data-a="SB-01001"] .fvx'); ok('прибрали один розмір: другий лишився', same(await rows(), [one + '  5', 'SB-01001 140 см 3']), await rows());

/* картка старого сайту: прибрали модель і додали в іншому розмірі */
await go('/catalog/m/SB-01001/'); await p.click('.mfav'); await p.locator('.vsel[data-k="i"] button', { hasText: /^160 см$/ }).click(); await p.click('.mfav');
await cart(); ok('прибрали на картці й додали інший розмір: старі рядки не повертаються', same(await rows(), [one + '  5', 'SB-01001 160 см 1']), await rows());
root = ROOT; await cart(); ok('новий сайт бачить те саме', same(await rows(), [one + '  5', 'SB-01001 160 см 1']), [await rows(), await ls('accCart')]);

/* людина на новому сайті не була: старий кошик працює, як і до відкату */
await p.evaluate(() => localStorage.clear()); await put({ accFav: ['SB-01001'], accFavQ: { 'SB-01001': { i: 1, c: 0, q: 1 } } }); root = OLD; await cart();
ok('старий кошик без нового сайту не змінився', same(await rows(), ['SB-01001 160 см 1']) && await ls('accCart') === null, await rows());
ok('помилок на сторінках нема', !errs.length, errs);
await br.close(); process.exit(ok.end() ? 1 : 0);
