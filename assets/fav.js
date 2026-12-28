/* Кошик і «Обране» на статичних сторінках (категорії, стилі, моделі). Сховище: accCart у cart.js. */
(() => {
  const C = window.accCart;
  if (!C) {   // у кеші ще старий cart.js: беремо свіжий і починаємо знову
    if (window.accFavTry) return; window.accFavTry = 1;
    for (const u of ['/assets/cart.js?v=3', '/assets/fav.js?v=3']) { const s = document.createElement('script'); s.src = u; s.async = false; document.head.appendChild(s) }
    return;
  }
  const RU = location.pathname.startsWith('/ru/');
  const T = RU ? { add: 'Добавить в корзину', del: 'Убрать из корзины', like: 'Добавить в избранное', unlike: 'Убрать из избранного' }
    : { add: 'Додати в кошик', del: 'Прибрати з кошика', like: 'Додати в обране', unlike: 'Прибрати з обраного' };
  const BAG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill-rule="evenodd" d="M8 8V7a4 4 0 0 1 8 0v1h2.6a1 1 0 0 1 1 .9l1 11a1 1 0 0 1-1 1.1H4.4a1 1 0 0 1-1-1.1l1-11a1 1 0 0 1 1-.9zm2 0h4V7a2 2 0 0 0-4 0z"/></svg>';
  const HEART = '<svg viewBox="0 0 24 24" aria-hidden="true"><path stroke-linejoin="round" d="M12 20.3S3.6 15.4 3.6 9.3a4.6 4.6 0 0 1 8.4-2.6 4.6 4.6 0 0 1 8.4 2.6c0 6.1-8.4 11-8.4 11z"/></svg>';

  const css = document.createElement('style');
  css.textContent = `
.c,.gal{position:relative}
.hf,.hl{position:absolute;top:10px;right:10px;z-index:2;width:42px;height:42px;border-radius:50%;border:0;background:rgba(255,255,255,.92);box-shadow:0 2px 8px rgba(0,0,0,.18);display:grid;place-items:center;cursor:pointer;padding:0}
.c .hf{top:60px}
article.c.t .hl{width:34px;height:34px;top:8px;right:8px}article.c.t .hf{top:50px}article.c.t .hl svg{width:17px;height:17px}
.hf svg,.hl svg{width:21px;height:21px;fill:none;stroke:#6b6357;stroke-width:1.8}
.hf.on svg,.hl.on svg{fill:#C9A063;stroke:#C9A063}`;
  document.head.appendChild(css);

  const bags = [], likes = [];
  const btn = (box, cls, a, svg, list) => {
    const b = document.createElement('button');
    b.type = 'button'; b.className = cls; b.dataset.a = a; b.innerHTML = svg;
    box.appendChild(b); list.push(b);
  };
  document.querySelectorAll('article.c').forEach(c => {
    const img = c.querySelector('img[src*="/catalog/img/"]');
    if (!img || c.querySelector('.hf')) return;
    const m = img.getAttribute('src').match(/\/catalog\/img\/([^/?#]+)\.jpg/);
    if (!m) return;
    const a = decodeURIComponent(m[1]);
    btn(c, 'hl', a, HEART, likes); btn(c, 'hf', a, BAG, bags);
  });

  /* Картка моделі: у кошик іде саме те, що зараз вибрано на сторінці. Назви розмірів беремо з таблиці цін (вона є завжди). */
  const mf = document.querySelector('.mfav'), mn = document.querySelector('.mfn'), A = mf && mf.dataset.a;
  const rows = mf ? [...document.querySelectorAll('table.t tbody tr')] : [];
  const names = k => k === 'i' ? rows.map(r => r.cells[0].textContent.trim()) : [...document.querySelectorAll('.vsel[data-k="c"] button')].map(b => b.textContent.trim());
  const at = k => { const l = [...document.querySelectorAll(`.vsel[data-k="${k}"] button`)]; return Math.max(0, l.findIndex(b => b.classList.contains('on'))) };
  const now = () => ({ s: names('i')[at('i')] || '', c: names('c')[at('c')] || '' });
  const show = (k, v) => {
    if (v < 0) return;
    document.querySelectorAll(`.vsel[data-k="${k}"] button`).forEach((b, n) => b.classList.toggle('on', n === v));
    if (k === 'i' && document.querySelector('.vsel[data-k="i"]')) rows.forEach((r, n) => r.classList.toggle('sel', n === v));
  };
  /* найдешевший рядок таблиці: його ціну видно в каталозі, звідки додали модель, не вибираючи розмір */
  const low = () => { const v = rows.map(r => Math.min(...[...r.cells].slice(1).map(c => +c.textContent.replace(/\D/g, '') || Infinity))); return Math.max(0, v.indexOf(Math.min(...v))) };
  const showSel = () => {
    if (!mf) return;
    C.resolve(l => l.a !== A ? null : C.old(l, names('i'), names('c'), low()));
    const L = C.get().filter(l => l.a === A), w = C.was(A), m = C.sel(A) || L[0] || w && C.old(w, names('i'), names('c'));   // останній вибір, без нього те, що в кошику, далі вибір зі старого сайту
    if (m && m.s) { show('i', names('i').indexOf(m.s)); show('c', names('c').indexOf(m.c)) }
  };

  const ui = () => {
    const L = C.get(), k = C.likes(), set = (b, on, x, y) => { b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); b.setAttribute('aria-label', on ? y : x) };
    bags.forEach(b => set(b, L.some(l => l.a === b.dataset.a), T.add, T.del));
    likes.forEach(b => set(b, k.includes(b.dataset.a), T.like, T.unlike));
    if (mf) { const v = now(), on = C.has(A, v.s, v.c); mf.classList.toggle('on', on); mf.textContent = on ? '✓ У кошику' : '+ У кошик' }
    if (mn) mn.hidden = !L.length;
  };
  bags.forEach(b => b.addEventListener('click', e => { e.preventDefault(); e.stopPropagation(); C.toggle(b.dataset.a) }));
  if (mf) {
    const g = document.querySelector('.gal') || document.querySelector('.ph');
    if (g) btn(g, 'hl', A, HEART, likes);
    mf.addEventListener('click', () => { const v = now(); C.toggle(A, v.s, v.c) });
    document.querySelectorAll('.vsel button').forEach(b => b.addEventListener('click', () => { const v = now(); C.setSel(A, v.s, v.c); ui() }));
  }
  likes.forEach(b => b.addEventListener('click', e => { e.preventDefault(); e.stopPropagation(); C.like(b.dataset.a) }));
  addEventListener('acccart', ui); addEventListener('acclike', ui);
  addEventListener('storage', e => { if (/^acc(Cart|Fav|Like)$/.test(e.key)) ui() });
  addEventListener('pageshow', e => { if (e.persisted) { showSel(); ui() } });
  addEventListener('accold', () => { showSel(); ui() });
  showSel(); ui();
})();
