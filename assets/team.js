/* Лише для пристроїв команди (після входу на /panel/ або /office/):
   пункт «Офіс» у меню сайту з червоною позначкою «N нових заявок». Без входу нічого не показується. */
(function () {
  var S; try { S = JSON.parse(localStorage.getItem('accMgr') || 'null'); } catch (_) {}
  if (!S || !S.code) return;
  var P = location.pathname;
  if (P.indexOf('/office/') !== 0) {
    var put = function () {
      if (document.getElementById('axofficem')) return;
      /* Сергій 11.12: кнопки «Офіс» у шапці немає — вхід в офіс лише пунктом у меню. */
      var m = document.querySelector('#axd .axp .hd');
      if (m && !document.getElementById('axofficem')) {
        var l = document.createElement('a'); l.id = 'axofficem'; l.href = '/office/'; l.textContent = '▸ Офіс (CRM, фабрики, фінанси)';
        l.style.cssText = 'color:#C9A063;font-weight:700';
        m.parentNode.insertBefore(l, m.nextSibling);
      }
    };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', put); else put();
  }
  if (S.role === 'agent' || P.indexOf('/panel/') === 0 || P.indexOf('/office/') === 0) return;
  function show(n) {
    /* нові заявки: цифра лише в пункті «Офіс» у меню; на самій кнопці меню її немає (Сергій 25.12) */
    var mi = document.getElementById('axofficem'), t = document.getElementById('axleadm');
    if (!n) { if (t) t.remove(); return; }
    var w = n % 10 === 1 && n % 100 !== 11 ? 'нова заявка' : (n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14) ? 'нові заявки' : 'нових заявок');
    if (mi && !t) {
      t = document.createElement('span'); t.id = 'axleadm';
      t.style.cssText = 'display:inline-block;white-space:nowrap;vertical-align:2px;margin-left:8px;padding:0 7px;border-radius:99px;background:#d92d20;color:#fff;font:700 11px/16px Inter,sans-serif';
      mi.appendChild(t);
    }
    if (t) { t.textContent = n; t.title = n + ' ' + w; }
  }
  function check() {
    var c; try { c = JSON.parse(sessionStorage.getItem('accLeadN') || 'null'); } catch (_) {}
    if (c && Date.now() - c.t < 60000) return show(c.n);
    fetch('/ops/viz_url.txt', { cache: 'no-store' }).then(function (r) { return r.text(); })
      .then(function (u) { return fetch(u.trim() + '/leads', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ code: S.code, count: 1 }) }); })
      .then(function (r) { return r.json(); }).then(function (j) { if (typeof j.n === 'number') { try { sessionStorage.setItem('accLeadN', JSON.stringify({ n: j.n, t: Date.now() })); } catch (_) {} show(j.n); } })
      .catch(function () {});
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', check); else check();
  setInterval(function () { try { sessionStorage.removeItem('accLeadN'); } catch (_) {} check(); }, 120000);
})();
