/* Коротка форма «Залишити заявку» (22.12.2026): головна, сторінки каталогу й картки моделей.
   Заявка йде тим самим шляхом, що й заявка з кошика: Worker /lead → Telegram Сергію + список заявок у панелі.
   Конверсія лише після успішної відповіді: dataLayer lead_submit, gtag generate_lead, awc('lead').
   23.12.2026: блок згорнутий — видно лише кнопку «Залишити заявку»; вона розгортає два поля (ім’я, телефон), хрестик згортає.
   24.12.2026: у картці кнопка стоїть одразу під ціною (була під характеристиками), у категорії — після 12-ї моделі
   (була після останньої). Кожне місце рахуємо окремо подіями lead_open_* (натиснули кнопку) і lead_sent_* (заявку надіслано):
   Загальний /catalog/ малює сітку скриптом (main#main) і перемальовує її у фільтрах, тому там кнопку після кожного
   перемальовування ставить follow(): після 12-ї моделі, а коли моделей менше або відкрито кошик, лишає внизу. algd заповнює порожні місця в рядку перед кнопкою (5 колонок на широкому екрані).
   price — під ціною, grid12 — після 12-ї моделі, catalog12 — те саме в загальному каталозі, home — головна, bottom — внизу сторінки (старе місце). */
(function () {
  var P = location.pathname, Q = location.search;
  var RU = P.indexOf('/ru/') === 0;
  var card = /^\/catalog\/m\/[^/]+\/?$/.test(P);
  var home = P === '/' || P === '/index.html';
  var cat = !card && /^\/(ru\/)?catalog\//.test(P) && !(P === '/catalog/' && /[?&]fav\b/.test(Q));
  if (!home && !card && !cat) return;

  var T = RU ? {
    h: 'Оставить заявку', hc: 'Заявка на эту модель', close: 'Закрыть',
    name: 'Имя', phone: 'Телефон',
    agree: 'Нажимая «Отправить», вы соглашаетесь с <a href="/privacy/" target="_blank">Политикой конфиденциальности</a>',
    send: 'Отправить', sending: 'Отправляем…',
    eName: 'Укажите, как к вам обращаться.', ePhone: 'Проверьте номер телефона.',
    eLimit: 'Слишком много попыток. Позвоните нам: 073 505 85 04.', eFail: 'Не удалось отправить. Позвоните нам: 073 505 85 04.',
    ok: function (n, id) { return 'Спасибо, ' + n + '! Менеджер скоро вам перезвонит. Номер заявки: ' + id + '.'; },
    okH: 'Заявка получена'
  } : {
    h: 'Залишити заявку', hc: 'Заявка на цю модель', close: 'Закрити',
    name: 'Ім’я', phone: 'Телефон',
    agree: 'Натискаючи «Надіслати», ви погоджуєтеся з <a href="/privacy/" target="_blank">Політикою конфіденційності</a>',
    send: 'Надіслати', sending: 'Надсилаємо…',
    eName: 'Вкажіть, як до вас звертатися.', ePhone: 'Перевірте номер телефону.',
    eLimit: 'Забагато спроб. Подзвоніть нам: 073 505 85 04.', eFail: 'Не вдалося надіслати. Подзвоніть нам: 073 505 85 04.',
    ok: function (n, id) { return 'Дякуємо, ' + n + '! Менеджер скоро вам передзвонить. Номер заявки: ' + id + '.'; },
    okH: 'Заявку отримано'
  };
  var VIA = 'Дзвінок';   // спосіб зв’язку тепер один — телефон (23.12.2026)
  var src = home ? 'home' : card ? 'card' : 'catalog';
  var pos = 'bottom';   // де стоїть кнопка, для окремого підрахунку (24.12.2026)

  var css = document.createElement('style');
  css.textContent =
    '.alf{max-width:640px;margin:20px auto;box-sizing:border-box;font:400 15px/1.5 Inter,system-ui,sans-serif}' +
    '.pi .alf{margin:14px 0 18px}.grid.algd{grid-auto-flow:row dense}.grid>.alf.alg12{grid-column:1/-1;width:100%;margin:8px auto}.wrap+.alf,main+.alf{margin-left:auto;margin-right:auto}' +
    '@media(max-width:680px){.alf{margin-left:14px;margin-right:14px}.pi .alf{margin-left:0;margin-right:0}}' +
    '.alf .alo{display:flex;align-items:center;justify-content:center;width:100%;min-height:50px;border:0;border-radius:99px;background:#C9A063;color:#1d1a16;font:600 16px Inter,sans-serif;cursor:pointer}' +
    '.alf.on .alo{display:none}' +
    '.alf .alw{padding:16px 18px 18px;border-radius:18px;background:#1d1a16;color:#EEE8DC}.alf .alw[hidden]{display:none}' +
    '.alf .alh{display:flex;align-items:center;justify-content:space-between;gap:10px}' +
    '.alf h2{font:500 20px Lora,serif;color:#C9A063;margin:0}' +
    '.alf .alx{flex:none;width:40px;height:40px;margin:-6px -8px -6px 0;border:0;border-radius:50%;background:none;color:#cfc6b6;font:400 26px/1 Inter,sans-serif;cursor:pointer}' +
    '.alf .alg{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:10px}@media(max-width:480px){.alf .alg{grid-template-columns:1fr}}' +
    '.alf input:not(.alhp){display:block;width:100%;box-sizing:border-box;min-height:46px;padding:10px 12px;border-radius:12px;border:1px solid #3a352e;background:#2a2620;color:#EEE8DC;font:16px Inter,sans-serif;-webkit-appearance:none;appearance:none}' +
    '.alf input::placeholder{color:#8f877b}.alf input:focus{outline:2px solid #C9A063;border-color:transparent}' +
    '.alf .alhp{position:absolute!important;left:-9999px;width:1px;height:1px;opacity:0}.alf .ale{color:#ff8a7a;font-size:13px;margin:6px 0 0}.alf .ale:empty{display:none}' +
    '.alf .alb{display:flex;align-items:center;justify-content:center;width:100%;min-height:48px;margin:10px 0 0;border:0;border-radius:99px;background:#C9A063;color:#1d1a16;font:600 16px Inter,sans-serif;cursor:pointer}.alf .alb:disabled{opacity:.6}' +
    '.alf .ala{font-size:12px;line-height:1.4;color:#a69e92;margin:8px 0 0}.alf a{color:#C9A063}.alf .als{color:#cfc5b5;font-size:14px;margin:8px 0 0}';

  function build() {
    var box = document.createElement('section');
    box.className = 'alf'; box.id = 'zayavka';
    box.innerHTML =
      '<button class="alo" type="button" aria-expanded="false" aria-controls="alw">' + T.h + '</button>' +
      '<div class="alw" id="alw" hidden><div class="alh"><h2>' + (card ? T.hc : T.h) + '</h2><button class="alx" type="button" aria-label="' + T.close + '">&times;</button></div>' +
      '<form novalidate><div class="alg">' +
      '<input name="name" autocomplete="name" maxlength="60" required placeholder="' + T.name + '" aria-label="' + T.name + '">' +
      '<input name="phone" type="tel" inputmode="tel" autocomplete="tel" maxlength="30" required placeholder="' + T.phone + '" aria-label="' + T.phone + '"></div>' +
      '<input name="hp" tabindex="-1" autocomplete="off" class="alhp" aria-hidden="true">' +
      '<p class="ale" role="alert"></p><button class="alb" type="submit">' + T.send + '</button><p class="ala">' + T.agree + '</p></form>' +
      '<div class="alok" hidden><p class="als"></p></div></div>';
    return box;
  }

  function place(box) {
    if (card) {
      var pi = document.querySelector('.pi');
      var pr = pi && pi.querySelector('table.t');
      if (pr) { pos = 'price'; pr.parentNode.insertBefore(box, pr.nextSibling); return true; }
      if (pi) { var prt = pi.querySelector('.prt'); if (prt) pi.insertBefore(box, prt); else pi.appendChild(box); return true; }
    }
    if (home) {
      var pro = document.getElementById('pro');
      if (pro) { pos = 'home'; pro.parentNode.insertBefore(box, pro); return true; }
    }
    var gr = cat && !document.getElementById('main') && document.querySelector('main .grid'), it = gr ? gr.querySelectorAll(':scope > article') : [];
    if (it.length > 12) { pos = 'grid12'; box.className += ' alg12'; gr.classList.add('algd'); gr.insertBefore(box, it[12]); return true; }
    var m = document.querySelector('main');
    if (m && m.parentNode) { m.parentNode.insertBefore(box, m.nextSibling); return true; }
    var f = document.querySelector('footer');
    if (f) { f.parentNode.insertBefore(box, f); return true; }
    return false;
  }

  function follow(box) {
    var mn = cat && document.getElementById('main');
    if (!mn || !window.MutationObserver) return;
    function put() {
      var it = document.getElementById('favp') ? [] : mn.querySelectorAll('.grid > article');
      if (it.length > 12) {
        pos = 'catalog12'; box.classList.add('alg12'); it[11].parentNode.classList.add('algd');
        if (it[11].nextSibling !== box) it[11].parentNode.insertBefore(box, it[11].nextSibling);
      } else {
        pos = 'bottom'; box.classList.remove('alg12');
        if (mn.nextSibling !== box) mn.parentNode.insertBefore(box, mn.nextSibling);
      }
    }
    new MutationObserver(put).observe(mn, { childList: true });
    put();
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
    follow(box);
    var f = box.querySelector('form'), el = function (n) { return f.querySelector('[name="' + n + '"]'); }, fN = el('name'), fP = el('phone'), fH = el('hp'), er = box.querySelector('.ale'), b = box.querySelector('.alb');
    var op = box.querySelector('.alo'), wp = box.querySelector('.alw');
    function show(on) {
      box.classList.toggle('on', on); wp.hidden = !on; op.setAttribute('aria-expanded', on ? 'true' : 'false');
      if (on) { if (!f.hidden) fN.focus(); } else op.focus();
    }
    op.addEventListener('click', function () { show(true); ev('lead_open_' + pos, { lead_source: 'site_form_' + src }); });
    box.querySelector('.alx').addEventListener('click', function () { show(false); });
    box.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !wp.hidden) show(false); });
    try { var c = JSON.parse(localStorage.getItem('accLead') || '{}') || {}; if (c.name) fN.value = c.name; if (c.phone) fP.value = c.phone; } catch (_) {}
    var item = null;
    if (card) {
      var a = document.querySelector('.pi .art'), h = document.querySelector('.pi h1');
      if (a) item = { a: a.textContent.trim(), n: h ? h.textContent.trim() : '', l: '', q: 1, p: '' };
    }
    /* розмір і колір, вибрані на картці (.vsel), ідуть у заявку, як із кошика */
    function picked() {
      var v = [].map.call(document.querySelectorAll('.vsel button.on'), function (x) { return x.textContent.trim(); }), r = document.querySelectorAll('table.t tbody tr');
      if (r.length === 1 && !document.querySelector('.vsel[data-k="i"]')) v.unshift(r[0].cells[0].textContent.trim());   // один розмір: кнопок нема, він стоїть у таблиці
      return v.filter(Boolean).join(', ');
    }
    /* без товару менеджер має бачити, звідки людина пише: сторінка й вибрані в каталозі фільтри */
    function from() {
      if (card) {   // ціна вибраного розміру так, як її бачить людина, разом із валютою
        var bs = [].slice.call(document.querySelectorAll('.vsel[data-k="i"] button')), rows = document.querySelectorAll('table.t tbody tr');
        var tr = bs.length ? rows[bs.findIndex(function (x) { return x.classList.contains('on'); })] : rows.length === 1 ? rows[0] : null, c = tr ? [].map.call(tr.querySelectorAll('td.tot'), function (x) { return x.textContent.trim(); }) : [];
        return c.length === 2 && /\d/.test(c[0] + c[1]) ? 'На картці: залізницею ' + c[0] + ', морем ' + c[1] : '';
      }
      if (home) return RU ? 'Со страницы: главная' : 'Зі сторінки: головна';
      var h = document.querySelector('h1'), on = [].map.call(document.querySelectorAll('#tabs a.on, #fp .chip.on'), function (x) { return x.textContent.trim(); });
      return ((RU ? 'Со страницы: ' : 'Зі сторінки: ') + (h ? h.textContent.trim() : P) + (on.length ? ' (' + on.join(', ') + ')' : '')).slice(0, 300);
    }
    f.addEventListener('submit', function (e) {
      e.preventDefault(); er.textContent = '';
      if (item) item.l = picked();
      var name = fN.value.trim(), phone = fP.value.trim(), dg = phone.replace(/\D/g, ''), msg = from();
      if (!name) { er.textContent = T.eName; fN.focus(); return; }
      if (dg.length < 9 || dg.length > 15) { er.textContent = T.ePhone; fP.focus(); return; }
      b.disabled = true; b.textContent = T.sending;
      try { localStorage.setItem('accLead', JSON.stringify({ name: name, phone: phone })); } catch (_) {}
      var rid = window.accRid ? accRid.get([name, dg, VIA, item, msg]) : '';   // та сама спроба ще раз, навіть після перезавантаження, не створить другої заявки
      leadUrl().then(function (u) {
        if (!u) throw 0;
        return fetch(u + '/lead', { method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ name: name, phone: phone, via: VIA, msg: msg, hp: fH.value, agree: 1, rid: rid, items: item ? [item] : [], page: location.href.slice(0, 200) }) });
      }).then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (j) { if (!r.ok || !j.ok) throw (j.error || r.status); return j; });
      }).then(function (j) {
        if (rid) accRid.done(rid);
        f.hidden = true; var ok = box.querySelector('.alok'); ok.querySelector('p').textContent = T.ok(name, j.id); ok.hidden = false;
        box.querySelector('h2').textContent = T.okH;
        if (/^\s*(тест|test)(?![a-zа-яіїєґ])/i.test(name)) { ev('test_lead'); return; }   // ТЕСТ в імені: наша перевірка, не конверсія
        try { window.dataLayer && dataLayer.push({ event: 'lead_submit', lead_source: 'site_form_' + src, method: VIA }); } catch (_) {}
        try { window.awc && awc('lead'); } catch (_) {}
        ev('generate_lead', { lead_source: 'site_form_' + src, method: VIA, item_id: item ? item.a : undefined });
        ev('lead_sent_' + pos, { lead_source: 'site_form_' + src });
      }).catch(function (x) {
        er.textContent = x === 'limit' ? T.eLimit : T.eFail;
        b.disabled = false; b.textContent = T.send;
      });
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
