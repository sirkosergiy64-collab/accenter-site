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
      w.style.cssText = h ? 'position:absolute;left:calc(max(12px,env(safe-area-inset-left,0px)) + 46px);top:50%;transform:translateY(-50%);z-index:61;display:flex;align-items:center;pointer-events:none'
                          : 'position:fixed;left:12px;top:12px;z-index:65;display:flex;gap:8px;flex-wrap:wrap;pointer-events:none';
      (h || document.body).appendChild(w);
      /* 09.12: ставимо кнопку одразу праворуч від кнопки меню — на широкому екрані відступи шапки більші, і фіксований відступ налазив на меню */
      var fit = function () {
        var b = h && h.querySelector('.axb'); if (!b) return;
        var hr = h.getBoundingClientRect(), br = b.getBoundingClientRect();
        w.style.left = Math.round(br.right - hr.left + 8) + 'px';
      };
      fit(); addEventListener('resize', fit); addEventListener('load', fit);
    }
    return w;
  }
  if (P.indexOf('/office/') !== 0) {
    var put = function () {
      if (document.getElementById('axoffice')) return;
      var o = document.createElement('a'); o.id = 'axoffice'; o.href = '/office/'; o.title = 'Внутрішній офіс Accenter';
      o.style.cssText = 'pointer-events:auto;position:relative;display:flex;align-items:center;justify-content:center;width:34px;height:34px;border-radius:50%;border:1px solid rgba(201,160,99,.55);color:#C9A063;text-decoration:none';
      o.innerHTML = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><rect x="3" y="4" width="5" height="16" rx="1.5"/><rect x="10" y="4" width="5" height="11" rx="1.5"/><rect x="17" y="4" width="4" height="7" rx="1.5"/></svg>';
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
      a.style.cssText = 'pointer-events:auto;position:absolute;top:-6px;right:-10px;min-width:18px;height:18px;padding:0 5px;border-radius:99px;background:#d92d20;color:#fff;font:700 11px/18px Inter,sans-serif;text-align:center;text-decoration:none';
      bar().appendChild(a);
    }
    var w = n % 10 === 1 && n % 100 !== 11 ? 'нова заявка' : (n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14) ? 'нові заявки' : 'нових заявок');
    a.textContent = n; a.title = n + ' ' + w;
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
