// Швидкість і вигляд головної: до (тека 1) і після (тека 2). Показники телефона рахує Lighthouse, перший екран порівнюємо знімками.
// Запуск: node scripts/tests/speed.mjs <до> <після> <тека знімків>   Статистику сайту не чіпаємо: запити до Google і Clarity закрито.
import http from 'http'; import fs from 'fs'; import path from 'path'; import zlib from 'zlib'; import { createRequire } from 'module';
const [A, B, OUT = 'shots'] = process.argv.slice(2), { chromium } = createRequire(process.cwd() + '/')('playwright');
const T = { html: 'text/html; charset=utf-8', js: 'text/javascript', css: 'text/css', json: 'application/json', jpg: 'image/jpeg', webp: 'image/webp', svg: 'image/svg+xml', woff2: 'font/woff2', webmanifest: 'application/manifest+json' };
const serve = (R) => new Promise((ok) => { const s = http.createServer((q, r) => { let p = decodeURIComponent(new URL(q.url, 'http://x').pathname); if (p.endsWith('/')) p += 'index.html'; const f = path.join(R, p), x = p.split('.').pop();
  if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
  const b = fs.readFileSync(f), z = /html|js|css|json|svg|manifest/.test(x); r.writeHead(200, { 'content-type': T[x] || 'application/octet-stream', 'cache-control': 'max-age=600', ...(z ? { 'content-encoding': 'gzip' } : {}) }); r.end(z ? zlib.gzipSync(b) : b); });
  s.listen(0, '127.0.0.1', () => ok('http://127.0.0.1:' + s.address().port + '/')); });
const NO = ['*google-analytics.com*', '*analytics.google.com*', '*doubleclick.net*', '*googleadservices.com*', '*google.com/*', '*clarity.ms*', '*tawk.to*', '*workers.dev*', '*facebook*'];
const med = (x) => x.sort((a, b) => a - b)[x.length >> 1], res = {};
fs.mkdirSync(OUT, { recursive: true });
// Один замір стрибає на пів секунди, тож міряємо «до» і «після» по черзі, по 5 разів, двома способами: devtools = справжнє сповільнення зв'язку, simulate = розрахунок, як у PageSpeed.
const { execFile } = await import('child_process'), U = { до: await serve(A), після: await serve(B) }, LH = { до: [], після: [] };
const run = (u, how) => new Promise((ok, no) => execFile('npx', ['--no-install', 'lighthouse', u, '--quiet', '--only-categories=performance', '--throttling-method=' + how, '--output=json', '--output-path=/tmp/lh.json', '--chrome-flags=--headless=new --no-sandbox', ...NO.map((n) => '--blocked-url-patterns=' + n)], { env: { ...process.env, CHROME_PATH: chromium.executablePath() } }, (e, o, er) => e ? no(new Error(er)) : ok(JSON.parse(fs.readFileSync('/tmp/lh.json')))));
for (const how of ['devtools', 'simulate']) for (let i = 0; i < 5; i++) for (const k of i % 2 ? ['після', 'до'] : ['до', 'після']) LH[k].push({ how, l: await run(U[k], how) });
const sec = (x) => +(x / 1000).toFixed(1);
for (const k of ['до', 'після']) {
  const u = U[k]; res[k] = {};
  for (const how of ['devtools', 'simulate']) {
    const L = LH[k].filter((x) => x.how === how).map((x) => x.l), v = (id) => L.map((l) => l.audits[id].numericValue || 0), lcp = v('largest-contentful-paint');
    res[k][how] = { бал: med(L.map((l) => Math.round(l.categories.performance.score * 100))), 'головне фото, с': sec(med([...lcp])), 'усі заміри': lcp.map(sec).sort().join(' '), 'перший показ, с': sec(med(v('first-contentful-paint'))), 'блокування, мс': Math.round(med(v('total-blocking-time'))) };
    console.log(k, how, JSON.stringify(res[k][how]));
  }
  const L = LH[k].filter((x) => x.how === 'simulate').map((x) => x.l), e = LH[k][0].l.audits['largest-contentful-paint-element'];   // вага першого завантаження; у devtools сторінка живе довше, і новинки встигають догортатись
  res[k]['вага, КБ'] = Math.round(med(L.map((l) => l.audits['total-byte-weight'].numericValue)) / 1024); res[k]['зсув'] = +med(L.map((l) => l.audits['cumulative-layout-shift'].numericValue)).toFixed(3);
  res[k]['своє, КБ'] = med(L.map((l) => Math.round(l.audits['network-requests'].details.items.filter((x) => x.url.startsWith(u)).reduce((n, x) => n + x.transferSize, 0) / 1024)));
  console.log(k, 'вага', JSON.stringify({ всього: res[k]['вага, КБ'], своє: res[k]['своє, КБ'], зсув: res[k]['зсув'] }));
  try { console.log(k, 'найбільше на екрані:', e.details.items[0].items[0].node.snippet.slice(0, 120), JSON.stringify(e.details.items[1].items.map((x) => [x.phase, Math.round(x.timing)]))); } catch (_) {}
  if (k === 'після') console.log('найважче:', L[0].audits['network-requests'].details.items.sort((a, b) => b.transferSize - a.transferSize).slice(0, 14).map((x) => Math.round(x.transferSize / 1024) + ' ' + x.url.slice(0, 80)).join('\n  '));
  const b = await chromium.launch();
  for (const [n, w, h, m] of [['tel', 390, 844, true], ['comp', 1440, 900, false]]) {
    const c = await b.newContext({ viewport: { width: w, height: h }, isMobile: m, serviceWorkers: 'block' }), p = await c.newPage(); await p.route((x) => /googletagmanager|analytics|clarity|tawk|workers\.dev/.test(x.href), (r) => r.abort());
    await p.goto(u, { waitUntil: 'load' }); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(1200); await p.screenshot({ path: `${OUT}/golovna-${n}-${k === 'до' ? 'do' : 'pislia'}.png` });
    if (k === 'після') { const t = await p.evaluate(() => [...document.scripts].map((s) => s.src).filter((s) => /googletagmanager/.test(s))); const g = t.length === 2 && /GTM-TRSTGX5Z/.test(t[0]) && /AW-18636018151/.test(t[1]); if (!g) process.exitCode = 1; console.log((g ? 'OK   ' : 'ПОМИЛКА ') + `${n}: обидва лічильники Google підключено по одному разу`);
      // новинки: перша сама через 6 с, стрілка назад відкриває останню, фото завантажене
      const on = () => p.evaluate(() => { const a = document.querySelector('.hnw a.on'), i = a && a.querySelector('img'); return a ? [...a.parentNode.children].indexOf(a) + 1 + (i.naturalWidth > 0 ? ' фото є' : ' без фото') + ' ' + document.querySelectorAll('.hnw img[src]').length : '0'; });
      const z = await on(); await p.waitForTimeout(6500); const y = await on(); await p.locator('.hnv .pv').click(); await p.locator('.hnv .pv').click(); await p.waitForTimeout(1200); const x = await on();
      const cap = await p.locator('.hxai').innerText(), all = await p.locator('.hnw a').count(); const good = z === '0' && /^1 фото є [12]$/.test(y) && x.startsWith(all + ' фото є') && /Новинка/i.test(cap); if (!good) process.exitCode = 1; console.log((good ? 'OK   ' : 'ПОМИЛКА ') + `${n}: новинки гортаються, фото вантажаться по черзі →`, z, '|', y, '|', x, '|', cap.replace(/\s+/g, ' ')); }
    await c.close();
  }
  await b.close();
}
const d = res['після'], o = res['до']; // межа лише на власні файли: решта, близько 500 КБ, це лічильники Google, їх розмір не наш
const x = d.devtools['головне фото, с'], y = o.devtools['головне фото, с'];
const ok = d['своє, КБ'] < 800 && d['своє, КБ'] <= o['своє, КБ'] * 1.02 && x <= y * 1.1;   // «до» тепер уже пришвидшена головна, тож не важча за неї
 console.log((ok ? 'OK   ' : 'ПОМИЛКА ') + 'головна не важча й не повільніша'); process.exit(ok ? process.exitCode || 0 : 1);
