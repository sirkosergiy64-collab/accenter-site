/**
 * Accenter — внутрішній офіс: сервер над Google-таблицями (Google Apps Script).
 *
 * Що робить: сторінка accenter.agency/office/ надсилає сюди запити, а цей скрипт
 * читає й записує таблиці «Accenter CRM» і «Accenter: база постачальників і артикулів»
 * від імені власника. Вхід — ті самі коди команди, що й на /panel/
 * (перевіряються на сервері Accenter, ролі: власник, менеджер, агент).
 *
 * Хто що бачить:
 *   власник  — усе;
 *   менеджер — CRM і собівартість, без постачальників;
 *   агент    — постачальники й собівартість, без клієнтів.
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

function doGet() { return out({ ok: true, app: 'Accenter office', v: 1 }); }

function doPost(e) {
  let q = {};
  try { q = JSON.parse(e.postData.contents); } catch (x) { return out({ error: 'bad' }); }
  const who = auth(q.code);
  if (who === 'limit') return out({ error: 'limit' });
  if (!who) return out({ error: 'code' });
  try {
    if (q.action === 'boot') return out(boot(who));
    if (q.action === 'saveDeal') {
      if (who.role === 'agent') return out({ error: 'role' });
      return out({ ok: true, deal: saveDeal(q.deal || {}, who) });
    }
    if (q.action === 'saveSupplier') {
      if (who.role === 'mgr') return out({ error: 'role' });
      return out({ ok: true, supplier: saveSupplier(q.supplier || {}) });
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
    if (j.role) who = { role: j.role, n: j.n || '' };
  }
  if (who) cache.put(key, JSON.stringify(who), 900);
  else cache.put('fails', String(fails + 1), 900);
  return who;
}

/* ---------- читання ---------- */
function boot(who) {
  const res = { who: who, now: Utilities.formatDate(new Date(), TZ, 'dd.MM.yyyy HH:mm') };
  if (who.role !== 'agent') { res.deals = readDeals(); res.ref = readRef(); }
  if (who.role !== 'mgr') { res.suppliers = readTable(BASE_ID, 'Постачальники'); res.articles = readTable(BASE_ID, 'Артикули Accenter'); }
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
