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
const DATE_COL = [1, 15, 19];          // B Створено, P Дата кроку, T Очікуємо у Львові
const NUM_COL = [9, 10, 11, 21];       // J Сума, K Передоплата, L Оплачено, V Собівартість
const FORMULA_COL = 12;                // M Залишок — формула, не чіпаємо
const EXTRA_HEAD = { 21: 'Собівартість, $', 22: 'Оновлено' };
const WIDTH = 23;                      // A..W
const TASK_SHEET = 'Задачі';
const TASK_HEAD = ['ID', 'Створено', 'Задача', 'Відповідальний', 'Термін', 'Статус', 'Угода', 'Автор', 'Коментар', 'Оновлено'];
const RADAR_SHEET = 'Радар';
const RADAR_HEAD = ['ID', 'Дата', 'Категорія', 'Назва', 'Фото', 'Посилання', 'Ціна, ¥', 'Продажі', 'Повторні, %', 'Фабрика', 'Реєстр', 'Маржа, $', 'Оцінка', 'Чому', 'Рішення', 'Хто вирішив', 'Коментар', 'Артикул'];
const DEFAULT_PEOPLE = ['ШІ-менеджер', 'Менеджер', 'Сергій'];

function doGet() { return out({ ok: true, app: 'Accenter office', v: 2 }); }

function doPost(e) {
  let q = {};
  try { q = JSON.parse(e.postData.contents); } catch (x) { return out({ error: 'bad' }); }
  const who = auth(q.code);
  if (who === 'limit') return out({ error: 'limit' });
  if (!who) return out({ error: 'code' });
  try {
    const R = who.role;
    if (q.action === 'boot') return out(boot(who));
    if (q.action === 'saveDeal') {
      if (R !== 'owner' && R !== 'mgr') return out({ error: 'role' });
      return out({ ok: true, deal: saveDeal(q.deal || {}, who) });
    }
    if (q.action === 'saveSupplier') {
      if (R !== 'owner' && R !== 'agent') return out({ error: 'role' });
      return out({ ok: true, supplier: saveSupplier(q.supplier || {}) });
    }
    if (q.action === 'saveTask') {
      if (R === 'partner') return out({ error: 'role' });
      return out({ ok: true, task: saveTask(q.task || {}, who) });
    }
    if (q.action === 'saveRadar') {
      if (R !== 'owner') return out({ error: 'role' });
      return out({ ok: true, item: saveRadar(q.item || {}, who) });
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
function boot(who) {
  const R = who.role;
  const res = { who: who, now: Utilities.formatDate(new Date(), TZ, 'dd.MM.yyyy HH:mm'), people: getPeople() };
  if (R !== 'agent') {
    const d = readDeals();
    if (who.own && R === 'mgr') d.rows = d.rows.filter(function (r) { return String(r.v[16]).trim() === who.n; });
    if (who.nocost) d.rows.forEach(function (r) { r.v[21] = ''; });
    res.deals = d; res.ref = readRef();
  }
  if (R === 'owner' || R === 'agent') { res.suppliers = readTable(BASE_ID, 'Постачальники'); res.articles = readTable(BASE_ID, 'Артикули Accenter'); }
  if (R !== 'partner') res.tasks = readTasks(who);
  if (R === 'owner') { radarSheet(); res.radar = readTable(BASE_ID, RADAR_SHEET); }
  res.settings = readSettings();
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
  const v = SpreadsheetApp.openById(CRM_ID).getSheetByName('Довідник').getRange('A1:F40').getDisplayValues();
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
    if (who.nocost) v[21] = row && !d.isNew ? sh.getRange(row, 22).getValue() : '';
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
    [10, 11, 12, 22].forEach(function (c) { sh.getRange(row, c).setNumberFormat('$#,##0;($#,##0);"-"'); });
    SpreadsheetApp.flush();
    const back = sh.getRange(row, 1, 1, WIDTH).getValues()[0].map(fmt);
    return { row: row, v: back };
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
function saveTask(t, who) {
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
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
    return { row: row, v: sh.getRange(row, 1, 1, TASK_HEAD.length).getValues()[0].map(function (x) { return x instanceof Date ? Utilities.formatDate(x, TZ, 'dd.MM.yyyy') : x; }) };
  } finally { lock.releaseLock(); }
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
      return sh.getRange(i + 1, 1, 1, head.length).getDisplayValues()[0];
    }
  }
  throw new Error('Модель ' + it.id + ' не знайдено в радарі');
}
