/* Онлайн-чат tawk.to — відповідає менеджер (застосунок tawk.to на телефоні).
   Стандартну кнопку tawk.to з вітанням і швидкими питаннями, що вискакують поверх сторінки, ховаємо:
   замість неї — своя кнопка чату; привітання й питання видно лише всередині відкритого чату. */
var Tawk_API = Tawk_API || {}, Tawk_LoadStart = new Date();
(function () {
  if (/^\/(office|panel)(\/|$)/.test(location.pathname)) return;   // внутрішній офіс: чат заважає нижньому меню
  var ready = false, want = false;
  var css = document.createElement('style');
  css.textContent = '.achat{position:fixed;right:14px;bottom:18px;z-index:60;width:56px;height:56px;border-radius:50%;border:0;background:#C9A063;box-shadow:0 8px 24px rgba(0,0,0,.28);display:grid;place-items:center;cursor:pointer;padding:0}' +
    '.achat svg{width:26px;height:26px;fill:#1d1a16}.achat i{position:absolute;top:6px;right:6px;width:12px;height:12px;border-radius:50%;background:#e0402f;border:2px solid #fff;display:none}.achat.n i{display:block}';
  document.head.appendChild(css);
  var b = document.createElement('button');
  b.className = 'achat'; b.type = 'button'; b.setAttribute('aria-label', 'Чат з менеджером');
  b.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H9l-5 4v-4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z"/></svg><i></i>';
  function open() { b.classList.remove('n'); if (!ready) { want = true; return; } Tawk_API.showWidget(); Tawk_API.maximize(); b.style.display = 'none'; }
  /* Google Analytics: відкриття чату, перше повідомлення клієнта, офлайн-форма tawk.to */
  function ga(ev, p) { try { if (window.gtag) gtag('event', ev, Object.assign({ page_path: location.pathname }, p || {})); } catch (_) {} }
  b.onclick = function () { ga('chat_open'); open(); };
  (document.body ? Promise.resolve() : new Promise(function (r) { document.addEventListener('DOMContentLoaded', r); })).then(function () { document.body.appendChild(b); });
  Tawk_API.onLoad = function () { ready = true; Tawk_API.hideWidget(); if (want) open(); };
  Tawk_API.onChatMinimized = function () { Tawk_API.hideWidget(); b.style.display = ''; };
  Tawk_API.onChatStarted = function () { ga('chat_start', { method: 'chat' }); };
  Tawk_API.onOfflineSubmit = function () { ga('generate_lead', { lead_source: 'chat_offline_form', method: 'chat' }); };
  Tawk_API.onChatMessageAgent = function () { if (b.style.display !== 'none') b.classList.add('n'); };
  var s1 = document.createElement('script'), s0 = document.getElementsByTagName('script')[0];
  s1.async = true; s1.src = 'https://embed.tawk.to/6b0ed07c120b2f2d81c20838/1k8otspec';
  s1.charset = 'UTF-8'; s1.setAttribute('crossorigin', '*');
  s0.parentNode.insertBefore(s1, s0);
})();
