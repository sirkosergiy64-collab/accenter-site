/* Коротка форма «Залишити заявку» (22.12.2026): головна, сторінки каталогу й картки моделей.
   Заявка йде тим самим шляхом, що й заявка з кошика: Worker /lead → Telegram Сергію + список заявок у панелі.
   Конверсія лише після успішної відповіді: dataLayer lead_submit, gtag generate_lead, awc('lead').
   Поруч — лід-магніт «Отримати каталоги в Телеграмі» (окрема подія telegram_catalog_click). */
(function () {
  var TG_CATALOG = 'https://t.me/accentr_home';   // куди веде кнопка каталогів (канал або особистий @accentrua) — одне значення
  var P = location.pathname, Q = location.search;
  var RU = P.indexOf('/ru/') === 0;
  var card = /^\/catalog\/m\/[^/]+\/?$/.test(P);
  var home = P === '/' || P === '/index.html';
  var cat = !card && /^\/(ru\/)?catalog\//.test(P) && !(P === '/catalog/' && /[?&]fav\b/.test(Q));
  if (!home && !card && !cat) return;

  var T = RU ? {
    h: 'Оставить заявку', hc: 'Оставить заявку на эту модель',
    s: 'Оставьте имя и телефон — менеджер свяжется, подберёт модель и рассчитает цену под ключ. Это ещё не оплата.',
    name: 'Имя', phone: 'Телефон', via: 'Как удобнее связаться', msg: 'Комментарий', opt: '(необязательно)', ph: 'Цвет, размер, город доставки…',
    agree: 'Даю согласие на обработку моих персональных данных согласно <a href="/privacy/" target="_blank">Политике конфиденциальности</a>',
    send: 'Отправить заявку', sending: 'Отправляем…', call: 'Звонок',
    eName: 'Укажите, как к вам обращаться.', ePhone: 'Проверьте номер телефона.', eAgree: 'Нужно согласие на обработку персональных данных.',
    eLimit: 'Слишком много попыток. Напишите нам в Telegram.', eFail: 'Не удалось отправить. Напишите нам в Telegram или позвоните: 073 505 85 04.',
    ok: function (n, v, id) { return 'Спасибо, ' + n + '! Менеджер свяжется с вами ' + (v === 'Дзвінок' ? 'по телефону' : 'в ' + v) + ' в ближайшее время. Номер заявки: ' + id + '.'; },
    okH: 'Заявка получена', tgQ: 'Ещё выбираете?', tgB: 'Получить каталоги в Телеграме'
  } : {
    h: 'Залишити заявку', hc: 'Залишити заявку на цю модель',
    s: 'Залиште ім’я і телефон — менеджер зв’яжеться, підбере модель і розрахує ціну під ключ. Це ще не оплата.',
    name: 'Ім’я', phone: 'Телефон', via: 'Як зручніше зв’язатися', msg: 'Коментар', opt: '(необов’язково)', ph: 'Колір, розмір, місто доставки…',
    agree: 'Даю згоду на обробку моїх персональних даних згідно з <a href="/privacy/" target="_blank">Політикою конфіденційності</a>',
    send: 'Надіслати заявку', sending: 'Надсилаємо…', call: 'Дзвінок',
    eName: 'Вкажіть, як до вас звертатися.', ePhone: 'Перевірте номер телефону.', eAgree: 'Потрібна згода на обробку персональних даних.',
    eLimit: 'Забагато спроб. Напишіть нам у Telegram.', eFail: 'Не вдалося надіслати. Напишіть нам у Telegram або подзвоніть: 073 505 85 04.',
    ok: function (n, v, id) { return 'Дякуємо, ' + n + '! Менеджер зв’яжеться з вами ' + (v === 'Дзвінок' ? 'телефоном' : 'у ' + v) + ' найближчим часом. Номер заявки: ' + id + '.'; },
    okH: 'Заявку отримано', tgQ: 'Ще обираєте?', tgB: 'Отримати каталоги в Телеграмі'
  };
  var VIA = [['Дзвінок', T.call], ['Viber', 'Viber'], ['WhatsApp', 'WhatsApp'], ['Telegram', 'Telegram']];
  var src = home ? 'home' : card ? 'card' : 'catalog';
  var tgUrl = TG_CATALOG + '?utm_source=site&utm_medium=button&utm_campaign=catalogs&utm_content=' + src;

  var css = document.createElement('style');
  css.textContent =
    '.alf{max-width:640px;margin:28px auto;padding:22px 20px;border-radius:18px;background:#1d1a16;color:#EEE8DC;font:400 15px/1.5 Inter,system-ui,sans-serif;box-sizing:border-box}' +
    '.pi .alf{margin:16px 0 0}.wrap+.alf,main+.alf{margin-left:auto;margin-right:auto}' +
    '@media(max-width:680px){.alf{margin-left:14px;margin-right:14px}.pi .alf{margin-left:0;margin-right:0}}' +
    '.alf h2{font:500 22px Lora,serif;color:#C9A063;margin:0 0 4px}.alf .als{color:#cfc5b5;font-size:14px;margin:0 0 6px}' +
    '.alf label{display:block;font:600 13px Inter,sans-serif;color:#cfc6b6;margin:10px 0 0}.alf label small{font-weight:400;color:#8f877b}' +
    '.alf input:not([type=checkbox]),.alf textarea{display:block;width:100%;box-sizing:border-box;margin-top:5px;min-height:46px;padding:10px 12px;border-radius:12px;border:1px solid #3a352e;background:#2a2620;color:#EEE8DC;font:16px Inter,sans-serif;-webkit-appearance:none;appearance:none}' +
    '.alf textarea{min-height:58px;resize:vertical}.alf input:focus,.alf textarea:focus{outline:2px solid #C9A063;border-color:transparent}' +
    '.alf .alv{margin:10px 0 0;font:600 13px Inter,sans-serif;color:#cfc6b6}.alf .alv div{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin-top:6px}' +
    '@media(max-width:400px){.alf .alv div{grid-template-columns:repeat(2,1fr)}}' +
    '.alf .alv button{min-height:42px;padding:0 6px;border-radius:99px;border:1px solid #3a352e;background:none;color:#EEE8DC;font:600 14px Inter,sans-serif;cursor:pointer}.alf .alv button.on{background:#C9A063;border-color:#C9A063;color:#1d1a16}' +
    '.alf .ala{display:flex;gap:10px;align-items:flex-start;font:400 13px/1.4 Inter,sans-serif;color:#a69e92;margin-top:14px}.alf .ala input{width:20px;height:20px;flex:none;margin:1px 0 0;accent-color:#C9A063}.alf a{color:#C9A063}' +
    '.alf .alhp{position:absolute!important;left:-9999px;width:1px;height:1px;opacity:0}.alf .ale{color:#ff8a7a;font-size:13px;min-height:1em;margin:8px 0 0}' +
    '.alf .alb{display:flex;align-items:center;justify-content:center;width:100%;min-height:50px;margin:12px 0 0;border:0;border-radius:99px;background:#C9A063;color:#1d1a16;font:600 16px Inter,sans-serif;cursor:pointer}.alf .alb:disabled{opacity:.6}' +
    '.alf .alt{margin:18px 0 0;padding:16px 0 0;border-top:1px solid #3a352e;text-align:center}.alf .alt span{display:block;color:#cfc5b5;font-size:14px;margin-bottom:8px}' +
    '.alf .alt a{display:flex;align-items:center;justify-content:center;gap:8px;min-height:48px;border-radius:99px;border:1px solid #C9A063;color:#C9A063;font:600 15px Inter,sans-serif;text-decoration:none}' +
    '.alf .alt svg{width:18px;height:18px;fill:currentColor}';

  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  var TGI = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2.5 11.3 20.6 4.3c.8-.3 1.6.4 1.3 1.3l-3 14.2c-.2.9-1.2 1.3-2 .7l-4.6-3.4-2.3 2.2c-.3.3-.8.1-.8-.3l.2-3.6 8.2-7.4-10.1 6.3-4.3-1.4c-.9-.3-.9-1.5-.7-1.6z"/></svg>';

  function build() {
    var box = document.createElement('section');
    box.className = 'alf'; box.id = 'zayavka';
    box.innerHTML =
      '<form novalidate><h2>' + (card ? T.hc : T.h) + '</h2><p class="als">' + T.s + '</p>' +
      '<label>' + T.name + '<input name="name" autocomplete="name" maxlength="60" required></label>' +
      '<label>' + T.phone + '<input name="phone" type="tel" inputmode="tel" autocomplete="tel" placeholder="+380 __ ___ __ __" maxlength="30" required></label>' +
      '<div class="alv"><span>' + T.via + '</span><div>' + VIA.map(function (v, i) { return '<button type="button" data-v="' + v[0] + '"' + (i ? '' : ' class="on"') + ' aria-pressed="' + (i ? 'false' : 'true') + '">' + v[1] + '</button>'; }).join('') + '</div></div>' +
      '<label>' + T.msg + ' <small>' + T.opt + '</small><textarea name="msg" rows="2" maxlength="600" placeholder="' + T.ph + '"></textarea></label>' +
      '<input name="hp" tabindex="-1" autocomplete="off" class="alhp" aria-hidden="true">' +
      '<label class="ala"><input type="checkbox" name="agree" required> <span>' + T.agree + '</span></label>' +
      '<p class="ale" role="alert"></p><button class="alb" type="submit">' + T.send + '</button></form>' +
      '<div class="alok" hidden><h2>' + T.okH + '</h2><p class="als"></p></div>' +
      '<div class="alt"><span>' + T.tgQ + '</span><a href="' + esc(tgUrl) + '" target="_blank" rel="noopener" data-alt="1">' + TGI + T.tgB + '</a></div>';
    return box;
  }

  function place(box) {
    if (card) {
      var pi = document.querySelector('.pi');
      if (pi) { var prt = pi.querySelector('.prt'); if (prt) pi.insertBefore(box, prt); else pi.appendChild(box); return true; }
    }
    if (home) {
      var pro = document.getElementById('pro');
      if (pro) { pro.parentNode.insertBefore(box, pro); return true; }
    }
    var m = document.querySelector('main');
    if (m && m.parentNode) { m.parentNode.insertBefore(box, m.nextSibling); return true; }
    var f = document.querySelector('footer');
    if (f) { f.parentNode.insertBefore(box, f); return true; }
    return false;
  }

  var VIZ = '';
  function leadUrl() {
    if (VIZ) return Promise.resolve(VIZ);
    return fetch('/ops/viz_url.txt', { cache: 'no-store' }).then(function (r) { return r.text(); }).then(function (t) {
      t = (t || '').trim(); if (/^https:\/\/[\w.-]+\.workers\.dev$/.test(t)) VIZ = t; return VIZ;
    }).catch(function () { return ''; });
  }
  function ev(name, p) {
    p = p || {}; p.page_path = P;
    try { if (window.gtag) gtag('event', name, p); } catch (_) {}
  }

  function init() {
    if (document.getElementById('zayavka')) return;
    document.head.appendChild(css);
    var box = build();
    if (!place(box)) return;
    var f = box.querySelector('form'), el = function (n) { return f.querySelector('[name="' + n + '"]'); }, fN = el('name'), fP = el('phone'), fM = el('msg'), fH = el('hp'), fA = el('agree'), er = box.querySelector('.ale'), b = box.querySelector('.alb'), via = 'Дзвінок';
    try { var c = JSON.parse(localStorage.getItem('accLead') || '{}') || {}; if (c.name) fN.value = c.name; if (c.phone) fP.value = c.phone; } catch (_) {}
    box.querySelector('.alv').addEventListener('click', function (e) {
      var t = e.target.closest('button'); if (!t) return; via = t.getAttribute('data-v');
      box.querySelectorAll('.alv button').forEach(function (x) { var on = x === t; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on ? 'true' : 'false'); });
    });
    var item = null;
    if (card) {
      var a = document.querySelector('.pi .art'), h = document.querySelector('.pi h1');
      if (a) item = { a: a.textContent.trim(), n: h ? h.textContent.trim() : '', l: '', q: 1, p: '' };
    }
    f.addEventListener('submit', function (e) {
      e.preventDefault(); er.textContent = '';
      var name = fN.value.trim(), phone = fP.value.trim(), dg = phone.replace(/\D/g, '');
      if (!name) { er.textContent = T.eName; fN.focus(); return; }
      if (dg.length < 9 || dg.length > 15) { er.textContent = T.ePhone; fP.focus(); return; }
      if (!fA.checked) { er.textContent = T.eAgree; return; }
      b.disabled = true; b.textContent = T.sending;
      leadUrl().then(function (u) {
        if (!u) throw 0;
        return fetch(u + '/lead', { method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ name: name, phone: phone, via: via, msg: fM.value.trim(), hp: fH.value, agree: 1, items: item ? [item] : [], page: location.href.slice(0, 200) }) });
      }).then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (j) { if (!r.ok || !j.ok) throw (j.error || r.status); return j; });
      }).then(function (j) {
        try { localStorage.setItem('accLead', JSON.stringify({ name: name, phone: phone })); } catch (_) {}
        f.hidden = true; var ok = box.querySelector('.alok'); ok.querySelector('p').textContent = T.ok(name, via, j.id); ok.hidden = false;
        try { window.dataLayer && dataLayer.push({ event: 'lead_submit', lead_source: 'site_form_' + src, method: via }); } catch (_) {}
        try { window.awc && awc('lead'); } catch (_) {}
        ev('generate_lead', { lead_source: 'site_form_' + src, method: via, item_id: item ? item.a : undefined });
      }).catch(function (x) {
        er.textContent = x === 'limit' ? T.eLimit : T.eFail;
        b.disabled = false; b.textContent = T.send;
      });
    });
  }
  // Клік на «Отримати каталоги»: окрема подія telegram_catalog_click (загальна channel_click із gtag.html теж спрацьовує, як і досі для посилань на канал).
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('[data-alt]'); if (!a) return;
    try { window.dataLayer && dataLayer.push({ event: 'telegram_catalog_click', lead_source: src }); } catch (_) {}
    ev('telegram_catalog_click', { link_url: TG_CATALOG, lead_source: src });
  }, true);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
