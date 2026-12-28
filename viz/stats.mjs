// Статистика сайту в офісі (28.12.2026). Щодня о 05:30 Zapier питає Google Analytics і надсилає відповідь сюди: POST /stats-ga4/<ключ>.
// У коді лише sha256 ключа, сам ключ живе тільки в Zapier. Зведення лежить у KV 'stats' (бачить лише власник), час оновлення — в 'stats:meta'.
const KEY_SHA = '76117cac64d8737ac9ada84e7cf3b0f61fa03f1dc781c7a4de3d81d8ecd05630';
const MAX = 3000000, STALE_H = 26, FROM = '2026-11-27';

const CITY = { Lviv: 'Львів', Kyiv: 'Київ', Odesa: 'Одеса', Dnipro: 'Дніпро', Kharkiv: 'Харків', Zaporizhzhia: 'Запоріжжя', 'Ivano-Frankivsk': 'Івано-Франківськ', Khmelnytskyi: 'Хмельницький', Vinnytsia: 'Вінниця', Zhytomyr: 'Житомир', Lutsk: 'Луцьк', Poltava: 'Полтава', Lozova: 'Лозова', Mykolaiv: 'Миколаїв', Rivne: 'Рівне', Cherkasy: 'Черкаси', Chernivtsi: 'Чернівці', Ternopil: 'Тернопіль', Uzhhorod: 'Ужгород', Slavsko: 'Славсько', Vasylkiv: 'Васильків', 'Bila Tserkva': 'Біла Церква', Bohuslav: 'Богуслав', Busk: 'Буськ', Drohobych: 'Дрогобич', Dubno: 'Дубно', Kalush: 'Калуш', Khust: 'Хуст', "Kovel'": 'Ковель', 'Kryvyi Rih': 'Кривий Ріг', "Mariupol'": 'Маріуполь', Novoiavorivsk: 'Новояворівськ', 'Novyi Rozdil': 'Новий Розділ', Sambir: 'Самбір', Stebnyk: 'Стебник', Stryi: 'Стрий', "Boryspil'": 'Бориспіль', Brovary: 'Бровари', Irpin: 'Ірпінь', Kherson: 'Херсон', Kremenchuk: 'Кременчук', Sumy: 'Суми', Chernihiv: 'Чернігів', Kropyvnytskyi: 'Кропивницький', "Kam'yanets'-Podil's'kyi": 'Кам’янець-Подільський', Truskavets: 'Трускавець', Mukacheve: 'Мукачево', Zhovkva: 'Жовква', Zolochiv: 'Золочів', Horodok: 'Городок', Vyshhorod: 'Вишгород', '(not set)': 'місто не визначено' };
const DEV = { mobile: 'Телефон', desktop: 'Комп’ютер', tablet: 'Планшет', 'smart tv': 'Телевізор' };
const CAT = { komody: 'Комоди', bufety: 'Буфети', konsoli: 'Консолі', 'miaki-mebli': 'Дивани та ліжка', dyvany: 'Дивани', kutovi: 'Кутові дивани', lizhka: 'Ліжка', svitylnyky: 'Світильники', lyustry: 'Люстри', torshery: 'Торшери', krisla: 'Крісла', 'zhurnalni-stoly': 'Журнальні столи', 'obidni-stoly': 'Обідні столи', 'tv-tumby': 'ТВ-тумби', santekhnika: 'Сантехніка', 'prystavni-stolyky': 'Приставні столики', 'shafy-vitryny': 'Шафи й вітрини', kartyny: 'Картини', dekor: 'Декор', 'tualetni-stolyky': 'Туалетні столики', terasa: 'Меблі для тераси', 'vohon-i-hryl': 'Вогонь і гриль', 'perholy-altanky': 'Перголи й альтанки', kylymy: 'Килими' };
const AI = [[/chatgpt|openai/, 'ChatGPT'], [/gemini|bard/, 'Gemini'], [/grok|x\.ai/, 'Grok'], [/perplexity/, 'Perplexity'], [/copilot/, 'Copilot'], [/deepseek/, 'DeepSeek']];

const aiName = (s) => { const r = AI.find((x) => x[0].test(s)); return r ? r[1] : ''; };
function srcName(s, m) {
  s = String(s).toLowerCase(); m = String(m).toLowerCase();
  if (s === '(direct)') return 'Напряму';
  if (s.startsWith('(')) return 'Не визначено';
  if (s === 'google' && /cpc|ppc|paid/.test(m)) return 'Google реклама';
  if (s === 'google') return 'Google пошук';
  if (/threads/.test(s) || s === 'ig_text_post_permalink') return 'Threads';
  if (/^ig$|instagram/.test(s)) return 'Instagram';
  if (/telegram|^t\.me$/.test(s)) return 'Telegram';
  if (/facebook|^fb$/.test(s)) return 'Facebook';
  if (/pinterest/.test(s)) return 'Pinterest';
  if (/^bing/.test(s)) return 'Bing';
  return aiName(s) || s;
}
function catName(p) {
  const a = String(p).split('/').filter(Boolean).slice(1);
  if (!a.length || a[0] === 'm') return '';
  const n = CAT[a[a.length - 1]] || CAT[a[0]] || '';
  return a[0] === 'terasa' && a[1] ? CAT.terasa : n;
}
const day = (s) => s.replace(/^(\d{4})(\d\d)(\d\d)$/, '$1-$2-$3');
const add = (o, d, k, n) => { if (!k || !n) return; o[d] = o[d] || {}; o[d][k] = (o[d][k] || 0) + n; };
const list = (o) => Object.entries(o || {}).sort((a, b) => b[1] - a[1]);

/* Відповідь GA4 batchRunReports → попереднє зведення з оновленими днями й унікальними за періоди. */
export function mergeStats(prev, batch, now) {
  const S = prev && Array.isArray(prev.daily) ? prev : { v: 3, daily: [] };
  S.uq = S.uq || {};
  const T = {}, D = {}, SR = {}, A = {}, C = {}, K = {}; let uq = 0;
  for (const r of batch.reports || []) {
    const dim = (r.dimensionHeaders || []).map((x) => x.name), met = (r.metricHeaders || []).map((x) => x.name);
    for (const w of r.rows || []) {
      const d = {}, m = {};
      dim.forEach((n, i) => { d[n] = w.dimensionValues[i].value; }); met.forEach((n, i) => { m[n] = +w.metricValues[i].value || 0; });
      if (d.dateRange) { if (/^[wmya]:\d{4}-\d\d-\d\d$/.test(d.dateRange)) { S.uq[d.dateRange] = m.totalUsers; uq++; } continue; }
      if (!/^\d{8}$/.test(d.date || '')) continue;
      const k = day(d.date);
      if ('deviceCategory' in d) {
        const t = T[k] = T[k] || { u: 0, s: 0, v: 0, e: 0, n: 0 };
        t.u += m.totalUsers; t.s += m.sessions; t.v += m.screenPageViews; t.e += m.engagedSessions; t.n += m.newUsers;
        add(D, k, DEV[d.deviceCategory] || d.deviceCategory, m.totalUsers);
      } else if ('sessionSource' in d) {
        add(SR, k, srcName(d.sessionSource, d.sessionMedium), m.sessions); add(A, k, aiName(d.sessionSource.toLowerCase()), m.sessions);
      } else if ('city' in d) add(C, k, CITY[d.city] || d.city, m.totalUsers);
      else if ('pagePath' in d) add(K, k, catName(d.pagePath), m.totalUsers);
    }
  }
  const days = Object.keys(T);
  if (!days.length && !uq) return null;
  if (days.length) {
    const M = Object.fromEntries(S.daily.map((x) => [x.d, x]));
    for (const k of days) M[k] = { d: k, ...T[k], dev: list(D[k]), src: list(SR[k]), ai: list(A[k]), city: list(C[k]), cat: list(K[k]) };
    S.daily = Object.keys(M).sort().map((k) => M[k]);
    S.ts = now.toISOString();
    S.upd = new Intl.DateTimeFormat('uk-UA', { timeZone: 'Europe/Kyiv', day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' }).format(now);
  }
  S.from = FROM.split('-').reverse().join('.');
  return S;
}

const out = (b, status = 200) => new Response(JSON.stringify(b), { status, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store', 'Access-Control-Allow-Origin': '*' } });

/* Приймає завершений запуск Zapier (data.results[0].body) або саму відповідь GA4. GET із тим самим ключем: коротка звірка збереженого. */
function unwrap(j) {
  for (let i = 0; i < 8 && j && typeof j === 'object'; i++) {
    if (Array.isArray(j.reports)) return j;
    j = Array.isArray(j) ? j[0] : j.data ?? j.results ?? j.response ?? j.body ?? j.content;
    if (typeof j === 'string') { try { j = JSON.parse(j); } catch (_) { return null; } }
  }
  return null;
}
export async function statsIngest(req, env, key, sha) {
  if ((await sha(key)) !== KEY_SHA) return out({ error: 'key' }, 403);
  if (req.method === 'GET') {
    const S = await env.VIZ.get('stats', 'json') || {};
    return out({ v: S.v || 1, upd: S.upd, ts: S.ts, uq: S.uq, tail: (S.daily || []).slice(-5).map(({ d, u, s, v }) => ({ d, u, s, v })), err: await env.VIZ.get('stats:err', 'json') });
  }
  const raw = await req.text();
  if (raw.length > MAX) return out({ error: 'size' }, 413);
  let j = null; try { j = unwrap(JSON.parse(raw)); } catch (_) { /* нижче */ }
  if (!j) {   // Google чи Zapier відповіли помилкою: старі дані лишаються, причину видно за ключем
    await env.VIZ.put('stats:err', JSON.stringify({ t: new Date().toISOString(), raw: raw.slice(0, 400) }));
    return out({ error: 'shape' }, 400);
  }
  const old = await env.VIZ.get('stats', 'json');
  if (old && !Array.isArray(old.daily)) await env.VIZ.put('stats:old', JSON.stringify(old));   // зріз старого конвеєра (14.12) лишаємо про запас
  const S = mergeStats(old, j, new Date());
  if (!S) return out({ error: 'empty' }, 422);
  await env.VIZ.put('stats', JSON.stringify(S));
  await env.VIZ.put('stats:meta', JSON.stringify({ ts: S.ts || null, last: S.daily.length ? S.daily[S.daily.length - 1].d : null }));
  return out({ ok: 1, days: S.daily.length });
}

/* Без входу: лише дата останнього оновлення, жодної цифри. */
export async function statsHealth(env) {
  const m = await env.VIZ.get('stats:meta', 'json');
  if (!m || !m.ts) return out({ ok: false, updated: null });
  const h = (Date.now() - Date.parse(m.ts)) / 36e5;
  return out({ ok: h <= STALE_H, updated: m.ts, hours: Math.round(h * 10) / 10, last_day: m.last });
}
