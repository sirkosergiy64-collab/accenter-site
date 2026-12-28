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
for (const [k, R] of [['до', A], ['після', B]]) {
  const u = await serve(R), L = [];
  for (let i = 0; i < 3; i++) {
    const f = `/tmp/lh-${i}.json`; await new Promise((ok, no) => { import('child_process').then(({ execFile }) => execFile('npx', ['--no-install', 'lighthouse', u, '--quiet', '--only-categories=performance', '--output=json', '--output-path=' + f, '--chrome-flags=--headless=new --no-sandbox', ...NO.map((n) => '--blocked-url-patterns=' + n)], { env: { ...process.env, CHROME_PATH: chromium.executablePath() } }, (e, o, er) => e ? no(new Error(er)) : ok())); });
    L.push(JSON.parse(fs.readFileSync(f)));
  }
  const v = (id) => med(L.map((l) => l.audits[id].numericValue || 0));
  res[k] = { бал: med(L.map((l) => Math.round(l.categories.performance.score * 100))), 'головне фото, с': +(v('largest-contentful-paint') / 1000).toFixed(1), 'перший показ, с': +(v('first-contentful-paint') / 1000).toFixed(1), 'зсув': +v('cumulative-layout-shift').toFixed(3), 'блокування, мс': Math.round(v('total-blocking-time')), 'вага, КБ': Math.round(v('total-byte-weight') / 1024), 'своє, КБ': med(L.map((l) => Math.round(l.audits['network-requests'].details.items.filter((x) => x.url.startsWith(u)).reduce((n, x) => n + x.transferSize, 0) / 1024))), запитів: L[0].audits['network-requests'].details.items.length };
  console.log(k, JSON.stringify(res[k]));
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
const ok = d['своє, КБ'] < 800 && d['вага, КБ'] < o['вага, КБ'] && d['головне фото, с'] <= o['головне фото, с']; console.log((ok ? 'OK   ' : 'ПОМИЛКА ') + 'головна легша й не повільніша'); process.exit(ok ? process.exitCode || 0 : 1);
