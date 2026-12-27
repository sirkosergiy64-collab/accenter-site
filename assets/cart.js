/* Плаваючий кошик на всіх сторінках сайту.
   Те саме сховище, що й скрізь: localStorage 'accFav' = [артикули].
   Кнопка кошика завжди внизу екрана, коли в кошику щось є; після додавання —
   коротке підтвердження «Додано в кошик · Відкрити». */
(function () {
  var P = location.pathname;
  if (/^\/(office|panel)\//.test(P)) return;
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
    '@media(min-width:900px){.acb{right:22px;bottom:92px}}';
  document.head.appendChild(css);
  var b = document.createElement('a');
  b.className = 'acb'; b.href = '/catalog/?fav'; b.setAttribute('aria-label', 'Відкрити кошик');
  b.innerHTML = BAG + 'Кошик <b>0</b>';
  var t = document.createElement('div');
  t.className = 'axct'; t.setAttribute('role', 'status');
  t.innerHTML = '<span>✓ Додано в кошик</span><a href="/catalog/?fav">Відкрити</a>';
  function mount() { if (document.getElementById('ffab')) return; document.body.appendChild(b); document.body.appendChild(t); upd(false); }
  var last = n(), tt, lastA = '';
  function upd(anim) {
    var c = n();
    if (anim && c > last) { try { if (window.gtag) gtag('event', 'add_to_cart', { item_id: lastA, items: lastA ? [{ item_id: lastA }] : [], page_path: P }); } catch (_) {} }
    b.querySelector('b').textContent = c;
    b.classList.toggle('on', c > 0 && !onCart);
    if (anim && c > last && !onCart) {
      b.classList.remove('bump'); void b.offsetWidth; b.classList.add('bump');
      t.classList.add('on'); clearTimeout(tt); tt = setTimeout(function () { t.classList.remove('on'); }, 2600);
    }
    last = c;
  }
  if (document.body) mount(); else document.addEventListener('DOMContentLoaded', mount);
  document.addEventListener('click', function (e) { var a = e.target.closest && e.target.closest('[data-a]'); lastA = a ? a.getAttribute('data-a') : ''; setTimeout(function () { upd(true); }, 80); }, true);
  addEventListener('storage', function () { upd(false); });
  addEventListener('pageshow', function () { last = n(); upd(false); });
})();
