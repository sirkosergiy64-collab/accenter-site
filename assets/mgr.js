/* Accenter — панель менеджера/агента в картці товару.
   Нічого не показує, доки на цьому пристрої не введено код доступу на /panel/.
   Собівартість і постачальника віддає сервер лише за дійсним кодом. */
(function () {
  var box = document.getElementById('mgr'); if (!box) return;
  var S; try { S = JSON.parse(localStorage.getItem('accMgr') || 'null'); } catch (e) { S = null; }
  if (!S || !S.code) return;
  var A = box.getAttribute('data-a');
  var $ = function (t) { return String(t == null ? '' : t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var usd = function (v) { return v == null ? '—' : '$' + Math.round(v).toLocaleString('uk-UA').replace(/ /g, ' '); };
  var st = document.createElement('style');
  st.textContent = '#mgr{margin:18px 0;border:2px solid #94723e;border-radius:12px;padding:14px 16px;background:#fbf8f2;font-size:14px;color:#1b1a18}' +
    '#mgr h3{margin:0 0 10px;font:600 15px Inter,sans-serif;display:flex;justify-content:space-between;gap:8px;align-items:center}' +
    '#mgr h3 small{font-weight:400;color:#6f685e}#mgr select,#mgr input{font:inherit;padding:6px 8px;border:1px solid #d9cfbf;border-radius:8px;background:#fff;max-width:100%}' +
    '#mgr .rw{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:6px 0}#mgr .md button{border:1px solid #d9cfbf;background:#fff;border-radius:8px;padding:5px 10px;cursor:pointer;font:inherit}' +
    '#mgr .md button.on{background:#1b1a18;color:#fff;border-color:#1b1a18}#mgr table{width:100%;border-collapse:collapse;margin:8px 0}#mgr td{padding:4px 0;border-bottom:1px dashed #e8e2d8}' +
    '#mgr td:last-child{text-align:right;white-space:nowrap}#mgr tr.t td{font-weight:600;border-bottom:1px solid #94723e}#mgr .ok{color:#1d7a3a;font-weight:600}#mgr .bad{color:#b3261e;font-weight:600}' +
    '#mgr .bt{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}#mgr .bt a,#mgr .bt button{background:#94723e;color:#fff;border:0;border-radius:8px;padding:8px 12px;font:600 13px Inter,sans-serif;cursor:pointer;text-decoration:none}' +
    '#mgr .sup{margin-top:10px;padding-top:10px;border-top:1px solid #e8e2d8}#mgr .x{background:none;border:0;color:#6f685e;cursor:pointer;font:13px Inter,sans-serif;text-decoration:underline}';
  document.head.appendChild(st);
  box.innerHTML = '<h3>Панель менеджера <small>завантаження…</small></h3>';
  fetch('/ops/viz_url.txt', { cache: 'no-store' }).then(function (r) { return r.text(); }).then(function (u) {
    return fetch(u.trim() + '/mgr', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ code: S.code, a: A }) });
  }).then(function (r) { return r.json().then(function (j) { return [r.status, j]; }); }).then(function (x) {
    var j = x[1];
    if (x[0] === 403) { box.innerHTML = '<h3>Панель менеджера <small>код не прийнято — <a href="/panel/">увійти знову</a></small></h3>'; return; }  // вхід не стираємо: збій сервера не має розлогінювати
    if (j.error) { box.innerHTML = '<h3>Панель менеджера <small>помилка: ' + $(j.error) + '</small></h3>'; return; }
    if (j.none || !j.r) { box.innerHTML = '<h3>Панель менеджера <small>' + $(j.n) + '</small></h3><p>Для цієї моделі немає розрахунку собівартості — уточніть у агента в Китаї.</p>'; return; }
    draw(j);
  }).catch(function () { box.innerHTML = '<h3>Панель менеджера <small>немає зв’язку з сервером</small></h3>'; });

  function draw(j) {
    var name = (document.querySelector('.pi h1') || {}).textContent || A;
    var vi = 0, mode = 'r', disc = 0;
    var opts = j.r.map(function (r, i) { return '<option value="' + i + '">' + $(r.l) + '</option>'; }).join('');
    box.innerHTML = '<h3>Панель менеджера <small>' + $(j.n) + ' · <button class="x" id="mgx">вийти</button></small></h3>' +
      (j.r.length > 1 ? '<div class="rw">Варіант: <select id="mgv">' + opts + '</select></div>' : '') +
      '<div class="rw md"><button data-m="r" class="on">Залізницею</button><button data-m="s">Морем</button></div>' +
      '<div id="mgt"></div><div class="rw">Знижка клієнту: <input id="mgd" type="number" min="0" max="50" step="1" value="0" style="width:80px"> %</div><div id="mgk"></div>' +
      '<div class="bt"><a id="mgp" target="_blank" rel="noopener">Комерційна пропозиція (PDF)</a><button id="mga" type="button">Запит агенту в Китаї</button></div>' +
      (j.s ? '<div class="sup"><b>Постачальник</b> (бачать лише агент і власник)<br>' + (j.s.f ? $(j.s.f) + '<br>' : '') +
        (j.s.chk === 'red' ? '<span class="bad">Реєстри Китаю: є порушення — не замовляти без перевірки</span><br>' : j.s.chk === 'yel' ? '<span>Реєстри Китаю: є зауваження</span><br>' : j.s.chk === 'unk' ? '<span>Реєстри Китаю: ще не перевірено</span><br>' : j.s.chk === 'ok' ? '<span class="ok">Реєстри Китаю: чисто</span><br>' : '') +
        (j.s.url ? (j.s.an ? 'Фабрика працює через WeChat за каталогом. ' : '') + '<a href="' + $(j.s.url) + '" target="_blank" rel="noopener" style="color:#94723e;font-weight:600">' + (j.s.an ? 'Схожий товар на 1688 (аналог) →' : 'Відкрити товар на 1688 →') + '</a>' : 'Немає на 1688 — замовлення через WeChat за каталогом') + '</div>' : '');
    document.getElementById('mgx').onclick = function () { localStorage.removeItem('accMgr'); box.remove(); };
    var sel = document.getElementById('mgv'); if (sel) sel.onchange = function () { vi = +sel.value; calc(); };
    [].forEach.call(box.querySelectorAll('.md button'), function (b) { b.onclick = function () { mode = b.dataset.m; [].forEach.call(box.querySelectorAll('.md button'), function (x) { x.classList.toggle('on', x === b); }); calc(); }; });
    document.getElementById('mgd').oninput = function () { disc = Math.max(0, Math.min(50, +this.value || 0)); calc(); };
    document.getElementById('mga').onclick = function () {
      var r = j.r[vi], t = 'Запит по моделі ' + A + ' «' + name.trim() + '»' + (j.r.length > 1 ? ', варіант: ' + r.l : '') +
        '. Фабрична ціна в базі ¥' + r.cny + '. Перевір, будь ласка: наявність, актуальну ціну, термін виготовлення, вагу й розміри упаковки.' + (j.s && j.s.url ? ' ' + j.s.url : '');
      if (navigator.clipboard) navigator.clipboard.writeText(t);
      window.open('https://t.me/share/url?url=' + encodeURIComponent(location.href) + '&text=' + encodeURIComponent(t), '_blank');
    };
    calc();
    function calc() {
      var r = j.r[vi], sea = mode === 's';
      var cargo = sea ? r.ks : r.kr, cost = sea ? r.cs : r.cr, price = sea ? (r.psea || r.pr) : r.pr;
      var AV = (j.adv || 50) / 100; var fin = disc ? Math.round(price * (1 - disc / 100) / 10) * 10 : price, prof = fin - cost, adv = cost / fin, maxd = Math.max(0, Math.floor((1 - cost / AV / price) * 100));
      document.getElementById('mgt').innerHTML = '<table>' +
        '<tr><td>Фабрика: ¥' + r.cny.toLocaleString('uk-UA') + '</td><td>' + usd(r.f) + '</td></tr>' +
        '<tr><td>Агент у Китаї, 10%</td><td>' + usd(r.ag) + '</td></tr><tr><td>Інспекція, 10%</td><td>' + usd(r.in) + '</td></tr>' +
        '<tr><td>Доставка по Китаю, ¥300</td><td>' + usd(r.cn) + '</td></tr>' +
        '<tr><td>Карго ' + (sea ? 'морем $3.5' : 'залізницею $5.5') + '/кг × ' + r.w + ' кг</td><td>' + usd(cargo) + '</td></tr>' +
        '<tr class="t"><td>Собівартість у Львові</td><td>' + usd(cost) + '</td></tr>' +
        '<tr><td>Ціна на сайті</td><td>' + usd(price) + '</td></tr></table>';
      var cover = adv <= AV;
      document.getElementById('mgk').innerHTML = '<table>' +
        (disc ? '<tr><td>Ціна зі знижкою ' + disc + '%</td><td>' + usd(fin) + '</td></tr>' : '') +
        '<tr><td>Заробіток</td><td class="' + (prof > 0 ? 'ok' : 'bad') + '">' + usd(prof) + ' (' + Math.round(prof / cost * 100) + '% до собівартості)</td></tr>' +
        '<tr><td>Аванс ' + Math.round(AV * 100) + '% = ' + usd(fin * AV) + '</td><td class="' + (cover ? 'ok' : 'bad') + '">' + (cover ? 'покриває всі витрати' : 'не покриває: потрібно ' + Math.ceil(adv * 100) + '%') + '</td></tr>' +
        '<tr><td>Максимальна знижка, щоб аванс ' + Math.round(AV * 100) + '% покривав усе</td><td class="' + (maxd > 0 ? 'ok' : 'bad') + '">' + (maxd > 0 ? maxd + '%' : 'без знижки') + '</td></tr></table>';
      document.getElementById('mgp').href = '/panel/kp/?a=' + encodeURIComponent(A) + '&v=' + vi + '&m=' + mode + '&d=' + disc;
    }
  }
})();
