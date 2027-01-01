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

/* Microsoft Clarity: optional behavior analytics, public Ukrainian pages only. */
(function () {
  'use strict';
  if (location.origin !== 'https://accenter.agency') return;
  // Do not record devices that have a manager session; fail closed if storage is unavailable.
  try { if (localStorage.getItem('accMgr')) return; } catch (_) { return; }
  var path = location.pathname;
  var settings = path === '/privacy/' || path === '/privacy/index.html';
  var approvedPaths = ["/", "/catalog/", "/designers/", "/dostavka/", "/perevirka/", "/pro-nas/", "/fabryky/", "/interier/", "/faq/", "/vidguky/", "/garantiya/", "/catalog/zhurnalni-stoly/", "/catalog/bufety/", "/catalog/obidni-stoly/", "/catalog/prystavni-stolyky/", "/catalog/komody/", "/catalog/tualetni-stolyky/", "/catalog/shafy-vitryny/", "/catalog/tv-tumby/", "/catalog/krisla/", "/catalog/santekhnika/", "/catalog/terasa/", "/catalog/vohon-i-hryl/", "/catalog/miaki-mebli/", "/catalog/kartyny/", "/catalog/dekor/", "/catalog/svitylnyky/", "/catalog/svitylnyky/lyustry/", "/catalog/svitylnyky/torshery/", "/catalog/svitylnyky/bra/", "/catalog/svitylnyky/nastilni/", "/catalog/svitylnyky/nichnyky/", "/catalog/krisla/ofisni/", "/catalog/krisla/dlia-vidpochynku/", "/catalog/krisla/obidni/", "/catalog/santekhnika/kolorovi/", "/catalog/santekhnika/komplekty/", "/catalog/santekhnika/vanny/", "/catalog/santekhnika/smola/", "/catalog/santekhnika/umyvalnyky/", "/catalog/santekhnika/pidlohovi/", "/catalog/terasa/dyvany/", "/catalog/terasa/obidni/", "/catalog/terasa/krisla/", "/catalog/terasa/shezlonhy/", "/catalog/terasa/lizhka/", "/catalog/terasa/hoidalky/", "/catalog/terasa/parasoli/", "/catalog/vohon-i-hryl/kukhni/", "/catalog/vohon-i-hryl/hryli/", "/catalog/vohon-i-hryl/kamado/", "/catalog/vohon-i-hryl/pechi/", "/catalog/vohon-i-hryl/vohnyshcha/", "/catalog/miaki-mebli/dyvany/", "/catalog/miaki-mebli/kutovi/", "/catalog/miaki-mebli/lizhka/", "/catalog/komody/klasychni/", "/materialy/", "/materialy/bukle/", "/materialy/veliur/", "/materialy/travertyn/", "/materialy/marmur/", "/materialy/latun/", "/materialy/horikh/", "/materialy/dub/", "/materialy/rotanh/", "/materialy/shkira/", "/materialy/bukle/dyvany/", "/materialy/veliur/lizhka/", "/materialy/travertyn/zhurnalni-stoly/", "/materialy/travertyn/obidni-stoly/", "/materialy/travertyn/prystavni-stolyky/", "/materialy/travertyn/svitylnyky/", "/materialy/travertyn/vanny/", "/materialy/marmur/zhurnalni-stoly/", "/materialy/marmur/obidni-stoly/", "/materialy/marmur/prystavni-stolyky/", "/materialy/marmur/bufety/", "/materialy/marmur/torshery/", "/materialy/marmur/svitylnyky/", "/materialy/marmur/terasa/", "/materialy/latun/lyustry/", "/materialy/latun/svitylnyky/", "/materialy/horikh/lizhka/", "/materialy/horikh/zhurnalni-stoly/", "/materialy/horikh/bufety/", "/materialy/horikh/komody/", "/materialy/dub/lizhka/", "/materialy/dub/zhurnalni-stoly/", "/materialy/dub/bufety/", "/materialy/rotanh/terasa/", "/materialy/shkira/dyvany/", "/materialy/shkira/kutovi-dyvany/", "/materialy/shkira/lizhka/", "/materialy/shkira/krisla/", "/materialy/shkira/tualetni-stolyky/", "/catalog/perholy-altanky/", "/catalog/perholy-altanky/perholy/", "/catalog/perholy-altanky/altanky/"];
  var publicPage = approvedPaths.indexOf(path.replace(/index\.html$/, "")) !== -1 || /^\/catalog\/m\/[A-Z]{2}-\d{5}\/(?:index\.html)?$/.test(path);
  if (!publicPage && !settings) return;
  // Never collect private, arbitrary, or free-text URLs or search parameters.
  function safeURL() {
    var permitted = /^(?:utm_source|utm_medium|utm_campaign|utm_content|utm_term|utm_id|fbclid|gclid|gbraid|wbraid|campaign_id|adset_id|ad_id)$/;
    try {
      for (var pair of new URLSearchParams(location.search)) {
        if (!permitted.test(pair[0]) || !/^[a-zA-Z0-9_.%+-]{1,250}$/.test(pair[1])) return false;
      }
      if (location.hash && !/^#(?:partner-form|cat-\d+)$/.test(location.hash)) return false;
      if (document.referrer) {
        var previous = new URL(document.referrer);
        if (previous.origin === location.origin && /^\/(?:office|panel|admin|crm|checkout|account|partner)(?:\/|$)/i.test(previous.pathname)) return false;
      }
    } catch (_) { return false; }
    return true;
  }
  if (!settings && !safeURL()) return;
  var key = 'acc_clarity_choice_v1', project = 'zznj0sxw55', loaded = false;
  function choice() { try { return localStorage.getItem(key); } catch (_) { return null; } }
  function save(value) { try { localStorage.setItem(key, value); return localStorage.getItem(key) === value; } catch (_) { return false; } }
  function mask() {
    document.body.setAttribute('data-clarity-mask', 'true');
    document.querySelectorAll('form, #partner-status, #partner-success, #lfs, #sheet, #lfok, .chat, [data-clarity-private]').forEach(function (el) { el.setAttribute('data-clarity-mask', 'true'); });
  }
  function clearCookies() {
    ['_clck', '_clsk'].forEach(function (name) {
      document.cookie = name + '=; Max-Age=0; Path=/; SameSite=Lax; Secure';
      document.cookie = name + '=; Max-Age=0; Path=/; Domain=.accenter.agency; SameSite=Lax; Secure';
    });
  }
  function stop() {
    if (loaded && typeof window.clarity === 'function') {
      window.clarity('consentv2', { analytics_Storage: 'denied', ad_Storage: 'denied' });
      window.clarity('stop');
    }
    clearCookies();
  }
  function start() {
    if (!publicPage || loaded || choice() !== 'yes' || !safeURL()) return;
    // Don't override another existing tracker. A single project can own this page.
    if (typeof window.clarity === 'function' || document.querySelector('script[src*="clarity.ms/tag/"]')) return;
    mask();
    loaded = true;
    window.clarity = function () { (window.clarity.q = window.clarity.q || []).push(arguments); };
    window.clarity('consentv2', { analytics_Storage: 'granted', ad_Storage: 'denied' });
    var tag = document.createElement('script');
    tag.async = true; tag.src = 'https://www.clarity.ms/tag/' + project;
    tag.referrerPolicy = 'strict-origin-when-cross-origin';
    document.head.appendChild(tag);
    // If consent is withdrawn while the asynchronous script is loading, stop it when available too.
    tag.addEventListener('load', function () { if (choice() !== 'yes') stop(); });
  }
  function init() {
    if (!document.body || document.getElementById('acc-clarity-choice')) return;
    var panel = document.createElement('aside');
    panel.id = 'acc-clarity-choice';
    panel.setAttribute('aria-label', 'Необов’язкова аналітика');
    panel.setAttribute('data-clarity-mask', 'true');
    panel.style.cssText = 'box-sizing:border-box;margin:12px auto;padding:12px 16px;max-width:960px;width:calc(100% - 24px);background:#f7f5f1;color:#1d1a16;border:1px solid #c9a063;border-radius:10px;font:14px/1.45 Inter,system-ui,sans-serif;';
    var details = document.createElement('p'); details.style.cssText = 'margin:0 0 8px';
    var buttons = document.createElement('div'); buttons.style.cssText = 'display:flex;gap:8px;flex-wrap:wrap;align-items:center';
    var privacy = document.createElement('a'); privacy.href = '/privacy/#analytics-choice'; privacy.textContent = 'Детальніше'; privacy.style.cssText = 'color:inherit;text-decoration:underline;margin-left:8px';
    function button(label, value) {
      var b = document.createElement('button'); b.type = 'button'; b.textContent = label;
      b.style.cssText = 'font:inherit;border:1px solid #766e60;background:white;color:#1d1a16;padding:7px 12px;border-radius:6px;cursor:pointer;min-height:40px;';
      b.setAttribute('data-choice', value);
      b.addEventListener('click', function () {
        if (!save(value)) { stop(); details.textContent = 'Неможливо зберегти вибір. Аналітику не підключено.'; return; }
        if (value === 'yes') {
          if (loaded) { location.reload(); return; }
          start();
        } else stop();
        if (!settings) { opened = false; var footer = document.querySelector('footer'); if (footer) footer.appendChild(panel); }
        render();
      });
      return b;
    }
    var yes = button('Дозволити аналітику', 'yes');
    var no = button('Відмовитися', 'no');
    var change = document.createElement('button');
    change.type = 'button'; change.textContent = 'Налаштування аналітики';
    change.style.cssText = 'font:inherit;color:inherit;background:none;border:0;text-decoration:underline;cursor:pointer;padding:3px;';
    var opened = settings || !choice();
    change.addEventListener('click', function () { opened = !opened; render(); });
    function render() {
      var v = choice();
      details.textContent = v === 'yes' ? 'Аналітика Microsoft Clarity дозволена. Ви можете відкликати згоду.' : v === 'no' ? 'Аналітика Microsoft Clarity вимкнена.' : 'Дозволити Microsoft Clarity аналізувати кліки та прокрутку, щоб покращити сайт? Це необов’язково. Контактні поля маскуються.';
      yes.hidden = v === 'yes'; no.hidden = v === 'no';
      details.hidden = !opened; yes.hidden = yes.hidden || !opened; no.hidden = no.hidden || !opened; privacy.hidden = !opened;
      change.hidden = settings || !v;
      panel.style.margin = opened ? '12px auto' : '8px auto';
      if (opened && !settings && v === null) change.hidden = true;
    }
    buttons.append(yes, no, privacy, change); panel.append(details, buttons);
    if (settings) {
      var target = document.getElementById('analytics-choice');
      if (target) target.appendChild(panel); else document.body.appendChild(panel);
    } else {
      // Non-modal, no overlay over controls that bring leads. Only first visit prompts.
      var header = document.querySelector('header');
      if (header && header.parentNode === document.body) header.insertAdjacentElement('afterend', panel);
      else document.body.insertBefore(panel, document.body.firstChild);
      if (choice()) {
        var footer = document.querySelector('footer');
        if (footer) footer.appendChild(panel);
        opened = false;
      }
    }
    render();
    addEventListener('storage', function (e) {
      if (e.key !== key) return;
      if (choice() !== 'yes') stop(); else if (!loaded) start();
      render();
    });
    if (choice() === 'yes') start();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init, {once:true});
  else init();
})();
