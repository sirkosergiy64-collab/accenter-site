/* Кошик і «Обране»: спільне сховище для всіх сторінок (28.12.2026).
   accCart = [{a, s, c, q}]: артикул, назва розміру, назва кольору, кількість. Рядок впізнаємо за назвами, а не за номером
   у списку: після оновлення каталогу номер може вказувати на інший розмір. s чи c ще невідомі (undefined), поки каталог не
   завантажить дані (resolve). accLike = [артикули] «Обраного», accSel = {артикул: {s, c}}: останній вибір на сторінках.
   accFav (артикули рядків) лишається, його читає шапка сайту. За ним же старі кошики переносяться самі: артикул є в accFav,
   а рядка ще нема, тож розмір і колір беремо зі старого accFavQ. Старе сховище не стираємо. */
window.accCart = window.accCart || (function () {
  var MAX = 99;
  function rd(k, d) { try { var v = JSON.parse(localStorage.getItem(k)); return v && typeof v === 'object' ? v : d; } catch (_) { return d; } }
  function wr(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (_) {} }
  function arts(k) { var v = rd(k, []); return Array.isArray(v) ? v.filter(function (x, i) { return typeof x === 'string' && x && v.indexOf(x) === i; }) : []; }
  function num(q) { return Math.max(1, Math.min(MAX, Math.round(+q) || 1)); }
  function key(l) { return [l.a, l.s === undefined ? '?' : l.s, l.c === undefined ? '?' : l.c].join('|'); }
  function find(L, k) { for (var i = 0; i < L.length; i++) if (key(L[i]) === k) return i; return -1; }
  function get() {
    var f = arts('accFav'), raw = rd('accCart', []);
    var L = (Array.isArray(raw) ? raw : []).filter(function (l) { return l && f.indexOf(l.a) > -1; });
    f.forEach(function (a) {
      if (L.some(function (l) { return l.a === a; })) return;
      L.push(was(a) || { a: a, q: 1 });
    });
    return L;
  }
  function save(L) {
    wr('accCart', L); wr('accFav', L.map(function (l) { return l.a; }));
    try { dispatchEvent(new Event('acccart')); } catch (_) {}
  }
  /* Старий кошик пам'ятав лише номер варіанта. Номер → назва беремо зі знімка каталогу (catalog/legacy.json, scripts/legacy_variants.py),
     бо відтоді порядок міг змінитися. Номер, який за цей час означав різне, у знімку порожній: людина обирає сама. */
  var OLD = null, wait = null;
  function load() {
    if (OLD || wait) return wait;
    return wait = fetch('/catalog/legacy.json').then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (m) { OLD = m; dispatchEvent(new Event('accold')); }).catch(function () { wait = null; });   // не завантажився: рядок чекає, нічого не вгадуємо
  }
  function oldName(k, a, i, now) { var m = OLD[k][a]; return m ? m[i] || '' : now.length === 1 && !i ? now[0] : ''; }
  /* old(рядок, розміри, кольори, номер розміру для того, хто розміру не вибирав) → {s, c} або null, поки знімка нема */
  function old(l, sizes, colors, low) {
    if (l.i == null) return { s: sizes[low] || '', c: colors[0] || '' };
    if (!OLD) { load(); return null; }
    return { s: oldName('p', l.a, l.i, sizes), c: colors.length ? oldName('o', l.a, l.ci || 0, colors) : '' };
  }
  /* кошик чекає на знімок лише тоді, коли в ньому є рядок зі старим номером: тоді людина одразу бачить свій розмір, а не прохання обрати */
  function ready() { return get().some(function (l) { return l.s === undefined && l.i != null; }) ? Promise.race([load(), new Promise(function (f) { setTimeout(f, 4000); })]) : Promise.resolve(); }
  function put(L, l) { var i = find(L, key(l)); if (i > -1) L[i].q = num(L[i].q + l.q); else L.push(l); }
  function sel(a) { return rd('accSel', {})[a]; }
  /* розмір, вибраний ще на старому сайті (навіть якщо моделі в кошику не було) */
  function was(a) { var o = rd('accFavQ', {})[a]; return o ? { a: a, q: num(o.q), i: +o.i || 0, ci: +o.c || 0 } : null; }
  function setSel(a, s, c) { var m = rd('accSel', {}); m[a] = { s: s, c: c }; wr('accSel', m); }
  return {
    get: get, key: key, sel: sel, setSel: setSel, old: old, was: was, ready: ready,
    has: function (a, s, c) { return get().some(function (l) { return l.a === a && (s === undefined || (l.s === s && (l.c || '') === (c || ''))); }); },
    add: function (a, s, c) {
      var m = s === undefined ? sel(a) : null, L = get(), l = { a: a, q: 1 };
      if (m) { s = m.s; c = m.c; }
      if (s !== undefined) { l.s = s; l.c = c || ''; setSel(a, l.s, l.c); }
      else if ((m = was(a))) { l.i = m.i; l.ci = m.ci; }   // назву дасть каталог (old)
      put(L, l); save(L);
    },
    remove: function (k) { save(get().filter(function (l) { if (key(l) !== k) return true; if (l.s !== undefined) setSel(l.a, l.s, l.c); return false; })); },   // вибір пам'ятаємо: додадуть знову, буде той самий
    qty: function (k, q) { var L = get(), i = find(L, k); if (i > -1) { L[i].q = num(q); save(L); } },
    /* інший розмір чи колір у рядку; такий рядок уже є — кількість додається */
    change: function (k, s, c) {
      var L = get(), i = find(L, k); if (i < 0) return;
      var l = L[i], n = { a: l.a, s: s, c: c || '', q: l.q }, j = find(L, key(n));
      if (j > -1 && j !== i) { L[j].q = num(L[j].q + l.q); L.splice(i, 1); } else L[i] = n;
      setSel(n.a, n.s, n.c); save(L);
    },
    /* каталог знає назви: f(рядок) → {s, c}; null, якщо моделі вже нема */
    resolve: function (f) {
      var L = get(), out = [], ch = false;
      L.forEach(function (l) {
        var v = l.s === undefined ? f(l) : null;
        if (v) { ch = true; l = { a: l.a, s: v.s, c: v.c, q: l.q }; }
        put(out, l);
      });
      if (ch) save(out);
    },
    /* кнопка на плитці: додати, а якщо вже є — прибрати. Кілька штук чи розмірів одним дотиком не стираємо, відкриваємо кошик */
    toggle: function (a, s, c) {
      var L = get().filter(function (l) { return l.a === a && (s === undefined || (l.s === s && (l.c || '') === (c || ''))); });
      if (!L.length) { this.add(a, s, c); return true; }
      if (L.length > 1 || L[0].q > 1) { location.href = '/catalog/?fav'; return true; }
      this.remove(key(L[0])); return false;
    },
    likes: function () { return arts('accLike'); },
    like: function (a) { var f = arts('accLike'), on = f.indexOf(a) < 0; f = on ? f.concat(a) : f.filter(function (x) { return x !== a; }); wr('accLike', f); try { dispatchEvent(new Event('acclike')); } catch (_) {} return on; }
  };
})();
/* Номер спроби для заявки: та сама заявка (ті самі люди, моделі, сума) має той самий номер і після перезавантаження сторінки чи в іншій
   вкладці, доки сервер не підтвердив (done). Змінили хоч щось — номер новий. Сервер за номером не створює другої заявки. */
window.accRid = window.accRid || (function () {
  var K = 'accRid', DAY = 864e5, mem = {};
  function rd() { try { return JSON.parse(localStorage.getItem(K)) || {}; } catch (_) { return mem; } }
  function wr(m) { mem = m; try { localStorage.setItem(K, JSON.stringify(m)); } catch (_) {} }
  function hash(s) { for (var a = 5381, b = 52711, i = 0; i < s.length; i++) { a = a * 33 ^ s.charCodeAt(i); b = b * 31 ^ s.charCodeAt(i); } return (a >>> 0).toString(36) + (b >>> 0).toString(36); }   // самих контактів не зберігаємо
  return {
    get: function (what) {
      var m = rd(), h = hash(JSON.stringify(what)), now = Date.now(), k;
      for (k in m) if (!(m[k] && now - m[k].t < DAY)) delete m[k];
      if (!m[h]) m[h] = { t: now, id: now.toString(36) + Math.random().toString(36).slice(2, 12) + Math.random().toString(36).slice(2, 12) };
      wr(m); return m[h].id;
    },
    done: function (id) { var m = rd(); for (var k in m) if (m[k] && m[k].id === id) delete m[k]; wr(m); }
  };
})();
/* Плаваючий кошик на всіх сторінках сайту.
   Те саме сховище, що й скрізь: localStorage 'accFav' = [артикули].
   Кнопка кошика завжди внизу екрана, коли в кошику щось є; після додавання —
   коротке підтвердження «Додано в кошик · Відкрити». */
(function () {
  var P = location.pathname;
  if (/^\/(office|panel)\//.test(P)) return;
  if (document.readyState === 'loading') return;   // каталогу сховище потрібне раніше; кнопки малює відкладена копія цього ж файлу
  var second = !!document.querySelector('.acb');   // на сторінці вже працює cart.js зі старого кешу: додаємо лише «Обране»
  var onCart = P.indexOf('/catalog/') === 0 && /[?&]fav\b/.test(location.search);
  var K = 'accFav';
  function n() { try { return (JSON.parse(localStorage.getItem(K) || '[]') || []).length; } catch (_) { return 0; } }
  var BAG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill-rule="evenodd" d="M8 8V7a4 4 0 0 1 8 0v1h2.6a1 1 0 0 1 1 .9l1 11a1 1 0 0 1-1 1.1H4.4a1 1 0 0 1-1-1.1l1-11a1 1 0 0 1 1-.9zm2 0h4V7a2 2 0 0 0-4 0z"/></svg>';
  var css = document.createElement('style');
  css.textContent =
    '.ffp{display:none!important}' +
    '.acb{position:fixed;right:14px;bottom:calc(86px + env(safe-area-inset-bottom));z-index:55;display:flex;align-items:center;gap:8px;height:52px;padding:0 18px 0 14px;border-radius:99px;background:#C9A063;color:#1d1a16;font:600 15px Inter,system-ui,sans-serif;text-decoration:none;box-shadow:0 8px 24px rgba(0,0,0,.28);transform:translateY(140%);opacity:0;transition:transform .3s ease,opacity .3s ease}' +
    '.acb.on{transform:none;opacity:1}.acb svg{width:20px;height:20px;fill:#1d1a16}' +
    '.acb b{min-width:22px;height:22px;border-radius:99px;background:#1d1a16;color:#EEE8DC;font:700 12px/22px Inter,sans-serif;text-align:center;padding:0 6px}' +
    '@keyframes acbb{30%{transform:scale(1.15)}60%{transform:scale(.95)}}.acb.bump{animation:acbb .45s}' +
    '.axct{position:fixed;left:50%;bottom:calc(150px + env(safe-area-inset-bottom));z-index:56;transform:translate(-50%,20px);opacity:0;pointer-events:none;display:flex;align-items:center;gap:12px;max-width:calc(100vw - 28px);padding:11px 12px 11px 16px;border-radius:14px;background:#1d1a16;color:#EEE8DC;font:500 14px Inter,system-ui,sans-serif;box-shadow:0 10px 28px rgba(0,0,0,.3);transition:transform .25s ease,opacity .25s ease;white-space:nowrap}' +
    '.axct.on{transform:translate(-50%,0);opacity:1;pointer-events:auto}' +
    '.axct a{color:#1d1a16;background:#C9A063;border-radius:99px;padding:7px 12px;font-weight:600;text-decoration:none}' +
    '.axh2 span{position:absolute;top:2px;right:0;min-width:19px;height:19px;padding:0 5px;border-radius:99px;background:#C9A063;color:#1d1a16;font:700 11px/19px Inter,sans-serif;text-align:center;border:2px solid #1d1a16}.axh2 span[hidden]{display:none}.axw>.axh2{flex:none;margin:0 auto 0 -8px;width:38px;background:transparent}.axw>.axh2 svg{width:24px;height:24px;fill:none}@media(max-width:560px){.axw:has(>.axs)>.axh2{display:none}}' +
    /* телефон: кругла кнопка з кількістю, щоб не закривати назву й ціну; слово «Кошик» лишається для читача з екрана */
    '@media(max-width:560px){.acb{justify-content:center;gap:0;width:48px;height:48px;padding:0;right:18px;font-size:0}.acb b{position:absolute;top:-5px;right:-5px;min-width:22px;height:22px;padding:0 5px;box-sizing:border-box;border-radius:99px;background:#1d1a16;color:#EEE8DC;border:2px solid #F6F3EE;font:700 11px/18px Inter,sans-serif;text-align:center}}' +
    '@media(min-width:900px){.acb{right:22px;bottom:92px}}';
  document.head.appendChild(css);
  var b = document.createElement('a');
  b.className = 'acb'; b.href = '/catalog/?fav'; b.setAttribute('aria-label', 'Відкрити кошик');
  b.innerHTML = BAG + 'Кошик <b>0</b>';
  var t = document.createElement('div');
  t.className = 'axct'; t.setAttribute('role', 'status');
  t.innerHTML = '<span>✓ Додано в кошик</span><a href="/catalog/?fav">Відкрити</a>';
  function mount() { if (second || document.getElementById('ffab')) return; document.body.appendChild(b); document.body.appendChild(t); upd(false); }
  var last = n(), tt, lastA = '';
  function upd(anim) {
    var c = n();
    if (anim && c > last && !second) { try { if (window.gtag) gtag('event', 'add_to_cart', { item_id: lastA, items: lastA ? [{ item_id: lastA }] : [], page_path: P }); } catch (_) {} }
    b.querySelector('b').textContent = c; b.setAttribute('aria-label', 'Кошик, позицій: ' + c);
    b.classList.toggle('on', c > 0 && !onCart);
    if (anim && c > last && !onCart) {
      b.classList.remove('bump'); void b.offsetWidth; b.classList.add('bump');
      t.classList.add('on'); clearTimeout(tt); tt = setTimeout(function () { t.classList.remove('on'); }, 2600);
    }
    last = c;
  }
  if (document.body) mount(); else document.addEventListener('DOMContentLoaded', mount);
  document.addEventListener('click', function (e) { var a = e.target.closest && e.target.closest('[data-a]'); lastA = a ? a.getAttribute('data-a') : ''; setTimeout(function () { upd(true); }, 80); }, true);
  /* «Обране» у шапці й меню, поряд із кошиком */
  var RU = P.indexOf('/ru/') === 0, NM = RU ? 'Избранное' : 'Обране', h;
  function heart() {
    var k = document.querySelector('.axc .axk'), m = document.querySelector('.axp a[href="/catalog/?fav"]');
    if (!k || document.querySelector('.axh2')) return;
    h = document.createElement('a'); h.className = 'axi axk axh2'; h.href = '/catalog/?like'; h.setAttribute('aria-label', NM);
    h.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" aria-hidden="true"><path d="M12 20.3S3.6 15.4 3.6 9.3a4.6 4.6 0 0 1 8.4-2.6 4.6 4.6 0 0 1 8.4 2.6c0 6.1-8.4 11-8.4 11z"/></svg><span hidden>0</span>';
    /* на телефоні сердечко стоїть ліворуч біля меню, інакше накриває логотип; на головній там пошук, тому «Обране» лише в меню */
    var B = document.querySelector('.axb'), mq = matchMedia('(max-width:560px)');
    var place = function () { if (mq.matches && B) B.parentNode.insertBefore(h, B.nextSibling); else k.parentNode.insertBefore(h, k); };
    place(); if (mq.addEventListener) mq.addEventListener('change', place);
    if (m) { var a = document.createElement('a'); a.href = '/catalog/?like'; a.textContent = NM; m.parentNode.insertBefore(a, m); }
    likes();
  }
  function likes() { var s = h && h.querySelector('span'), c = accCart.likes().length; if (s) { s.textContent = c; s.hidden = !c; } }
  if (document.body) heart(); else document.addEventListener('DOMContentLoaded', heart);
  addEventListener('acclike', likes);
  addEventListener('acccart', function () { if (window.axK) axK(); setTimeout(function () { upd(true); }, 80); });
  addEventListener('storage', function () { upd(false); likes(); });
  addEventListener('pageshow', function () { last = n(); upd(false); likes(); });
})();
