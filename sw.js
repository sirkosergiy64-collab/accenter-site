/* Service worker застосунку Accenter.
   Сторінки, ціни й каталог завжди беруться з мережі: нічого з сайту не зберігаємо, тож старі ціни не застрягнуть.
   Зберігаємо лише сторінку «Немає інтернету», щоб показати її, коли зв'язку немає. */
var C = 'accenter-app-v1', OFF = '/assets/app/offline.html';
self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(C).then(function (c) { return c.add(new Request(OFF, { cache: 'reload' })); }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (k) {
    return Promise.all(k.filter(function (n) { return n !== C; }).map(function (n) { return caches.delete(n); }));
  }).then(function () { return self.clients.claim(); }));
});
self.addEventListener('fetch', function (e) {
  if (e.request.mode !== 'navigate') return;   // усе інше браузер вантажить сам, як без застосунку
  e.respondWith(fetch(e.request).catch(function () { return caches.match(OFF); }));
});
