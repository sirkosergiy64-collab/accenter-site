/* Онлайн-чат tawk.to — відповідає менеджер (застосунок tawk.to на телефоні).
   Стандартну кнопку tawk.to з вітанням і швидкими питаннями, що вискакують поверх сторінки, ховаємо:
   замість неї — своя кнопка чату; привітання й питання видно лише всередині відкритого чату. */
var Tawk_API = Tawk_API || {}, Tawk_LoadStart = new Date();
(function () {
  if (/^\/(office|panel)(\/|$)/.test(location.pathname)) return;   // внутрішній офіс: чат заважає нижньому меню
  var ready = false, want = false, failed = false, closed = false, wt;
  var DIRECT = 'https://tawk.to/chat/6b0ed07c120b2f2d81c20838/1k8otspec';   // той самий чат окремою сторінкою
  var css = document.createElement('style');
  css.textContent = '.achat{position:fixed;right:14px;bottom:18px;z-index:60;width:56px;height:56px;border-radius:50%;border:0;background:#C9A063;box-shadow:0 8px 24px rgba(0,0,0,.28);display:grid;place-items:center;cursor:pointer;padding:0}' +
    '.achat svg{width:26px;height:26px;fill:#1d1a16}.achat i{position:absolute;top:6px;right:6px;width:12px;height:12px;border-radius:50%;background:#e0402f;border:2px solid #fff;display:none}.achat.n i{display:block}@keyframes achw{50%{opacity:.55}}.achat.w{animation:achw 1s infinite}' +
    '.achf{position:fixed;right:14px;bottom:84px;z-index:61;width:min(300px,calc(100vw - 28px));background:#fff;border:1px solid #e6dccb;border-radius:16px;box-shadow:0 14px 34px rgba(0,0,0,.22);padding:16px 14px 10px;font:400 14px/1.45 Inter,system-ui,sans-serif;color:#1d1a16}.achf[hidden]{display:none}' +
    '.achf b{display:block;font:600 16px Inter,system-ui,sans-serif;margin:0 26px 4px 2px}.achf span{display:block;color:#6f685e;font-size:13px;margin:0 2px 8px}' +
    '.achf a{display:block;padding:11px 12px;border-radius:10px;color:#1d1a16;text-decoration:none;font-weight:500}.achf a:hover{background:#f5efe4}' +
    '.achf button{position:absolute;top:8px;right:8px;width:32px;height:32px;border:0;background:none;font-size:22px;line-height:1;color:#8a8073;cursor:pointer}';
  document.head.appendChild(css);
  var b = document.createElement('button');
  b.className = 'achat'; b.type = 'button'; b.setAttribute('aria-label', 'Чат з менеджером');
  b.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H9l-5 4v-4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z"/></svg><i></i>';
  /* Якщо чат tawk.to не завантажився (блокувальник реклами, браузер Instagram, повільний інтернет) — не мовчимо:
     показуємо запасні способи (14.12.2026).
     27.12.2026: чекаємо до 6 с (кнопка блимає, щоб було видно, що дотик спрацював); якщо скрипт чату заблоковано,
     показуємо запасне одразу; після відкриття перевіряємо, що вікно справді на екрані; першим пунктом стоїть
     той самий чат окремою сторінкою. Якщо чат довантажився пізніше, відкриваємо його самі. */
  var fb;
  function fallback() {
    ga('chat_fallback');
    if (!fb) {
      fb = document.createElement('div'); fb.className = 'achf'; fb.setAttribute('role', 'dialog'); fb.setAttribute('aria-label', 'Зв’язатися з менеджером');
      fb.innerHTML = '<button type="button" aria-label="Закрити">×</button><b>Напишіть менеджеру</b><span>Чат тут не відкрився. Оберіть, як вам зручно.</span>' +
        '<a href="' + DIRECT + '" target="_blank" rel="noopener">Відкрити чат на окремій сторінці</a><a href="https://t.me/accentrua" target="_blank" rel="noopener">Telegram · @accentrua</a><a href="viber://chat?number=%2B380735058504">Viber · 073 505 85 04</a><a href="tel:+380735058504">Подзвонити · 073 505 85 04</a>';
      fb.querySelector('button').onclick = function () { fb.hidden = true; want = false; };
      fb.addEventListener('click', function (e) { var a = e.target.closest && e.target.closest('a'); if (!a) return; want = false; if (a.href === DIRECT) { ga('chat_direct'); return; } ga('contact_click', { method: a.href.indexOf('t.me') > -1 ? 'telegram' : a.href.indexOf('viber') > -1 ? 'viber' : 'phone', link_location: 'chat_fallback' }); });
      document.body.appendChild(fb);
    }
    fb.hidden = false;
  }
  function busy(on) { clearTimeout(wt); b.classList.toggle('w', on); }
  /* чи справді вікно чату на екрані: велике видиме вікно tawk.to (z-index понад 100000) */
  function shown() {
    return [].some.call(document.querySelectorAll('iframe'), function (f) {
      var r = f.getBoundingClientRect(), c = getComputedStyle(f);
      return r.width > 250 && r.height > 300 && r.top < innerHeight && r.bottom > 0 && c.visibility !== 'hidden' && +c.zIndex > 1e5;
    });
  }
  function open() {
    b.classList.remove('n');
    if (!ready) {
      want = true;
      if (failed) { fallback(); return; }
      busy(true);
      wt = setTimeout(function () {
        busy(false); if (ready) return;
        if (Tawk_API.maximize) { ready = true; open(); } else fallback();   // чат є, а onLoad не прийшов
      }, 6000);
      return;
    }
    want = false; busy(false);
    if (fb) fb.hidden = true;
    try { Tawk_API.showWidget(); Tawk_API.maximize(); } catch (_) {}
    b.style.display = 'none';
    setTimeout(function () { if (!closed && !shown()) { b.style.display = ''; fallback(); } }, 2500);
  }
  /* Google Analytics: відкриття чату, перше повідомлення клієнта, офлайн-форма tawk.to */
  function ga(ev, p) { try { if (window.gtag) gtag('event', ev, Object.assign({ page_path: location.pathname }, p || {})); } catch (_) {} }
  /* iPhone і iPad (Safari та браузери Threads, Instagram): вбудоване вікно tawk.to там завантажується, але на екрані
     не з'являється (Сергій перевірив 27.12.2026), тож одразу відкриваємо той самий чат окремою сторінкою. */
  var IOS = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  function direct() {
    ga('chat_direct');
    var w = window.open(DIRECT, '_blank');
    if (w) w.opener = null; else location.href = DIRECT;
  }
  b.onclick = function () { ga('chat_open'); if (IOS) { direct(); return; } closed = false; open(); };
  (document.body ? Promise.resolve() : new Promise(function (r) { document.addEventListener('DOMContentLoaded', r); })).then(function () { document.body.appendChild(b); });
  Tawk_API.onLoad = function () { ready = true; Tawk_API.hideWidget(); if (want) open(); };
  Tawk_API.onChatMinimized = function () { closed = true; Tawk_API.hideWidget(); b.style.display = ''; };
  Tawk_API.onChatStarted = function () { ga('chat_start', { method: 'chat' }); };
  Tawk_API.onOfflineSubmit = function () { ga('generate_lead', { lead_source: 'chat_offline_form', method: 'chat' }); };
  Tawk_API.onChatMessageAgent = function () { if (b.style.display !== 'none') b.classList.add('n'); };
  var s1 = document.createElement('script'), s0 = document.getElementsByTagName('script')[0];
  s1.async = true; s1.src = 'https://embed.tawk.to/6b0ed07c120b2f2d81c20838/1k8otspec';
  s1.charset = 'UTF-8'; s1.setAttribute('crossorigin', '*');
  s1.onerror = function () { failed = true; if (want) { busy(false); fallback(); } };
  s0.parentNode.insertBefore(s1, s0);
})();
