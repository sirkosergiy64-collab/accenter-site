// Показ по 40 у каталозі: фільтри, пошук, кошик, «Назад», категорії. Перевірка у справжньому Chromium.
// Запуск: PW=<тека з playwright> CHROME=<шлях до chromium> node scripts/tests/katalog-40.mjs   (ENGINE=webkit: рушій Safari)
import http from 'http'; import fs from 'fs'; import path from 'path'; import { createRequire } from 'module'; import { fileURLToPath } from 'url';
const R = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const pw = createRequire((process.env.PW || R) + '/')('playwright'), WK = process.env.ENGINE === 'webkit';
const start = (...x) => WK ? pw.webkit.launch() : pw.chromium.launch({ executablePath: process.env.CHROME || undefined, args: ['--no-sandbox', '--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1', ...(process.env.CHROME ? ['--headless=shell'] : []), ...x] });
const cut = c => c.route(u => u.hostname !== '127.0.0.1', r => r.abort());
const T = { html: 'text/html; charset=utf-8', js: 'text/javascript', css: 'text/css', json: 'application/json', jpg: 'image/jpeg', svg: 'image/svg+xml' };
const srv = http.createServer((q, r) => { let p = decodeURIComponent(new URL(q.url, 'http://x').pathname); if (p.endsWith('/')) p += 'index.html'; const f = path.join(R, p); if (!f.startsWith(R) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end() } r.writeHead(200, { 'content-type': T[f.split('.').pop()] || 'application/octet-stream', 'cache-control': 'max-age=600' }); fs.createReadStream(f).pipe(r) }).listen(0);
const B = `http://127.0.0.1:${srv.address().port}`;
const DATA = JSON.parse(fs.readFileSync(R + '/catalog/data.json', 'utf8')), N = DATA.length;
let bad = 0; const ck = (n, ok, d = '') => { if (!ok) bad++; console.log((ok ? 'OK   ' : 'BUG  ') + n + (d === '' ? '' : ' → ' + d)) };
const run = async (tag, vp, bf) => {
  const b = await start(...(bf ? [] : ['--disable-features=BackForwardCache']));
  const c = await b.newContext(WK ? { ...vp, serviceWorkers: 'block' } : vp), p = await c.newPage(), er = []; if (WK) await cut(c); p.on('pageerror', e => er.push(e.message));
  const n = () => p.locator('main article.c[data-a]').count(), txt = () => p.locator('#pgm').innerText().catch(() => '');
  const open = async u => { await p.goto(B + u, { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => { const m = document.querySelector('main'); return m && !/Завантаження/.test(m.textContent) && m.querySelector('article,.empty,#favp') }); await p.waitForTimeout(250) };
  const arts = () => p.$$eval('main article.c[data-a]', x => x.map(e => e.dataset.a));
  const more = async () => { await p.locator('#pgb').click(); await p.waitForTimeout(60) };
  const top = a => p.evaluate(a => { const e = document.querySelector(`main article [href*="/m/${a}/"]`); return e ? Math.round(e.getBoundingClientRect().top) : null }, a);
  const ok = (n, v, d) => ck(`${tag}: ${n}`, v, d);
  await open('/catalog/'); ok('спершу 40', await n() === 40, (await txt()).replace(/\n/g, ' | '));
  await more(); await more(); let a = await arts(); ok('після двох натискань 120 без повторів', a.length === 120 && new Set(a).size === 120, a.length);
  // «Назад» з картки, що далеко внизу
  const T0 = a[95]; await p.locator(`main article[data-a="${T0}"]`).scrollIntoViewIfNeeded(); await p.waitForTimeout(200); const y0 = await top(T0);
  await p.locator(`main article[data-a="${T0}"] a.tl`).click(); await p.waitForURL('**/m/**'); await p.goBack({ waitUntil: 'domcontentloaded' }); await p.waitForSelector('main article'); await p.waitForTimeout(1200);
  let y1 = await top(T0); ok('«Назад» з картки: та сама кількість і місце', await n() === 120 && Math.abs(y1 - y0) < 6, `${await n()} карток, зсув ${y1 === null ? 'нема' : y1 - y0} px`);
  // валюта не згортає список
  await p.locator('.cur button[data-c="EUR"]').click(); ok('зміна валюти не згортає список', await n() === 120, await n()); await p.locator('.cur button[data-c="UAH"]').click();
  // пошук
  await p.fill('#q', 'Мілано'); await p.waitForTimeout(500); ok('пошук «Мілано» знаходить комод', (await arts()).includes('SB-01001'), await n());
  await p.fill('#q', 'диван'); await p.waitForTimeout(500); ok('пошук «диван»: знову з 40', await n() === 40, (await txt()).replace(/\n/g, ' | '));
  await more(); a = await arts(); await p.locator(`main article[data-a="${a[60]}"] a.tl`).click(); await p.waitForURL('**/m/**'); await p.goBack({ waitUntil: 'domcontentloaded' }); await p.waitForSelector('main article'); await p.waitForTimeout(900);
  ok('«Назад»: пошук збережено', await p.inputValue('#q') === 'диван' && await n() === 80, await p.inputValue('#q') + ', ' + await n());
  await p.fill('#q', ''); await p.waitForTimeout(500);
  // фільтр стилю
  await open('/catalog/'); await p.locator('.vc[data-g="s"]').first().evaluate(e => e.click()); await p.waitForTimeout(300); const tot = await txt(); ok('фільтр стилю: 40 і свій підсумок, адреса з фільтром', await n() === 40 && !tot.includes(' 970') && p.url().includes('s='), tot.replace(/\n/g, ' | '));
  await more(); await p.locator('main article a.tl').nth(70).click(); await p.waitForURL('**/m/**'); await p.goBack({ waitUntil: 'domcontentloaded' }); await p.waitForSelector('main article'); await p.waitForTimeout(900);
  ok('«Назад»: фільтр збережено', await n() === 80 && (await txt()).split('\n')[0].split(' з ')[1] === tot.split('\n')[0].split(' з ')[1], (await txt()).replace(/\n/g, ' | '));
  // ціна і розмір (раніше після «Назад» губилися)
  await open('/catalog/'); await p.locator('#fbtn').click(); await p.locator('#fpr .chip').nth(1).click(); await p.locator('#fsz .chip').nth(2).click(); await p.locator('#fdone').click(); await p.waitForTimeout(600); const t2 = await txt();
  await p.locator('main article a.tl').nth(3).click(); await p.waitForURL('**/m/**'); await p.goBack({ waitUntil: 'domcontentloaded' }); await p.waitForSelector('main article'); await p.waitForTimeout(900);
  ok('«Назад»: ціна й розмір збережено', await txt() === t2, t2.replace(/\n/g, ' | '));
  // межі ціни у вибраній валюті за курсом карток, добірка від валюти не залежить (28.12.2026)
  { const RT = JSON.parse(fs.readFileSync(R + '/catalog/rates.json')), sp = v => String(Math.round(v)).replace(/\B(?=(\d{3})+$)/g, ' ');
    const f = { UAH: v => sp(Math.round(v * RT.USD / 10) * 10) + ' ₴', USD: v => '$' + sp(v), EUR: v => '€' + sp(v * RT.USD / RT.EUR) }, low = d => Math.min(...[...d.p, ...(d.ps || []).map(x => ['', ...(x || [])])].map(x => x[1]).filter(x => x != null)), S = {};
    const chips = () => p.$$eval('#fpr .chip', x => x.map(b => b.textContent.replace(/\s/g, ' ')));
    await open('/catalog/'); await p.evaluate(() => sessionStorage.clear()); await open('/catalog/'); await p.locator('#fbtn').click(); await p.locator('#fpr .chip').nth(1).click(); await p.locator('#fdone').click(); await p.waitForTimeout(500);
    for (const c of ['USD', 'EUR', 'UAH']) { await p.locator(`.cur button[data-c="${c}"]`).click(); await p.waitForTimeout(300); const g = f[c], want = ['до ' + g(500), g(500) + ' – ' + g(1000), g(1000) + ' – ' + g(2000), 'від ' + g(2000)], got = await chips();
      ok(`фільтр ціни, ${c}: межі у валюті карток`, got.join('|') === want.join('|'), got.join(' | ')); S[c] = [(await txt()).split('\n')[0], (await arts()).join()].join(' '); }
    const need = DATA.filter(d => low(d) >= 500 && low(d) < 1000).length; ok('фільтр ціни: добірка однакова в трьох валютах', S.USD === S.UAH && S.EUR === S.UAH && S.UAH.replace(/\s/g, '').includes('з' + need), `${need}; ${S.UAH.slice(0, 40)}`);
    await p.reload(); await p.waitForFunction(() => document.querySelector('main article')); ok('фільтр ціни: після перезавантаження гривня', (await chips())[0] === 'до ' + f.UAH(500), (await chips())[0]); }
  // вкладка категорії, до якої не догортали; фільтр їде з собою
  await p.evaluate(() => sessionStorage.clear()); await open('/catalog/'); const tab = p.locator('#tabs a', { hasText: 'Світильники' }); await tab.evaluate(e => e.click()); await p.waitForURL('**cat=**'); await p.waitForSelector('main article'); await p.waitForTimeout(400);
  const lt = DATA.filter(d => d.c === 'Світильники').length; ok('вкладка «Світильники» відкриває саме їх', (await txt()).includes('з ' + lt) && await p.locator('main h2').first().innerText() === 'Світильники', (await txt()).replace(/\n/g, ' | '));
  await p.goBack({ waitUntil: 'domcontentloaded' }); await p.waitForSelector('main article'); await p.waitForTimeout(500); ok('«Назад» із категорії: весь каталог', (await txt()).replace(/\D/g, '').includes(String(N)), (await txt()).replace(/\n/g, ' | '));
  await p.goto('about:blank'); await open('/catalog/#cat-7'); ok('стара адреса #cat-7 відкриває свою категорію', await p.locator('#cat-7').count() === 1);
  // кошик: модель, додана після «Показати ще»
  await open('/catalog/'); await more(); const X = (await arts())[70]; await p.locator(`main article[data-a="${X}"] .fav`).click(); await p.locator('#toastb').click(); await p.waitForSelector('#favp .fvi');
  ok('«У кошик» після «Показати ще»', await p.locator(`.fvi[data-a="${X}"]`).count() === 1 && await p.locator('#pgb').count() === 0, X);
  await p.goBack(); await p.waitForTimeout(500); const yb = await top(X); ok('«Назад» із кошика: та сама кількість і місце', await n() === 80 && yb !== null && yb > -400 && yb < vp.viewport.height, `${await n()}, модель на ${yb} px`);
  await p.locator('#ffab').click(); await p.waitForSelector('#favp .fvi'); await p.locator('#all').click(); await p.waitForTimeout(300); ok('з кошика «Весь каталог»', await n() === 40);
  // добірка за посиланням
  await open('/catalog/?sel=SB-01001,CH-02016'); ok('добірка з двох моделей без кнопки', await n() === 2 && await p.locator('#pgb').count() === 0);
  // статична категорія
  const cnt = () => p.$$eval('main article.c', x => x.filter(e => e.offsetParent).length), all = await (await fetch(B + '/catalog/svitylnyky/')).text(), tl = (all.match(/<article class="c t"/g) || []).length;
  await open('/catalog/svitylnyky/'); ok('сторінка категорії: видно 40, у коді всі для Google', await cnt() === 40 && tl === lt, `${await cnt()} з ${tl}`);
  await p.locator('.pgm button').click(); await p.locator('main article.c a.tl').nth(66).scrollIntoViewIfNeeded(); await p.waitForTimeout(200); const h = await p.locator('main article.c a.tl').nth(66).getAttribute('href'), s0 = await top(h.split('/')[3]);
  await p.locator('main article.c a.tl').nth(66).click(); await p.waitForURL('**/m/**'); await p.goBack({ waitUntil: 'load' }); await p.waitForTimeout(900); const s1 = await top(h.split('/')[3]);
  ok('сторінка категорії, «Назад»: та сама кількість і місце', await cnt() === 80 && Math.abs(s1 - s0) < 6, `${await cnt()}, зсув ${s1 - s0} px`);
  // браузер сам місце не відновив (так буває в Safari): сторінка ставить картку, де вона була
  await p.goto('about:blank'); await open('/catalog/svitylnyky/'); await p.evaluate(() => { history.scrollRestoration = 'manual' }); await p.locator('.pgm button').click(); await p.locator('main article.c a.tl').nth(66).scrollIntoViewIfNeeded(); await p.waitForTimeout(200); const s2 = await top(h.split('/')[3]);
  await p.locator('main article.c a.tl').nth(66).click(); await p.waitForURL('**/m/**'); await p.goBack({ waitUntil: 'load' }); await p.waitForTimeout(1000); const s3 = await top(h.split('/')[3]);
  ok('сторінка категорії, «Назад» без допомоги браузера: те саме місце', await cnt() === 80 && Math.abs(s3 - s2) < 6, `${await cnt()}, зсув ${s3 - s2} px`);
  await open('/ru/catalog/svitylnyky/'); ok('російська сторінка: кнопка російською', (await p.locator('.pgm').innerText()).includes('Показать ещё 40'));
  ok('ширина без прокрутки вбік', await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
  ok('без помилок у коді', !er.length, er.join(' | ')); await b.close();
};
const full = async () => { // усі моделі досяжні кнопкою
  const b = await start(), p = await b.newPage();
  await p.goto(B + '/catalog/', { waitUntil: 'domcontentloaded' }); await p.waitForSelector('#pgb');
  const r = await p.evaluate(async () => { let k = 0; while (document.getElementById('pgb')) { document.getElementById('pgb').click(); k++; if (k > 99) break } const a = [...document.querySelectorAll('main article')].map(x => x.dataset.a), h = [...document.querySelectorAll('main section')].map(x => x.id); return { k, a, u: new Set(a).size, h: h.length, hu: new Set(h).size, t: document.getElementById('pgm').innerText } });
  ck('кнопкою доходимо до всіх моделей', r.a.length === N && r.u === N && r.h === r.hu, `${r.a.length} за ${r.k} натискань, ${r.t}`); if (process.env.ORDER) fs.writeFileSync(process.env.ORDER, JSON.stringify(r.a)); await b.close();
};
await Promise.all([run('телефон', { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true }, false), run('комп’ютер', { viewport: { width: 1440, height: 900 } }, true), full()]).catch(e => { bad++; console.log('BUG  ' + String(e.message).slice(0, 700)) });
console.log(bad ? `НЕ ПРОЙДЕНО: ${bad}` : 'УСЕ ГАРАЗД'); srv.close(); process.exit(bad ? 1 : 0);
