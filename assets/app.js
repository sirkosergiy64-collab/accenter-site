/* Застосунок Accenter (сайт, встановлений на телефон): реєструє service worker (sw.js).
   У режимі застосунку показує кнопку «Написати менеджеру» в Telegram, якщо TG = 1. */
(function () {
  if ('serviceWorker' in navigator) addEventListener('load', function () { navigator.serviceWorker.register('/sw.js').catch(function () {}); });
  var TG = 1;   // кнопка Telegram у застосунку: 1 — показувати, 0 — ні
  var app = (window.matchMedia && matchMedia('(display-mode: standalone)').matches) || navigator.standalone === true;
  if (!TG || !app || /^\/(office|panel)(\/|$)/.test(location.pathname)) return;
  var css = document.createElement('style');
  css.textContent = '.atg{position:fixed;left:14px;bottom:calc(22px + env(safe-area-inset-bottom));z-index:60;display:flex;align-items:center;gap:8px;height:48px;padding:0 18px 0 14px;border-radius:999px;background:#1d1a16;color:#f7f5f1;font:600 15px/1 Inter,system-ui,-apple-system,sans-serif;text-decoration:none;box-shadow:0 8px 24px rgba(0,0,0,.28)}' +
    '.atg svg{width:22px;height:22px;fill:#C9A063;flex:none}';
  document.head.appendChild(css);
  var a = document.createElement('a');
  a.className = 'atg'; a.href = 'https://t.me/accentrua'; a.rel = 'noopener';
  a.setAttribute('aria-label', 'Написати менеджеру в Telegram');
  a.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2.5 11.3 20.6 4.3c.8-.3 1.6.4 1.3 1.3l-3 14.2c-.2.9-1.2 1.3-2 .7l-4.6-3.4-2.3 2.2c-.3.3-.8.1-.8-.3l.2-3.6 8.2-7.4-10.1 6.3-4.3-1.4c-.9-.3-.9-1.5-.7-1.6z"/></svg>Написати менеджеру';
  document.body.appendChild(a);
})();
/* Microsoft Clarity (27.12.2026): записи відвідувань і теплові карти, проєкт zznj0sxw55.
   Працює там само, де аналітика Google (window.gtag): не на переадресаціях, не в офісі й не в панелі.
   Пристрої команди (вхід на /panel/ або /office/) не записуємо: там видно службові дані.
   У кабінеті Clarity стоїть маскування «Строго»: чат, кошикова заявка й усе, чого немає в списку нижче, приховане.
   Відкриваємо лише публічний вміст сторінки, а форми й відповіді з іменем усередині нього ховаємо знову. */
(function () {
  if (!window.gtag || /^\/(office|panel|ops|p)(\/|$)/.test(location.pathname)) return;
  try { if (localStorage.getItem('accMgr')) return; } catch (_) {}
  function mark(q, a) { [].forEach.call(document.querySelectorAll(q), function (e) { e.setAttribute(a, 'true'); }); }
  addEventListener('DOMContentLoaded', function () {   // після lead.js: його форма вже на сторінці
    mark('body>header,body>.axd,body>.bar,body>main,body>section,body>footer', 'data-clarity-unmask');
    mark('form,#lfs,.alf .alw,#partner-status,#partner-success,#mgr', 'data-clarity-mask');
    (function(c,l,a,r,i,t,y){
        c[a]=c[a]||function(){(c[a].q=c[a].q||[]).push(arguments)};
        t=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;
        y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);
    })(window, document, "clarity", "script", "zznj0sxw55");
  });
})();
