/* Лише для пристроїв команди (після входу на /panel/ або /office/):
   кнопка «Офіс» на всіх сторінках сайту і червона позначка «N нових заявок». Без входу нічого не показується. */
(function () {
  var S; try { S = JSON.parse(localStorage.getItem('accMgr') || 'null'); } catch (_) {}
  if (!S || !S.code) return;
  var P = location.pathname;
  /* Кнопка «Офіс»: одразу під шапкою сайту (шапка липка — кнопка завжди вгорі) і пункт у меню сайту. */
  function bar() {
    var h = document.getElementById('axh'), w = document.getElementById('axteam');
    if (!w) {
      w = document.createElement('div'); w.id = 'axteam';
      w.style.cssText = h ? 'position:absolute;left:max(12px,env(safe-area-inset-left,0px));top:calc(100% + 8px);z-index:61;display:flex;gap:8px;flex-wrap:wrap;pointer-events:none'
                          : 'position:fixed;left:12px;top:12px;z-index:65;display:flex;gap:8px;flex-wrap:wrap;pointer-events:none';
      (h || document.body).appendChild(w);
    }
    return w;
  }
  if (P.indexOf('/office/') !== 0) {
    var put = function () {
      if (document.getElementById('axoffice')) return;
      var o = document.createElement('a'); o.id = 'axoffice'; o.href = '/office/'; o.title = 'Внутрішній офіс Accenter';
      o.style.cssText = 'pointer-events:auto;display:flex;align-items:center;gap:8px;padding:9px 16px;border-radius:99px;background:#C9A063;color:#1d1a16;font:700 15px Inter,sans-serif;text-decoration:none;box-shadow:0 6px 20px rgba(0,0,0,.3)';
      o.innerHTML = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><rect x="3" y="4" width="5" height="16" rx="1.5"/><rect x="10" y="4" width="5" height="11" rx="1.5"/><rect x="17" y="4" width="4" height="7" rx="1.5"/></svg>Офіс';
      bar().insertBefore(o, bar().firstChild);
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
    var a = document.getElementById('axlead');
    if (!n) { if (a) a.remove(); return; }
    if (!a) {
      a = document.createElement('a'); a.id = 'axlead'; a.href = '/office/#crm';
      a.style.cssText = 'pointer-events:auto;display:flex;align-items:center;gap:7px;padding:8px 13px;border-radius:99px;background:#d92d20;color:#fff;font:600 14px Inter,sans-serif;text-decoration:none;box-shadow:0 6px 18px rgba(217,45,32,.45)';
      bar().appendChild(a);
    }
    var w = n % 10 === 1 && n % 100 !== 11 ? 'нова заявка' : (n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14) ? 'нові заявки' : 'нових заявок');
    a.innerHTML = '<span style="width:8px;height:8px;border-radius:50%;background:#fff;display:inline-block"></span>' + n + ' ' + w;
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
