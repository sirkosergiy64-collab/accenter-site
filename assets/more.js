/* «Схожі моделі» без кінця: під блоком догружаємо моделі тієї ж категорії, потім інших, по 12 під час прокрутки. */
(function () {
  var box = document.getElementById('mfeed'); if (!box) return;
  var cat = box.dataset.c, me = box.dataset.a, grid = document.querySelector('.more .grid');
  if (!grid) { box.insertAdjacentHTML('beforebegin', '<section class="more"><h2>Схожі моделі</h2><div class="grid"></div></section>'); grid = document.querySelector('.more .grid'); }
  var seen = {}; seen[me] = 1;
  [].forEach.call(grid.querySelectorAll('a[href^="/catalog/m/"]'), function (a) { var m = a.getAttribute('href').match(/\/m\/([^/]+)\//); if (m) seen[m[1]] = 1; });
  var C; try { C = JSON.parse(localStorage.getItem('accCur')); } catch (_) {} C = C || 'UAH';
  var R = null, Q = [], busy = false, done = false;
  function e(t) { return String(t == null ? '' : t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function nf(n) { return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ' '); }
  function money(v) { if (R && C === 'UAH') return nf(Math.round(v * R.USD / 10) * 10) + ' ₴'; if (R && C === 'EUR') return '€' + nf(v * R.USD / R.EUR); return '$' + nf(v); }
  function price(d) {
    var p = (d.p || []).map(function (r) { return r[1]; }).filter(function (x) { return x != null; });
    if (!p.length) return '<b>ціна за запитом</b>';
    var rl = Math.min.apply(null, p), s = (d.ps || []).filter(Boolean).map(function (x) { return x[0]; }).filter(function (x) { return x != null; });
    var sm = s.length ? Math.min.apply(null, s) : Infinity;
    return sm < rl ? '<b>від ' + money(sm) + '</b> <small class="sm">морем</small>' : '<b>від ' + money(rl) + '</b>';
  }
  function card(d) {
    var u = '/catalog/m/' + encodeURIComponent(d.a) + '/';
    return '<article class="c"><a href="' + u + '"><img src="/catalog/img/' + e(d.a) + '.jpg?v=' + e(d.iv || '') + '" alt="' + e(d.n) + '" loading="lazy" width="400" height="400"></a><div><span class="art">' + e(d.a) + '</span><h2><a href="' + u + '" style="text-decoration:none">' + e(d.n) + '</a></h2><p>' + price(d) + '</p></div></article>';
  }
  function more() {
    if (busy || done) return; busy = true;
    var part = Q.splice(0, 12);
    if (!part.length) { done = true; sen.remove(); return; }
    grid.insertAdjacentHTML('beforeend', part.map(card).join(''));
    busy = false;
  }
  var sen = document.createElement('div'); sen.style.cssText = 'height:1px;margin-top:40px'; grid.parentNode.appendChild(sen);
  Promise.all([fetch('/catalog/data.json').then(function (r) { return r.json(); }), fetch('/catalog/rates.json').then(function (r) { return r.json(); }).catch(function () { return null; })])
    .then(function (x) {
      R = x[1];
      var D = x[0].filter(function (d) { return !seen[d.a] && d.p && d.p.length; });
      var same = D.filter(function (d) { return d.c === cat; }), rest = D.filter(function (d) { return d.c !== cat; });
      function mix(a) { for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t; } return a; }
      Q = mix(same).concat(mix(rest));
      if ('IntersectionObserver' in window) new IntersectionObserver(function (es) { if (es[0].isIntersecting) more(); }, { rootMargin: '900px 0px' }).observe(sen);
      else more();
    }).catch(function () {});
})();
