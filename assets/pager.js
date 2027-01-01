/* Показ по 40 моделей на сторінках категорій, стилів і матеріалів.
   У HTML лишаються всі моделі (для Google і без JS), тут лише ховаємо решту до «Показати ще». */
(() => {
  const STEP = 40, all = [...document.querySelectorAll('main .grid > article.c')];
  if (all.length <= STEP) return;
  const ru = document.documentElement.lang === 'ru', K = 'accPg:' + location.pathname;
  const fmt = n => String(n).replace(/\B(?=(\d{3})+$)/g, ' ');
  const nav = (performance.getEntriesByType && performance.getEntriesByType('navigation')[0] || {}).type;
  let n = STEP, at = null;
  if (nav === 'back_forward' || nav === 'reload') try { n = Math.max(STEP, +sessionStorage.getItem(K) || 0); at = JSON.parse(sessionStorage.getItem(K + '@')) } catch (_) {}
  const css = document.createElement('style');
  css.textContent = '.pgh{display:none!important}.pgm{text-align:center;margin:26px 0 8px}.pgm p{margin:0 0 10px;font:14px Inter,system-ui,sans-serif;color:#6b6357}.pgm button{min-height:48px;padding:0 28px;border:0;border-radius:99px;background:#C9A063;color:#1d1a16;font:600 16px Inter,system-ui,sans-serif;cursor:pointer}';
  document.head.appendChild(css);
  const box = document.createElement('div');
  box.className = 'pgm'; box.innerHTML = '<p aria-live="polite"></p><button type="button"></button>';
  all[all.length - 1].parentNode.after(box);
  const p = box.firstChild, b = box.lastChild;
  const draw = () => {
    n = Math.min(n, all.length);
    all.forEach((c, i) => c.classList.toggle('pgh', i >= n));
    p.textContent = (ru ? 'Показано ' + fmt(n) + ' из ' : 'Показано ' + fmt(n) + ' з ') + fmt(all.length);
    b.hidden = n >= all.length;
    b.textContent = (ru ? 'Показать ещё ' : 'Показати ще ') + Math.min(STEP, all.length - n);
    try { sessionStorage.setItem(K, n) } catch (_) {}
  };
  b.onclick = () => { const i = n; n += STEP; draw(); const a = all[i].querySelector('a'); a && a.focus({ preventScroll: true }) };
  draw();
  /* «Назад»: місце тримаємо за карткою, бо браузер інколи відновлює прокрутку раніше, ніж сторінка набере висоту */
  addEventListener('pagehide', () => {
    const i = all.findIndex(c => c.getBoundingClientRect().bottom > 80);
    try { sessionStorage.setItem(K + '@', JSON.stringify(scrollY > 200 && i >= 0 ? [i, all[i].getBoundingClientRect().top] : null)) } catch (_) {}
  });
  if (at && all[at[0]]) {
    let moved = 0;
    const f = () => { const d = all[at[0]].getBoundingClientRect().top - at[1]; if (!moved && Math.abs(d) > 1) scrollBy({ top: d, behavior: 'instant' }) };
    ['wheel', 'touchstart', 'keydown', 'pointerdown'].forEach(e => addEventListener(e, () => { moved = 1 }, { once: true, passive: true }));
    f(); [80, 300, 800].forEach(ms => setTimeout(f, ms));
  }
})();
