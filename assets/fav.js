/* Обране на статичних сторінках (категорії, моделі, декор).
   Те саме сховище, що й у каталозі: localStorage 'accFav' = [артикули]. */
(() => {
  const K = 'accFav';
  const get = () => { try { return JSON.parse(localStorage.getItem(K) || '[]') } catch (_) { return [] } };
  const set = f => { try { localStorage.setItem(K, JSON.stringify(f)) } catch (_) {} };
  const HEART = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill-rule="evenodd" d="M8 8V7a4 4 0 0 1 8 0v1h2.6a1 1 0 0 1 1 .9l1 11a1 1 0 0 1-1 1.1H4.4a1 1 0 0 1-1-1.1l1-11a1 1 0 0 1 1-.9zm2 0h4V7a2 2 0 0 0-4 0z"/></svg>';

  const css = document.createElement('style');
  css.textContent = `
.c{position:relative}
.hf{position:absolute;top:10px;right:10px;z-index:2;width:42px;height:42px;border-radius:50%;border:0;background:rgba(255,255,255,.92);box-shadow:0 2px 8px rgba(0,0,0,.18);display:grid;place-items:center;cursor:pointer;padding:0}
.hf svg{width:21px;height:21px;fill:none;stroke:#6b6357;stroke-width:1.8}
.hf.on svg{fill:#C9A063;stroke:#C9A063}
.ffp{position:fixed;left:14px;right:auto;bottom:18px;z-index:50;display:none;align-items:center;gap:8px;padding:12px 16px;border-radius:99px;background:#C9A063;color:#1d1a16;font:600 15px Inter,system-ui,sans-serif;text-decoration:none;box-shadow:0 8px 24px rgba(0,0,0,.25)}
.ffp.show{display:inline-flex}.ffp svg{width:18px;height:18px;fill:#1d1a16}
@keyframes ffpb{50%{transform:scale(1.08)}}.ffp.b{animation:ffpb .35s}`;
  document.head.appendChild(css);

  const pill = document.createElement('a');
  pill.className = 'ffp'; pill.href = '/catalog/?fav';
  document.body.appendChild(pill);

  const hearts = [];
  document.querySelectorAll('article.c').forEach(c => {
    const img = c.querySelector('img[src*="/catalog/img/"]');
    if (!img || c.querySelector('.hf')) return;
    const m = img.getAttribute('src').match(/\/catalog\/img\/([^/?#]+)\.jpg/);
    if (!m) return;
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'hf'; b.dataset.a = decodeURIComponent(m[1]); b.innerHTML = HEART;
    c.appendChild(b); hearts.push(b);
  });
  const mf = document.querySelector('.mfav'), mn = document.querySelector('.mfn');

  /* Розмір і колір на картці (28.12.2026): у кошик іде саме те, що зараз вибрано на сторінці. */
  const Q = 'accFavQ', sel = mf ? [...document.querySelectorAll('.vsel')] : [];
  const getQ = () => { try { return JSON.parse(localStorage.getItem(Q) || '{}') || {} } catch (_) { return {} } };
  const saveSel = () => {
    if (!sel.length) return;
    const q = getQ(), s = q[mf.dataset.a] || { i: 0, q: 1 };
    sel.forEach(x => { const on = x.querySelector('button.on'); if (on) s[x.dataset.k] = +on.dataset.v });
    q[mf.dataset.a] = s;
    try { localStorage.setItem(Q, JSON.stringify(q)) } catch (_) {}
  };
  const showSel = () => {   // повернулись «Назад»: показуємо розмір, який зараз у кошику
    const s = mf && getQ()[mf.dataset.a];
    if (s) sel.forEach(x => {
      const v = +(s[x.dataset.k] || 0);
      if (!x.querySelector('button[data-v="' + v + '"]')) return;
      x.querySelectorAll('button').forEach(b => b.classList.toggle('on', +b.dataset.v === v));
      if (x.dataset.k === 'i') document.querySelectorAll('table.t tbody tr').forEach((r, n) => r.classList.toggle('sel', n === v));
    });
  };

  const ui = () => {
    const f = get();
    hearts.forEach(b => { const on = f.includes(b.dataset.a); b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); b.setAttribute('aria-label', on ? 'Прибрати з кошика' : 'Додати в кошик') });
    if (mf) { const on = f.includes(mf.dataset.a); mf.classList.toggle('on', on); mf.textContent = on ? '✓ У кошику' : '+ У кошик' }
    if (mn) mn.hidden = !f.length;
    pill.innerHTML = HEART + 'Кошик · ' + f.length + '<small style="font:500 12px Inter,sans-serif;opacity:.8;border-left:1px solid rgba(29,26,22,.3);padding-left:8px">✨ інтер\'єр</small>';
    pill.classList.toggle('show', f.length > 0);
  };
  const toggle = a => {
    let f = get(); const add = !f.includes(a);
    f = add ? f.concat(a) : f.filter(x => x !== a); set(f); ui();
    if (add) { pill.classList.remove('b'); void pill.offsetWidth; pill.classList.add('b') }
  };
  hearts.forEach(b => b.addEventListener('click', e => { e.preventDefault(); e.stopPropagation(); toggle(b.dataset.a) }));
  if (mf) mf.addEventListener('click', () => { if (!get().includes(mf.dataset.a)) saveSel(); toggle(mf.dataset.a) });
  addEventListener('storage', e => { if (e.key === K) ui() });
  addEventListener('pageshow', e => { if (e.persisted) showSel(); ui() });
  ui();
})();
