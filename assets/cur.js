/* Ціни на статичних сторінках: за замовчуванням гривні за курсом продажу обмінника у Львові (scripts/rates.py); $ / € — за вибором клієнта. */
(function () {
  var p = location.pathname; if (p === '/' || p === '/catalog/' || p === '/catalog/index.html') return;
  var C; try { C = JSON.parse(localStorage.getItem('accCur')); } catch (_) {} C = C || 'UAH';
  var RX = /\$\s?(\d{1,3}(?:[\s  ]\d{3})+|\d+)(?!\s*=)/g, N = [], R = null;
  function fmt(n) { return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ' '); }
  function grab() {
    var w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, { acceptNode: function (t) {
      var e = t.parentNode; if (!e || /^(SCRIPT|STYLE|TEXTAREA|NOSCRIPT)$/.test(e.nodeName) || e.closest('#mgr,[data-nocur]')) return 2;
      return /\$\s?\d/.test(t.nodeValue) ? 1 : 2; } });
    var t; while ((t = w.nextNode())) N.push([t, t.nodeValue]);
  }
  function conv(u) { return C === 'UAH' ? fmt(Math.round(u * R.USD / 10) * 10) + ' ₴' : '€' + fmt(u * R.USD / R.EUR); }
  function apply() {
    N.forEach(function (x) { x[0].nodeValue = (C === 'USD' || !R) ? x[1] : x[1].replace(RX, function (m, v) { return conv(+v.replace(/\D/g, '')); }); });
    var s = document.getElementById('curs'); if (!s) return;
    [].forEach.call(s.querySelectorAll('button'), function (b) { b.classList.toggle('on', b.dataset.c === C); });
    var n = s.querySelector('small'); if (n) { n.remove(); n = null; } if (n && R) n.textContent = C === 'USD' ? '' : 'Курс обмінника у Львові на ' + R.date + ': $1 = ' + String(R.USD).replace('.', ',') + ' ₴, €1 = ' + R.EUR.toFixed(2).replace('.', ',') + ' ₴. Фіксуємо перед оплатою.';
  }
  function sw() {
    var t = document.querySelector('.pi table.t') || document.querySelector('header p.cnt'); if (!t) return; var cat = !document.querySelector('.pi table.t');
    var d = document.createElement('div'); d.id = 'curs'; d.setAttribute('data-nocur', '');
    d.innerHTML = '<span><button type="button" data-c="UAH">₴</button><button type="button" data-c="USD">$</button><button type="button" data-c="EUR">€</button></span><small></small>';
    if (cat) { t.parentNode.insertBefore(d, t.nextSibling); var f = t.querySelector('a.cfl'); if (f) { var b = document.createElement('a'); b.href = f.getAttribute('href'); b.innerHTML = '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 6h16M7 12h10M10 18h4"/></svg>Фільтри'; b.className = 'cfb'; d.appendChild(b); } } else t.parentNode.insertBefore(d, t);
    d.addEventListener('click', function (e) { var b = e.target.closest('button'); if (!b) return; C = b.dataset.c; try { localStorage.setItem('accCur', JSON.stringify(C)); } catch (_) {} apply(); });
    var st = document.createElement('style');
    st.textContent = '#curs{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:6px 0 10px}#curs span{display:inline-flex;border:1px solid #d9ccb5;border-radius:99px;overflow:hidden}#curs button{border:0;background:none;padding:6px 14px;font:600 14px Inter,sans-serif;color:#7a5c25;cursor:pointer}#curs button.on{background:#C9A063;color:#1d1a16}#curs small{flex:1 1 220px;color:#8a7f6e;font:12px/1.35 Inter,sans-serif}';
    st.textContent += '#curs .cfb{display:inline-flex;align-items:center;gap:6px;order:2;padding:8px 16px;border-radius:99px;background:#c9a24e;color:#1d1a16;font:600 14px Inter,sans-serif;text-decoration:none}header #curs span{border-color:#5a5246}header #curs button{color:#e9e1d3}header #curs button.on{color:#1d1a16}header #curs small{color:#a99f8f;font-size:12px;flex-basis:100%;order:3}';document.head.appendChild(st);
  }
  function go() { grab(); sw(); apply(); fetch('/catalog/rates.json').then(function (r) { return r.json(); }).then(function (r) { R = r; apply(); }).catch(function () {}); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
})();
