// Кнопки «Подивитись каталог» (scripts/katalohy.py) на телефоні 390 px і комп'ютері 1440 px у справжньому Chromium: справжні натискання, Telegram не відкривається.
// Запуск: PW=<тека з playwright> CHROME=<шлях до chromium> node scripts/tests/katalohy.mjs   (SHOT=<тека>: знімки)
import http from 'http'; import fs from 'fs'; import path from 'path'; import { createRequire } from 'module'; import { fileURLToPath } from 'url'; import { execSync } from 'child_process';
const R = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..'), TG = 'https://t.me/accentr_home/', SHOT = process.env.SHOT;
const pw = createRequire((process.env.PW || R) + '/')('playwright');
const T = { html: 'text/html; charset=utf-8', js: 'text/javascript', css: 'text/css', json: 'application/json', jpg: 'image/jpeg', svg: 'image/svg+xml' };
const srv = http.createServer((q, r) => { let p = decodeURIComponent(new URL(q.url, 'http://x').pathname); if (p.endsWith('/')) p += 'index.html'; const f = path.join(R, p); if (!f.startsWith(R) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end() } r.writeHead(200, { 'content-type': T[f.split('.').pop()] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r) }).listen(0);
const B = `http://127.0.0.1:${srv.address().port}`;
// що має бути на сторінці: з того самого файла даних
const want = {}; for (const k of JSON.parse(fs.readFileSync(R + '/scripts/katalohy.json', 'utf8'))) for (const d of k.de) { const [s, p] = d.split(':'); (want[s] ||= []).push(...(p ? p.split(',').map(i => k.p[i - 1]) : k.p)) }
const pages = Object.keys(want).flatMap(s => [['', s], ['/ru', s]].filter(([l]) => fs.existsSync(`${R}${l}/catalog/${s}/index.html`)).map(([l]) => [`${l}/catalog/${s}/`, want[s]]));
const b = await pw.chromium.launch({ executablePath: process.env.CHROME || undefined, args: process.env.CHROME_ARGS?.split(' ') || ['--no-sandbox'] });
console.log('версія', execSync('git rev-parse HEAD', { cwd: R }).toString().trim(), execSync('git status --porcelain', { cwd: R }).toString().trim() ? '(є незбережені зміни!)' : '(чисто)', '| Chromium', b.version());
let bad = 0, runs = 0;
// натиснути можна тільки те, що в центрі справді видно: не обрізане, нічим не накрите, не менше 44 px
const look = el => el.evaluate(e => { e.scrollIntoView({ block: 'center' }); const q = e.getBoundingClientRect(), h = document.elementFromPoint(q.x + q.width / 2, q.y + q.height / 2), o = []; if (q.left < 0 || q.right > innerWidth) o.push('за краєм'); if (!h || !(h === e || e.contains(h))) o.push('накрито'); if (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline') o.push('обрізано'); if (q.height < 43.5 || q.width < 43.5) { if (!e.closest('.ktt') || innerWidth < 760) o.push('мале ' + Math.round(q.width) + '×' + Math.round(q.height)) } return o });
for (const [w, h, m] of [[390, 844, true], [1440, 900, false]]) {
  const c = await b.newContext({ viewport: { width: w, height: h }, isMobile: m, hasTouch: m, deviceScaleFactor: m ? 2 : 1, serviceWorkers: 'block' }); let went = [];
  await c.route(u => u.hostname !== '127.0.0.1', r => { const u = r.request().url(); if (u.startsWith('https://t.me/')) went.push(u); return r.abort() });
  for (const [u, posts] of pages) {
    const p = await c.newPage(), e = [], err = []; p.on('pageerror', x => err.push(x.message));
    await p.goto(B + u, { waitUntil: 'load' }); await p.waitForTimeout(200); went = [];
    const n = () => p.evaluate(() => dataLayer.filter(a => a[0] === 'event' && (a[1] === 'channel_click' || a[1] === 'conversion')).map(a => a[1]));
    const press = async el => { const t0 = (await n()).length; went = []; const np = c.waitForEvent('page', { timeout: 4000 }).catch(() => null); m ? await el.tap() : await el.click(); const q = await np; await p.waitForTimeout(150); await q?.close(); return [went.slice(), (await n()).slice(t0).join('+')] };
    const top = p.locator('.ktt a'), one = await p.locator('.kt .ktb').count() === 1, name = u.replace(/\W+/g, '_').replace(/^_|_$/g, '');
    if (await top.count() !== 1 || await p.locator('.kt').count() !== 1) e.push('нема кнопки');
    for (const x of await look(top)) e.push('верх: ' + x); await p.evaluate(() => scrollTo(0, 0)); if (SHOT) await p.screenshot({ path: `${SHOT}/${w}_${name}_1-verkh.png` });
    let list = '';
    if (!one) {
      const t0 = (await n()).length; m ? await top.tap() : await top.click(); await p.waitForTimeout(700);
      const s = await p.evaluate(() => ({ o: document.querySelector('.kt details').open, y: document.querySelector('.kt h2').getBoundingClientRect().top, hb: Math.max(0, ...[...document.querySelectorAll('body *')].filter(x => ['fixed', 'sticky'].includes(getComputedStyle(x).position)).map(x => x.getBoundingClientRect()).filter(q => q.top <= 1 && q.width > innerWidth * .9 && q.height < 200 && q.height > 20).map(q => q.bottom)) }));
      if (!s.o) e.push('список не відкрився'); if (s.y < s.hb || s.y > h - 100) e.push(`заголовок не видно: y=${s.y}, шапка до ${s.hb}`); if ((await n()).length !== t0) e.push('розгортання рахується як перехід');
      list = `верх→список відкрито, заголовок y=${Math.round(s.y)} (шапка до ${Math.round(s.hb)})`;
    }
    if (SHOT) { if (one) await p.locator('.kt').scrollIntoViewIfNeeded(); await p.screenshot({ path: `${SHOT}/${w}_${name}_2-spysok.png` }) }
    const a = p.locator('.kt a'), got = await a.evaluateAll(x => x.map(i => i.getAttribute('href')));
    if (JSON.stringify(got) !== JSON.stringify(posts.map(i => TG + i))) e.push('не ті дописи: ' + got);
    for (let i = 0; i < got.length; i++) for (const x of await look(a.nth(i))) e.push(`${posts[i]}: ${x}`);
    const over = await p.evaluate(() => { const r = [...document.querySelectorAll('.kt h2,.kt>p,.kt summary,.kt li span,.kt a')].map(x => [x.textContent, x.getBoundingClientRect()]), o = []; for (let i = 0; i < r.length; i++) for (let j = i + 1; j < r.length; j++) { const [s, q] = r[i], [t, z] = r[j]; if (q.left < z.right - 1 && z.left < q.right - 1 && q.top < z.bottom - 1 && z.top < q.bottom - 1) o.push(s + ' × ' + t) } return o }); if (over.length) e.push('накладання: ' + over);
    if (await p.evaluate(() => document.documentElement.scrollWidth > innerWidth)) e.push('бічне прокручування');
    // справжні натискання: пряма кнопка («Відкрити») і остання частина багаточастинного каталогу
    const act = []; for (const [t, el] of one ? [['пряма', a.first()], ['верх', top]] : [['пряма', p.locator('.kt li div:not(:has(a+a)) a').first()], ['частина', p.locator('.kt li div a+a').last()]]) {
      if (!await el.count()) continue; const href = await el.getAttribute('href'), [g, ev] = await press(el); if (g[0] !== href || g.length !== 1) e.push(`${t}: перехід ${g} замість ${href}`); if (ev !== 'channel_click+conversion') e.push(`${t}: події ${ev}`); act.push(`${t} «${(await el.textContent()).trim()}» → /${href.slice(TG.length)} ${ev}`) }
    if (err.length) e.push('помилки JS: ' + err); runs++; if (e.length) bad++;
    console.log(e.length ? 'BUG' : 'OK ', w, u, '|', got.length, 'посил. |', [list, ...act].filter(Boolean).join(' | '), e.length ? '| ' + e.join('; ') : ''); await p.close();
  }
  await c.close();
}
console.log(`разом ${runs} (${pages.length} сторінок × 2 ширини), помилок ${bad}`); await b.close(); srv.close(); process.exit(bad ? 1 : 0);
