/* Лише для пристроїв команди (після входу на /panel/ або /office/):
   кнопка «Офіс» на всіх сторінках сайту і червона позначка «N нових заявок». Без входу нічого не показується. */
(function () {
  var S; try { S = JSON.parse(localStorage.getItem('accMgr') || 'null'); } catch (_) {}
  if (!S || !S.code) return;
  var P = location.pathname;
  if (P.indexOf('/office/') !== 0) {
    var put = function () {
      if (document.getElementById('axoffice')) return;
      var o = document.createElement('a'); o.id = 'axoffice'; o.href = '/office/'; o.title = 'Внутрішній офіс Accenter';
      o.style.cssText = 'position:fixed;left:12px;bottom:calc(16px + env(safe-area-inset-bottom,0px));z-index:65;display:flex;align-items:center;gap:8px;padding:10px 16px;border-radius:99px;background:#1d1a16;color:#C9A063;font:600 15px Inter,sans-serif;text-decoration:none;box-shadow:0 6px 20px rgba(0,0,0,.28);border:1px solid #C9A063';
      o.innerHTML = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><rect x="3" y="4" width="5" height="16" rx="1.5"/><rect x="10" y="4" width="5" height="11" rx="1.5"/><rect x="17" y="4" width="4" height="7" rx="1.5"/></svg>Офіс';
      document.body.appendChild(o);
    };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', put); else put();
  }
  if (S.role === 'agent' || P.indexOf('/panel/') === 0 || P.indexOf('/office/') === 0) return;
  function show(n) {
    var a = document.getElementById('axlead');
    if (!n) { if (a) a.remove(); return; }
    if (!a) {
      a = document.createElement('a'); a.id = 'axlead'; a.href = '/office/#crm';
      a.style.cssText = 'position:fixed;left:12px;top:76px;z-index:65;display:flex;align-items:center;gap:7px;padding:8px 13px;border-radius:99px;background:#d92d20;color:#fff;font:600 14px Inter,sans-serif;text-decoration:none;box-shadow:0 6px 18px rgba(217,45,32,.45)';
      document.body.appendChild(a);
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
