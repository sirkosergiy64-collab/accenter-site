/* ACC-01: заслін від аномальних цін у каталозі, кошику й пошуку на головній.
   Ті самі правила, що й scripts/price_guard.py: варіант із ціною не додатною, понад $100 000
   або в 10+ разів дорожчою за інші розміри моделі прибирається (p і відповідний рядок ps);
   якщо нормальних цін не лишилось — модель «за запитом». Нічого не підставляється. */
(function (g) {
  var CAP = 100000, X = 10;
  function bad(v) { return typeof v !== 'number' || !isFinite(v) || v <= 0; }
  function median(a) { a = a.slice().sort(function (x, y) { return x - y; }); var m = a.length >> 1; return a.length % 2 ? a[m] : (a[m - 1] + a[m]) / 2; }
  function problems(it) {
    var rows = it.p || [], ps = it.ps || [], out = [];
    var vals = rows.map(function (r) { return [r[1], r[2]].filter(function (v) { return v != null; }); });
    vals.forEach(function (vs, i) {
      if (!vs.length) return;
      var why = null, mx = Math.max.apply(null, vs);
      if (vs.some(bad)) why = 'не додатне число';
      else if (mx > CAP) why = 'понад $100 000';
      else {
        var others = [];
        vals.forEach(function (o, j) { if (j !== i && o.length && !o.some(bad) && Math.max.apply(null, o) <= CAP) others.push(Math.min.apply(null, o)); });
        if (others.length >= 2 && mx > X * median(others)) why = 'у 10+ разів дорожче за інші розміри';
      }
      if (!why && ps[i]) {
        var s = ps[i].filter(function (v) { return v != null; });
        if (s.some(bad) || (s.length && Math.max.apply(null, s) > CAP)) why = 'аномальна ціна морем';
      }
      if (why) out.push([i, why]);
    });
    return out;
  }
  function accGuard(items) {
    (items || []).forEach(function (x) {
      var b = problems(x); if (!b.length) return;
      var drop = {}; b.forEach(function (p) { drop[p[0]] = 1; if (g.console) console.warn('ЦІНА ВІДСІЧЕНА: ' + x.a + ' · ' + x.p[p[0]][0] + ' · ' + p[1]); });
      x._pl = x.p.map(function (r) { return r[0]; });   // початковий порядок розмірів: для старих виборів у кошику
      var left = x.p.filter(function (r, i) { return !drop[i]; });
      if (left.some(function (r) { return r[1] != null || r[2] != null; })) {
        x.p = left; if (x.ps) x.ps = x.ps.filter(function (r, i) { return !drop[i]; });
      } else { x.p = x.p.map(function (r) { return [r[0], null, null]; }); delete x.ps; }
    });
    return items;
  }
  /* Який розмір моделі вибрано в кошику чи на картці. s — збережений вибір {i, l}: l — назва розміру,
     i — номер (старі записи мали тільки номер у початковому порядку). Повертає номер у d.p або -1,
     якщо вибраний розмір прибрано заслоном (тоді його показуємо недоступним, а не підставляємо сусідній). */
  function accVariant(d, s) {
    var L = (d.p || []).map(function (r) { return r[0]; });
    s = s || {};
    var l = s.l;
    if (l == null) {
      if (!d._pl) return Math.max(0, Math.min(s.i || 0, L.length - 1));   // нічого не прибрано: як було
      l = d._pl[s.i || 0];
      if (l == null) return -1;
    }
    return L.indexOf(l);
  }
  g.accGuard = accGuard;
  g.accVariant = accVariant;
  if (typeof module !== 'undefined') { module.exports = accGuard; module.exports.accVariant = accVariant; }
})(typeof window !== 'undefined' ? window : globalThis);
