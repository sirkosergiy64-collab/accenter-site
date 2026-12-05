/**
 * Accenter — внутрішній офіс: сервер над Google-таблицями (Google Apps Script).
 *
 * Що робить: сторінка accenter.agency/office/ надсилає сюди запити, а цей скрипт
 * читає й записує таблиці «Accenter CRM» і «Accenter: база постачальників і артикулів»
 * від імені власника. Вхід — ті самі коди команди, що й на /panel/
 * (перевіряються на сервері Accenter, ролі: власник, менеджер, агент).
 *
 * Хто що бачить (ролі й коди видає власник у розділі «Команда»):
 *   власник  — усе;
 *   менеджер — CRM, задачі, собівартість (можна обмежити: лише свої угоди, без собівартості);
 *   агент    — постачальники, задачі, собівартість, без клієнтів;
 *   партнер  — CRM і гроші лише для перегляду, без постачальників.
 *
 * Оновлення коду: вставити новий код → Зберегти → Розгортання → Керування розгортаннями →
 * олівець → Версія: «Нова версія» → Розгорнути (адреса /exec не змінюється).
 *
 * Встановлення (один раз): Розгорнути → Нове розгортання → Вебзастосунок,
 * «Виконувати як: я», «Доступ: усі» → скопіювати URL вебзастосунку.
 */

const CRM_ID = '1jUvsC-QsJKhDMYhSu-ZNXtMKQgxInEUk1GtvMCmnOGc';
const BASE_ID = '1wafc27npsacx3Sw28JZjDnPafMM7WuMr0vc6gchqe7I';
const WORKER = 'https://accenter-viz.sirkosergiy64.workers.dev';
const TZ = 'Europe/Kiev';
const DEAL_SHEET = 'Угоди';
const DATE_COL = [1, 15, 19, 29];      // B Створено, P Дата кроку, T Очікуємо у Львові, AD Дата передоплати
const NUM_COL = [9, 10, 11, 21, 23, 26, 27, 28]; // J Сума, K Передоплата, L Оплачено, V План. собівартість, X Бюджет, AA Комісія %, AB Факт. собівартість, AC Оплачено фабриці
const FORMULA_COL = 12;                // M Залишок — формула, не чіпаємо
const EXTRA_HEAD = { 21: 'Собівартість, $', 22: 'Оновлено', 23: 'Бюджет клієнта, $', 24: 'Причина втрати', 25: 'Проблема', 26: 'Комісія дизайнеру, %', 27: 'Фактична собівартість, $', 28: 'Оплачено фабриці, $', 29: 'Дата передоплати' };
const WIDTH = 30;                      // A..AD
const COST_COLS = [21, 27, 28];        // приховуються для «без собівартості»
const WON = 'Передоплату отримано';
const PAY_SHEET = 'Платежі';
const PAY_HEAD = ['ID', 'Дата', 'Угода', 'Тип', 'Сума, $', 'Сума у валюті', 'Валюта', 'Коментар', 'Хто', 'Записано'];
const PAY_CLIENT = 'Від клієнта';
const PAY_COST = ['Фабриці', 'Доставка', 'Інше'];
const LOG_SHEET = 'Журнал';
const ITEM_SHEET = 'Позиції';
const ITEM_HEAD = ['ID', 'Угода', 'Артикул', 'Назва', 'Варіант', 'К-сть', 'Постачальник', 'Ціна клієнту за од., $', 'Собівартість план за од., $', 'Ціна фабриці за од., $', 'Статус', 'Готовність (план)', 'Коментар', 'Оновлено'];
const ITEM_ST = ['Очікує замовлення', 'Замовлено на фабриці', 'У виробництві', 'Готово на фабриці', 'На складі в Китаї', 'Інспекція пройдена', 'Виявлено брак', 'Відправлено з Китаю', 'Прибуло до Львова', 'Видано клієнту', 'Скасовано'];
const HIST_SHEET = 'Історія';
const HIST_TYPES = ['Дзвінок', 'Повідомлення', 'Зустріч', 'Нотатка'];
/* Автозадачі при зміні статусу: [назва задачі, через скільки днів] */
const AUTO_TASKS = {
  'Пропозицію надіслано': ['Звʼязатися з клієнтом щодо пропозиції', 2],
  'Передоплату отримано': ['Передати замовлення фабриці', 1],
  'На складі в Китаї': ['Інспекція товару, фото й відео клієнту', 2],
  'Прибуло до Львова': ['Отримати залишок оплати й відправити клієнту', 1],
  'Виконано': ['Попросити відгук і фото в інтерʼєрі', 7],
  'Відкладено': ['Нагадати клієнту про пропозицію', 30]
};
const TASK_SHEET = 'Задачі';
const TASK_HEAD = ['ID', 'Створено', 'Задача', 'Відповідальний', 'Термін', 'Статус', 'Угода', 'Автор', 'Коментар', 'Оновлено'];
const RADAR_SHEET = 'Радар';
const RADAR_HEAD = ['ID', 'Дата', 'Категорія', 'Назва', 'Фото', 'Посилання', 'Ціна, ¥', 'Продажі', 'Повторні, %', 'Фабрика', 'Реєстр', 'Маржа, $', 'Оцінка', 'Чому', 'Рішення', 'Хто вирішив', 'Коментар', 'Артикул'];
const DEFAULT_PEOPLE = ['ШІ-менеджер', 'Менеджер', 'Сергій'];

function doGet() { return out({ ok: true, app: 'Accenter office', v: 5 }); }

function doPost(e) {
  let q = {};
  try { q = JSON.parse(e.postData.contents); } catch (x) { return out({ error: 'bad' }); }
  const who = auth(q.code);
  if (who === 'limit') return out({ error: 'limit' });
  if (!who) return out({ error: 'code' });
  try {
    const R = who.role;
    if (q.action === 'boot') return out(boot(who, !!q.lite));
    if (q.action === 'boot2') return out(boot2(who));
    if (q.action === 'saveDeal') {
      if (R !== 'owner' && R !== 'mgr') return out({ error: 'role' });
      return out({ ok: true, deal: saveDeal(q.deal || {}, who) });
    }
    if (q.action === 'saveSupplier') {
      if (R !== 'owner' && R !== 'agent') return out({ error: 'role' });
      return out({ ok: true, supplier: saveSupplier(Object.assign({}, q.supplier || {}, { who: who })) });
    }
    if (q.action === 'saveTask') {
      if (R === 'partner') return out({ error: 'role' });
      return out({ ok: true, task: saveTask(q.task || {}, who) });
    }
    if (q.action === 'saveRadar') {
      if (R !== 'owner') return out({ error: 'role' });
      return out({ ok: true, item: saveRadar(q.item || {}, who) });
    }
    if (q.action === 'savePayment') {
      if (R !== 'owner' && R !== 'mgr') return out({ error: 'role' });
      return out(Object.assign({ ok: true }, savePayment(q.payment || {}, who)));
    }
    if (q.action === 'saveItem') {
      if (R === 'partner') return out({ error: 'role' });
      return out({ ok: true, item: saveItem(q.item || {}, who) });
    }
    if (q.action === 'addHist') {
      if (R !== 'owner' && R !== 'mgr') return out({ error: 'role' });
      return out({ ok: true, hist: addHist(q.hist || {}, who) });
    }
    if (q.action === 'setComm') {
      if (R !== 'owner') return out({ error: 'role' });
      return out({ ok: true, comm: setComm(q.comm || {}) });
    }
    if (q.action === 'setPeople') {
      if (R !== 'owner') return out({ error: 'role' });
      return out({ ok: true, people: setPeople(q.people || []) });
    }
    return out({ error: 'action' });
  } catch (x) {
    return out({ error: 'server', detail: String((x && x.message) || x).slice(0, 300) });
  }
}

function out(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }

/* ---------- вхід: код команди перевіряє сервер Accenter (/mgr) ---------- */
function auth(code) {
  code = String(code || '').trim().toUpperCase();
  if (!code || code.length > 40) return null;
  const cache = CacheService.getScriptCache();
  const fails = +(cache.get('fails') || 0);
  if (fails > 40) return 'limit';
  const key = 'a:' + Utilities.base64EncodeWebSafe(Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, code));
  const hit = cache.get(key);
  if (hit) return JSON.parse(hit);
  const r = UrlFetchApp.fetch(WORKER + '/mgr', {
    method: 'post', contentType: 'application/json', muteHttpExceptions: true,
    headers: { Origin: 'https://accenter.agency' }, payload: JSON.stringify({ code: code })
  });
  let who = null;
  if (r.getResponseCode() === 200) {
    const j = JSON.parse(r.getContentText());
    if (j.role) who = { role: j.role, n: j.n || '', own: !!j.own, nocost: !!j.nocost };
  }
  if (who) cache.put(key, JSON.stringify(who), 300);
  else cache.put('fails', String(fails + 1), 900);
  return who;
}

/* ---------- читання ---------- */
function boot(who, lite) {
  const R = who.role;
  migrate();
  const res = { who: who, now: Utilities.formatDate(new Date(), TZ, 'dd.MM.yyyy HH:mm'), people: getPeople() };
  if (R !== 'agent') {
    const d = readDeals();
    if (who.own && R === 'mgr') d.rows = d.rows.filter(function (r) { return String(r.v[16]).trim() === who.n; });
    if (who.nocost) d.rows.forEach(function (r) { COST_COLS.forEach(function (j) { r.v[j] = ''; }); });
    res.deals = d; res.ref = readRef();
    const ids = d.rows.map(function (r) { return String(r.v[0]); });
    res.payments = readPayments().filter(function (p) { return ids.indexOf(String(p.v[2])) > -1 && (!who.nocost || p.v[3] === PAY_CLIENT); });
  }
  if (R === 'owner' && !lite) res.log = readLog(150);
  const visIds = res.deals ? res.deals.rows.map(function (r) { return String(r.v[0]); }) : null;
  res.items = readItems().filter(function (it) { return !visIds || visIds.indexOf(String(it.v[1])) > -1; });
  if (who.nocost || R === 'agent') res.items.forEach(function (it) { it.v[8] = ''; if (who.nocost) it.v[9] = ''; });
  if (R === 'agent') res.items.forEach(function (it) { it.v[7] = ''; });
  if (visIds && !lite) res.hist = readHist().filter(function (h) { return visIds.indexOf(String(h[1])) > -1; }).slice(-1500);
  const comm = getComm();
  res.comm = R === 'owner' || R === 'partner' ? comm : (comm[who.n] ? { [who.n]: comm[who.n] } : {});
  res.itemStatuses = ITEM_ST;
  if (lite) res.lite = 1;
  if (!lite && (R === 'owner' || R === 'agent')) { res.suppliers = readTable(BASE_ID, 'Постачальники'); res.articles = readTable(BASE_ID, 'Артикули Accenter'); }
  if (R !== 'partner') res.tasks = readTasks(who);
  if (R === 'owner' && !lite) { radarSheet(); res.radar = readTable(BASE_ID, RADAR_SHEET); }
  res.settings = readSettings();
  return res;
}

/* друга хвиля: важкі таблиці вантажаться у фоні, коли офіс уже відкрито */
function boot2(who) {
  const R = who.role, res = {};
  if (R === 'owner') res.log = readLog(150);
  if (R !== 'agent') {
    const d = readDeals();
    if (who.own && R === 'mgr') d.rows = d.rows.filter(function (r) { return String(r.v[16]).trim() === who.n; });
    const ids = d.rows.map(function (r) { return String(r.v[0]); });
    res.hist = readHist().filter(function (h) { return ids.indexOf(String(h[1])) > -1; }).slice(-1500);
  }
  if (R === 'owner' || R === 'agent') { res.suppliers = readTable(BASE_ID, 'Постачальники'); res.articles = readTable(BASE_ID, 'Артикули Accenter'); }
  if (R === 'owner') { radarSheet(); res.radar = readTable(BASE_ID, RADAR_SHEET); }
  return res;
}

function fmt(v, j) {
  if (v instanceof Date) return Utilities.formatDate(v, TZ, 'dd.MM.yyyy');
  if (typeof v === 'number' && DATE_COL.indexOf(j) > -1) return Utilities.formatDate(new Date(Math.round((v - 25569) * 864e5)), 'UTC', 'dd.MM.yyyy');
  return v === null || v === undefined ? '' : v;
}

function dealSheet() {
  const sh = SpreadsheetApp.openById(CRM_ID).getSheetByName(DEAL_SHEET);
  const head = sh.getRange(1, 1, 1, WIDTH).getValues()[0];
  Object.keys(EXTRA_HEAD).forEach(function (j) { if (!head[j]) sh.getRange(1, +j + 1).setValue(EXTRA_HEAD[j]); });
  return sh;
}

function readDeals() {
  const sh = dealSheet();
  const n = sh.getLastRow();
  if (n < 2) return { head: [], rows: [] };
  const vals = sh.getRange(1, 1, n, WIDTH).getValues();
  const head = vals[0].map(String);
  const rows = [];
  for (let i = 1; i < vals.length; i++) {
    const v = vals[i];
    if (!String(v[0]).trim() && !String(v[2]).trim()) continue;
    rows.push({ row: i + 1, v: v.map(fmt) });
  }
  return { head: head, rows: rows };
}

function readRef() {
  const v = SpreadsheetApp.openById(CRM_ID).getSheetByName('Довідник').getRange('A1:F60').getDisplayValues();
  const statuses = [], lists = {};
  let cur = null;
  v.slice(1).forEach(function (r) {
    if (r[1]) statuses.push({ s: r[1], what: r[2], who: r[3] });
    const x = String(r[5] || '').trim();
    if (!x) { cur = null; return; }
    if (cur === null) { cur = x; lists[cur] = []; } else lists[cur].push(x);
  });
  return { statuses: statuses, lists: lists };
}

function readTable(id, name) {
  const sh = SpreadsheetApp.openById(id).getSheetByName(name);
  if (!sh) return { head: [], rows: [] };
  const v = sh.getDataRange().getDisplayValues();
  const head = v[0].map(String);
  return { head: head, rows: v.slice(1).filter(function (r) { return r.join('').trim(); }) };
}

function readSettings() {
  try {
    const v = SpreadsheetApp.openById(BASE_ID).getSheetByName('Налаштування').getRange('E1:G12').getDisplayValues();
    const o = {};
    v.forEach(function (r) { if (r[0]) o[r[0]] = r[1]; });
    return o;
  } catch (x) { return {}; }
}

/* ---------- запис ---------- */
function toDate(s) {
  s = String(s || '').trim();
  let m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s);
  if (m) return new Date(+m[1], +m[2] - 1, +m[3], 12);
  m = /^(\d{1,2})\.(\d{1,2})\.(\d{4})$/.exec(s);
  if (m) return new Date(+m[3], +m[2] - 1, +m[1], 12);
  return '';
}
function toNum(s) {
  const t = String(s === null || s === undefined ? '' : s).replace(/[^\d.,-]/g, '').replace(',', '.');
  return t && t !== '-' && !isNaN(+t) ? +t : '';
}

function saveDeal(d, who) {
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const sh = dealSheet();
    const n = Math.max(sh.getLastRow(), 1);
    const ids = sh.getRange(1, 1, n, 3).getValues();
    const v = (d.v || []).slice(0, WIDTH);
    while (v.length < WIDTH) v.push('');
    let id = String(v[0] || '').trim(), row = 0;
    if (id) for (let i = 1; i < ids.length; i++) if (String(ids[i][0]).trim() === id) { row = i + 1; break; }
    if (!row) {
      if (d.isNew !== true) throw new Error('Угоду ' + id + ' не знайдено в таблиці');
      let max = 0, last = 1;
      for (let i = 1; i < ids.length; i++) {
        const m = /(\d+)$/.exec(String(ids[i][0])); if (m) max = Math.max(max, +m[1]);
        if (String(ids[i][0]).trim() || String(ids[i][2]).trim()) last = i + 1;
      }
      id = 'CRM-' + String(max + 1).padStart(3, '0');
      row = last + 1;
      if (!v[1]) v[1] = Utilities.formatDate(new Date(), TZ, 'dd.MM.yyyy');
    }
    if (row && who.role === 'mgr' && who.own && !d.isNew) {
      const cur = String(sh.getRange(row, 17).getValue()).trim();
      if (cur !== who.n) throw new Error('Це угода іншого менеджера');
    }
    const old = !d.isNew ? sh.getRange(row, 1, 1, WIDTH).getValues()[0].map(fmt) : null;
    if (who.nocost) COST_COLS.forEach(function (j) { v[j] = old ? old[j] : ''; });
    if (String(v[13]).trim() === 'Втрачено' && !String(v[24]).trim()) throw new Error('Вкажіть причину втрати');
    if (String(v[13]).trim() === WON && !String(v[29]).trim()) v[29] = Utilities.formatDate(new Date(), TZ, 'dd.MM.yyyy');
    v[0] = id;
    v[22] = Utilities.formatDate(new Date(), TZ, 'dd.MM.yyyy HH:mm') + ' · ' + (who.n || who.role);
    const cells = v.map(function (x, j) {
      if (DATE_COL.indexOf(j) > -1) return toDate(x);
      if (NUM_COL.indexOf(j) > -1) return toNum(x);
      return String(x === null || x === undefined ? '' : x).slice(0, 2000);
    });
    sh.getRange(row, 1, 1, FORMULA_COL).setValues([cells.slice(0, FORMULA_COL)]);
    sh.getRange(row, FORMULA_COL + 2, 1, WIDTH - FORMULA_COL - 1).setValues([cells.slice(FORMULA_COL + 1)]);
    [2, 16, 20].forEach(function (c) { sh.getRange(row, c).setNumberFormat('dd.mm.yyyy'); });
    [10, 11, 12, 22, 24, 28, 29].forEach(function (c) { sh.getRange(row, c).setNumberFormat('$#,##0;($#,##0);"-"'); });
    sh.getRange(row, 30).setNumberFormat('dd.mm.yyyy');
    SpreadsheetApp.flush();
    const back = sh.getRange(row, 1, 1, WIDTH).getValues()[0].map(fmt);
    const head = sh.getRange(1, 1, 1, WIDTH).getValues()[0];
    if (!old) log(who, 'Нова угода', id, String(back[2]));
    else {
      const ch = [];
      back.forEach(function (x, j) { if (j !== 22 && j !== FORMULA_COL && String(x) !== String(old[j])) ch.push(head[j] + ': ' + (old[j] === '' ? '—' : old[j]) + ' → ' + (x === '' ? '—' : x)); });
      if (ch.length) log(who, 'Зміна угоди', id, ch.join('; '));
    }
    const st = String(back[13]).trim();
    if (!old) hist(id, 'Статус', 'Створено зі статусом «' + st + '»', who);
    else if (String(old[13]).trim() !== st) hist(id, 'Статус', '«' + old[13] + '» → «' + st + '»' + (st === 'Втрачено' && back[24] ? ' · причина: ' + back[24] : ''), who);
    if (old && String(old[25]).trim() !== String(back[25]).trim()) hist(id, 'Проблема', back[25] ? 'Позначено: ' + back[25] : 'Проблему знято', who);
    let auto = null;
    if (AUTO_TASKS[st] && (!old || String(old[13]).trim() !== st)) {
      const due = new Date(); due.setDate(due.getDate() + AUTO_TASKS[st][1]);
      auto = saveTask({ isNew: true, v: ['', '', AUTO_TASKS[st][0] + ' · ' + back[2], back[16] || who.n, Utilities.formatDate(due, TZ, 'dd.MM.yyyy'), 'Відкрита', id, '', 'Створено автоматично: статус «' + st + '»', ''] }, { n: 'Офіс (авто)', role: 'owner' }, true);
    }
    if (who.nocost) COST_COLS.forEach(function (j) { back[j] = ''; });
    return { row: row, v: back, autoTask: auto };
  } finally { lock.releaseLock(); }
}

function saveSupplier(s) {
  const sh = SpreadsheetApp.openById(BASE_ID).getSheetByName('Постачальники');
  const v = sh.getDataRange().getDisplayValues();
  const head = v[0];
  const cSt = head.indexOf('Статус'), cNo = head.indexOf('Примітки');
  for (let i = 1; i < v.length; i++) {
    if (String(v[i][0]).trim() === String(s.id || '').trim()) {
      if (cSt > -1 && s.status !== undefined) sh.getRange(i + 1, cSt + 1).setValue(String(s.status).slice(0, 200));
      if (cNo > -1 && s.notes !== undefined) sh.getRange(i + 1, cNo + 1).setValue(String(s.notes).slice(0, 5000));
      log(s.who || {}, 'Нотатки постачальника', s.id, String(s.status || ''));
      return sh.getRange(i + 1, 1, 1, head.length).getDisplayValues()[0];
    }
  }
  throw new Error('Постачальника ' + s.id + ' не знайдено');
}

/* ---------- люди (список «Відповідальний») ---------- */
function getPeople() {
  const p = PropertiesService.getScriptProperties().getProperty('people');
  return p ? JSON.parse(p) : DEFAULT_PEOPLE;
}
function setPeople(list) {
  const names = [];
  DEFAULT_PEOPLE.concat(list).forEach(function (x) { x = String(x || '').trim().slice(0, 40); if (x && names.indexOf(x) < 0) names.push(x); });
  PropertiesService.getScriptProperties().setProperty('people', JSON.stringify(names));
  const rule = SpreadsheetApp.newDataValidation().requireValueInList(names, true).setAllowInvalid(true).build();
  dealSheet().getRange('Q2:Q1000').setDataValidation(rule);
  return names;
}

/* ---------- задачі ---------- */
function taskSheet() {
  const ss = SpreadsheetApp.openById(CRM_ID);
  let sh = ss.getSheetByName(TASK_SHEET);
  if (!sh) {
    sh = ss.insertSheet(TASK_SHEET);
    sh.getRange(1, 1, 1, TASK_HEAD.length).setValues([TASK_HEAD]).setFontWeight('bold').setBackground('#1d1a16').setFontColor('#ffffff');
    sh.setFrozenRows(1);
    sh.getRange('B2:B1000').setNumberFormat('dd.mm.yyyy');
    sh.getRange('E2:E1000').setNumberFormat('dd.mm.yyyy');
    [70, 90, 320, 130, 90, 100, 90, 110, 260, 150].forEach(function (w, i) { sh.setColumnWidth(i + 1, w); });
  }
  return sh;
}
function readTasks(who) {
  const sh = taskSheet(), n = sh.getLastRow();
  if (n < 2) return { head: TASK_HEAD, rows: [] };
  let rows = sh.getRange(2, 1, n - 1, TASK_HEAD.length).getValues()
    .map(function (v, i) { return { row: i + 2, v: v.map(function (x) { return x instanceof Date ? Utilities.formatDate(x, TZ, 'dd.MM.yyyy') : x; }) }; })
    .filter(function (r) { return String(r.v[0]).trim(); });
  if (who.role !== 'owner' && who.own) rows = rows.filter(function (r) { return r.v[3] === who.n || r.v[7] === who.n; });
  return { head: TASK_HEAD, rows: rows };
}
function saveTask(t, who, nested) {
  const lock = nested ? null : LockService.getScriptLock();
  if (lock) lock.waitLock(20000);
  try {
    const sh = taskSheet(), n = Math.max(sh.getLastRow(), 1);
    const ids = sh.getRange(1, 1, n, 1).getValues().map(function (r) { return String(r[0]).trim(); });
    const v = (t.v || []).slice(0, TASK_HEAD.length);
    while (v.length < TASK_HEAD.length) v.push('');
    let id = String(v[0] || '').trim(), row = id ? ids.indexOf(id) + 1 : 0;
    if (row < 2) {
      if (t.isNew !== true) throw new Error('Задачу ' + id + ' не знайдено');
      let max = 0; ids.forEach(function (x) { const m = /(\d+)$/.exec(x); if (m) max = Math.max(max, +m[1]); });
      id = 'T-' + String(max + 1).padStart(3, '0');
      row = n + 1;
      v[1] = new Date();
      v[7] = who.n || who.role;
      if (!v[5]) v[5] = 'Відкрита';
    } else {
      v[1] = sh.getRange(row, 2).getValue();
      v[7] = sh.getRange(row, 8).getValue();
    }
    v[0] = id;
    v[4] = toDate(v[4]);
    v[9] = Utilities.formatDate(new Date(), TZ, 'dd.MM.yyyy HH:mm') + ' · ' + (who.n || who.role);
    sh.getRange(row, 1, 1, TASK_HEAD.length).setValues([v.map(function (x) { return x instanceof Date ? x : String(x === null || x === undefined ? '' : x).slice(0, 2000); })]);
    SpreadsheetApp.flush();
    if (!nested) log(who, t.isNew === true ? 'Нова задача' : 'Зміна задачі', id, String(v[2]).slice(0, 200) + ' · ' + v[3] + ' · ' + v[5]);
    return { row: row, v: sh.getRange(row, 1, 1, TASK_HEAD.length).getValues()[0].map(function (x) { return x instanceof Date ? Utilities.formatDate(x, TZ, 'dd.MM.yyyy') : x; }) };
  } finally { if (lock) lock.releaseLock(); }
}

/* ---------- радар новинок (заповнює щотижнева добірка, вирішує власник) ---------- */
function radarSheet() {
  const ss = SpreadsheetApp.openById(BASE_ID);
  let sh = ss.getSheetByName(RADAR_SHEET);
  if (!sh) {
    sh = ss.insertSheet(RADAR_SHEET);
    sh.getRange(1, 1, 1, RADAR_HEAD.length).setValues([RADAR_HEAD]).setFontWeight('bold').setBackground('#1d1a16').setFontColor('#ffffff');
    sh.setFrozenRows(1);
  }
  return sh;
}
function saveRadar(it, who) {
  const sh = radarSheet(), v = sh.getDataRange().getDisplayValues(), head = v[0];
  const cD = head.indexOf('Рішення'), cW = head.indexOf('Хто вирішив'), cC = head.indexOf('Коментар');
  for (let i = 1; i < v.length; i++) {
    if (String(v[i][0]).trim() === String(it.id || '').trim()) {
      if (it.decision !== undefined) sh.getRange(i + 1, cD + 1).setValue(String(it.decision).slice(0, 40));
      sh.getRange(i + 1, cW + 1).setValue((who.n || who.role) + ' · ' + Utilities.formatDate(new Date(), TZ, 'dd.MM.yyyy'));
      if (it.comment !== undefined) sh.getRange(i + 1, cC + 1).setValue(String(it.comment).slice(0, 1000));
      log(who, 'Радар: рішення', it.id, String(it.decision || '—'));
      return sh.getRange(i + 1, 1, 1, head.length).getDisplayValues()[0];
    }
  }
  throw new Error('Модель ' + it.id + ' не знайдено в радарі');
}

/* ---------- платежі ---------- */
function paySheet() {
  const ss = SpreadsheetApp.openById(CRM_ID);
  let sh = ss.getSheetByName(PAY_SHEET);
  if (!sh) {
    sh = ss.insertSheet(PAY_SHEET);
    sh.getRange(1, 1, 1, PAY_HEAD.length).setValues([PAY_HEAD]).setFontWeight('bold').setBackground('#1d1a16').setFontColor('#ffffff');
    sh.setFrozenRows(1);
    sh.getRange('B2:B2000').setNumberFormat('dd.mm.yyyy');
    sh.getRange('E2:E2000').setNumberFormat('$#,##0.00');
  }
  return sh;
}
function readPayments() {
  const sh = paySheet(), n = sh.getLastRow();
  if (n < 2) return [];
  return sh.getRange(2, 1, n - 1, PAY_HEAD.length).getValues()
    .map(function (v, i) { return { row: i + 2, v: v.map(function (x) { return x instanceof Date ? Utilities.formatDate(x, TZ, 'dd.MM.yyyy') : x; }) }; })
    .filter(function (p) { return String(p.v[0]).trim(); });
}
function savePayment(p, who) {
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const deal = String(p.deal || '').trim(), type = String(p.type || '').trim(), sum = toNum(p.sum);
    if (!deal || sum === '' || [PAY_CLIENT].concat(PAY_COST).indexOf(type) < 0) throw new Error('Вкажіть угоду, тип і суму платежу');
    if (who.nocost && type !== PAY_CLIENT) throw new Error('Цей тип платежу недоступний для вашої ролі');
    const dsh = dealSheet(), n = dsh.getLastRow(), ids = dsh.getRange(1, 1, n, 17).getValues();
    let row = 0;
    for (let i = 1; i < ids.length; i++) if (String(ids[i][0]).trim() === deal) { row = i + 1; break; }
    if (!row) throw new Error('Угоду ' + deal + ' не знайдено');
    if (who.role === 'mgr' && who.own && String(ids[row - 1][16]).trim() !== who.n) throw new Error('Це угода іншого менеджера');
    const sh = paySheet(), last = Math.max(sh.getLastRow(), 1);
    let max = 0; sh.getRange(1, 1, last, 1).getValues().forEach(function (r) { const m = /(\d+)$/.exec(String(r[0])); if (m) max = Math.max(max, +m[1]); });
    const id = 'P-' + String(max + 1).padStart(4, '0');
    sh.getRange(last + 1, 1, 1, PAY_HEAD.length).setValues([[id, toDate(p.date) || new Date(), deal, type, sum, toNum(p.amount), String(p.cur || '').slice(0, 5), String(p.note || '').slice(0, 500), who.n || who.role, Utilities.formatDate(new Date(), TZ, 'dd.MM.yyyy HH:mm')]]);
    SpreadsheetApp.flush();
    /* перерахунок угоди: L Оплачено (від клієнта), AB Фактична собівартість, AC Оплачено фабриці */
    const all = readPayments().filter(function (x) { return String(x.v[2]) === deal; });
    const sumOf = function (types) { return all.filter(function (x) { return types.indexOf(x.v[3]) > -1; }).reduce(function (a, x) { return a + (+x.v[4] || 0); }, 0); };
    dsh.getRange(row, 12).setValue(sumOf([PAY_CLIENT]));
    dsh.getRange(row, 28).setValue(sumOf(PAY_COST));
    dsh.getRange(row, 29).setValue(sumOf(['Фабриці']));
    SpreadsheetApp.flush();
    log(who, 'Платіж', deal, type + ' $' + sum + (p.note ? ' · ' + p.note : ''));
    hist(deal, 'Платіж', type + ': $' + sum + (p.note ? ' · ' + p.note : ''), who);
    const back = dsh.getRange(row, 1, 1, WIDTH).getValues()[0].map(fmt);
    if (who.nocost) COST_COLS.forEach(function (j) { back[j] = ''; });
    return { deal: { row: row, v: back }, payments: all.filter(function (x) { return !who.nocost || x.v[3] === PAY_CLIENT; }) };
  } finally { lock.releaseLock(); }
}

/* ---------- журнал дій ---------- */
function logSheet() {
  const ss = SpreadsheetApp.openById(CRM_ID);
  let sh = ss.getSheetByName(LOG_SHEET);
  if (!sh) {
    sh = ss.insertSheet(LOG_SHEET);
    sh.getRange(1, 1, 1, 5).setValues([['Час', 'Хто', 'Дія', 'Обʼєкт', 'Деталі']]).setFontWeight('bold').setBackground('#1d1a16').setFontColor('#ffffff');
    sh.setFrozenRows(1);
    [130, 120, 160, 90, 600].forEach(function (w, i) { sh.setColumnWidth(i + 1, w); });
  }
  return sh;
}
function log(who, action, obj, details) {
  try { logSheet().appendRow([Utilities.formatDate(new Date(), TZ, 'dd.MM.yyyy HH:mm'), (who && (who.n || who.role)) || '', action, obj, String(details || '').slice(0, 3000)]); } catch (x) {}
}
function readLog(n) {
  const sh = logSheet(), last = sh.getLastRow();
  if (last < 2) return [];
  const k = Math.min(n, last - 1);
  return sh.getRange(last - k + 1, 1, k, 5).getDisplayValues().reverse();
}

/* ---------- одноразове оновлення таблиці під нову структуру ---------- */
function migrate() {
  const P = PropertiesService.getScriptProperties();
  if (P.getProperty('mig4') !== '1') { itemSheet(); histSheet(); P.setProperty('mig4', '1'); }
  if (P.getProperty('mig3') === '1') return;
  const ss = SpreadsheetApp.openById(CRM_ID);
  paySheet(); logSheet(); taskSheet();
  /* Воронка: 21 статус із «Довідника» */
  const v = ss.getSheetByName('Воронка');
  if (v) {
    v.getRange('A1:D40').clearContent();
    const f = [['Статус', 'Угод', 'Сума угод, $', 'Оплачено, $']];
    for (let r = 2; r <= 22; r++) f.push(["='Довідник'!B" + r, "=COUNTIF('Угоди'!$N$2:$N,A" + r + ')', "=SUMIF('Угоди'!$N$2:$N,A" + r + ",'Угоди'!$J$2:$J)", "=SUMIF('Угоди'!$N$2:$N,A" + r + ",'Угоди'!$L$2:$L)"]);
    f.push(['Разом', '=SUM(B2:B22)', '=SUM(C2:C22)', '=SUM(D2:D22)']);
    f.push(['', '', '', '']);
    f.push(['Продаж у роботі (статуси 1–9)', '=SUM(B2:B10)', '=SUM(C2:C10)', '']);
    f.push(['Виконання замовлень (статуси 10–18)', '=SUM(B11:B19)', '=SUM(C11:C19)', '=SUM(D11:D19)']);
    f.push(['Чекають дії Сергія (КП на погодженні)', '=B7', '', '']);
    f.push(['Прострочені кроки (дата кроку минула)', "=COUNTIFS('Угоди'!$P$2:$P,\"<\"&TODAY(),'Угоди'!$N$2:$N,\"<>Виконано\",'Угоди'!$N$2:$N,\"<>Втрачено\",'Угоди'!$N$2:$N,\"<>Відкладено\",'Угоди'!$N$2:$N,\"<>\")", '', '']);
    f.push(['Угоди з проблемою', "=COUNTIF('Угоди'!$Z$2:$Z,\"?*\")", '', '']);
    v.getRange(1, 1, f.length, 4).setFormulas(f.map(function (r) { return r.map(function (x) { return String(x).charAt(0) === '=' ? x : ''; }); }));
    f.forEach(function (r, i) { r.forEach(function (x, j) { if (x && String(x).charAt(0) !== '=') v.getRange(i + 1, j + 1).setValue(x); }); });
    v.getRange('C2:D30').setNumberFormat('$#,##0;($#,##0);"-"');
  }
  /* прострочена дата кроку — червоним */
  const d = ss.getSheetByName(DEAL_SHEET);
  const rules = d.getConditionalFormatRules();
  rules.unshift(SpreadsheetApp.newConditionalFormatRule()
    .whenFormulaSatisfied('=AND(LEN($P2)>0,$P2<TODAY(),$N2<>"Виконано",$N2<>"Втрачено",$N2<>"Відкладено")')
    .setBold(true).setFontColor('#c52828').setRanges([d.getRange('P2:P1000')]).build());
  d.setConditionalFormatRules(rules);
  P.setProperty('mig3', '1');
}

/* ---------- товари в угоді (окремий статус кожного) ---------- */
function itemSheet() {
  const ss = SpreadsheetApp.openById(CRM_ID);
  let sh = ss.getSheetByName(ITEM_SHEET);
  if (!sh) {
    sh = ss.insertSheet(ITEM_SHEET);
    sh.getRange(1, 1, 1, ITEM_HEAD.length).setValues([ITEM_HEAD]).setFontWeight('bold').setBackground('#1d1a16').setFontColor('#ffffff');
    sh.setFrozenRows(1);
    sh.getRange('H2:J3000').setNumberFormat('$#,##0.00');
    sh.getRange('L2:L3000').setNumberFormat('dd.mm.yyyy');
    sh.getRange('K2:K3000').setDataValidation(SpreadsheetApp.newDataValidation().requireValueInList(ITEM_ST, true).setAllowInvalid(true).build());
  }
  return sh;
}
function readItems() {
  const sh = itemSheet(), n = sh.getLastRow();
  if (n < 2) return [];
  return sh.getRange(2, 1, n - 1, ITEM_HEAD.length).getValues()
    .map(function (v, i) { return { row: i + 2, v: v.map(function (x) { return x instanceof Date ? Utilities.formatDate(x, TZ, 'dd.MM.yyyy') : x; }) }; })
    .filter(function (it) { return String(it.v[0]).trim(); });
}
function saveItem(it, who) {
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const sh = itemSheet(), n = Math.max(sh.getLastRow(), 1);
    const ids = sh.getRange(1, 1, n, 2).getValues();
    const v = (it.v || []).slice(0, ITEM_HEAD.length);
    while (v.length < ITEM_HEAD.length) v.push('');
    let id = String(v[0] || '').trim(), row = 0;
    for (let i = 1; i < ids.length; i++) if (id && String(ids[i][0]).trim() === id) { row = i + 1; break; }
    const old = row ? sh.getRange(row, 1, 1, ITEM_HEAD.length).getValues()[0] : null;
    if (!row) {
      if (it.isNew !== true || who.role === 'agent') throw new Error('Позицію не знайдено');
      if (!String(v[1]).trim()) throw new Error('Вкажіть угоду');
      let max = 0; ids.forEach(function (r) { const m = /(\d+)$/.exec(String(r[0])); if (m) max = Math.max(max, +m[1]); });
      id = 'I-' + String(max + 1).padStart(4, '0'); row = n + 1;
      if (!v[10]) v[10] = ITEM_ST[0];
    }
    if (old && who.role === 'agent') {           /* агент змінює лише виробничі поля */
      const keep = old.slice();
      keep[10] = v[10]; keep[11] = v[11]; keep[12] = v[12]; keep[9] = v[9] !== '' ? v[9] : old[9];
      for (let j = 0; j < v.length; j++) v[j] = keep[j];
    } else if (old && who.nocost) { v[8] = old[8]; v[9] = old[9]; }
    if (who.role === 'mgr' && who.own) {
      const dsh = dealSheet(), dn = dsh.getLastRow(), dv = dsh.getRange(1, 1, dn, 17).getValues();
      const d = dv.filter(function (r) { return String(r[0]).trim() === String(v[1]).trim(); })[0];
      if (!d || String(d[16]).trim() !== who.n) throw new Error('Це угода іншого менеджера');
    }
    v[0] = id;
    v[13] = Utilities.formatDate(new Date(), TZ, 'dd.MM.yyyy HH:mm') + ' · ' + (who.n || who.role);
    const cells = v.map(function (x, j) {
      if (j === 5 || j === 7 || j === 8 || j === 9) return toNum(x);
      if (j === 11) return toDate(x);
      return String(x === null || x === undefined ? '' : x).slice(0, 1000);
    });
    sh.getRange(row, 1, 1, ITEM_HEAD.length).setValues([cells]);
    SpreadsheetApp.flush();
    const back = sh.getRange(row, 1, 1, ITEM_HEAD.length).getValues()[0].map(function (x) { return x instanceof Date ? Utilities.formatDate(x, TZ, 'dd.MM.yyyy') : x; });
    if (!old) hist(back[1], 'Позиція', 'Додано: ' + back[2] + ' ' + back[3] + (back[4] ? ' (' + back[4] + ')' : '') + ' ×' + back[5], who);
    else if (String(old[10]) !== String(back[10])) hist(back[1], 'Позиція', back[2] + ' ' + back[3] + ': «' + old[10] + '» → «' + back[10] + '»', who);
    if (who.role === 'agent') { back[7] = ''; back[8] = ''; }
    if (who.nocost) { back[8] = ''; back[9] = ''; }
    return { row: row, v: back };
  } finally { lock.releaseLock(); }
}

/* ---------- історія угоди: статуси, платежі, позиції, дзвінки й нотатки ---------- */
function histSheet() {
  const ss = SpreadsheetApp.openById(CRM_ID);
  let sh = ss.getSheetByName(HIST_SHEET);
  if (!sh) {
    sh = ss.insertSheet(HIST_SHEET);
    sh.getRange(1, 1, 1, 5).setValues([['Час', 'Угода', 'Тип', 'Текст', 'Хто']]).setFontWeight('bold').setBackground('#1d1a16').setFontColor('#ffffff');
    sh.setFrozenRows(1);
    [130, 90, 110, 600, 120].forEach(function (w, i) { sh.setColumnWidth(i + 1, w); });
  }
  return sh;
}
function hist(deal, type, text, who) {
  try { histSheet().appendRow([Utilities.formatDate(new Date(), TZ, 'dd.MM.yyyy HH:mm'), deal, type, String(text || '').slice(0, 3000), (who && (who.n || who.role)) || '']); } catch (x) {}
}
function readHist() {
  const sh = histSheet(), n = sh.getLastRow();
  if (n < 2) return [];
  return sh.getRange(2, 1, n - 1, 5).getDisplayValues();
}
function addHist(h, who) {
  const deal = String(h.deal || '').trim(), type = HIST_TYPES.indexOf(h.type) > -1 ? h.type : 'Нотатка', text = String(h.text || '').trim();
  if (!deal || !text) throw new Error('Вкажіть угоду й текст');
  if (who.role === 'mgr' && who.own) {
    const dsh = dealSheet(), dv = dsh.getRange(1, 1, dsh.getLastRow(), 17).getValues();
    const d = dv.filter(function (r) { return String(r[0]).trim() === deal; })[0];
    if (!d || String(d[16]).trim() !== who.n) throw new Error('Це угода іншого менеджера');
  }
  hist(deal, type, text, who);
  return [Utilities.formatDate(new Date(), TZ, 'dd.MM.yyyy HH:mm'), deal, type, text, who.n || who.role];
}

/* ---------- комісія менеджерів ---------- */
function getComm() {
  const p = PropertiesService.getScriptProperties().getProperty('comm');
  return p ? JSON.parse(p) : {};
}
function setComm(c) {
  const all = getComm(), n = String(c.n || '').trim().slice(0, 40);
  if (!n) throw new Error('Вкажіть людину');
  if (c.del) delete all[n];
  else all[n] = { pct: Math.max(0, Math.min(100, +c.pct || 0)), base: ['sum', 'profit'].indexOf(c.base) > -1 ? c.base : 'profit', fix: Math.max(0, +c.fix || 0) };
  PropertiesService.getScriptProperties().setProperty('comm', JSON.stringify(all));
  return all;
}
