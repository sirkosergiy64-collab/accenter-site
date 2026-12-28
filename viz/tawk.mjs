/* Перше повідомлення чату tawk.to → бот «Заявки» (28.12.2026). Вмикається секретом TAWK_SECRET (ключ вебхука з tawk.to);
   без нього відповідаємо 503 і нічого не надсилаємо. Telegram не прийняв — віддаємо помилку, і tawk.to сам повторює до 12 годин. */
const line = (v, n) => String(v || '').replace(/[\u0000-\u001f<>]/g, ' ').trim().slice(0, n);
const no = (s) => new Response(null, { status: s });

async function signed(secret, raw, hex) {   // X-Tawk-Signature = HMAC-SHA1 тіла запиту, hex
  if (!/^[0-9a-f]{40}$/i.test(hex || '')) return false;
  const e = new TextEncoder(), k = await crypto.subtle.importKey('raw', e.encode(secret), { name: 'HMAC', hash: 'SHA-1' }, false, ['verify']);
  return crypto.subtle.verify('HMAC', k, Uint8Array.from(hex.match(/../g), (x) => parseInt(x, 16)), e.encode(raw));
}
export async function tawkChat(req, env, send, time) {
  if (!env.TAWK_SECRET) return no(503);
  const raw = await req.text();
  if (raw.length > 20000 || !await signed(env.TAWK_SECRET, raw, req.headers.get('X-Tawk-Signature'))) return no(403);
  let b; try { b = JSON.parse(raw); } catch (_) { return no(400); }
  const m = b.message || {}, v = b.visitor || {};
  if (b.event !== 'chat:start' || !m.sender || m.sender.type !== 'visitor') return no(204);
  const key = 'tw:' + line(b.chatId, 60);   // повтор тієї самої події не дає другого повідомлення
  if (await env.VIZ.get(key)) return no(204);
  const text = ['💬 Новий чат на сайті · ' + time(b.time || Date.now()), [line(v.name, 60), line(v.city, 40)].filter(Boolean).join(', '), line(m.text, 600) || '(файл)',
    v.email && '✉️ ' + line(v.email, 120), 'Відповісти: застосунок tawk.to'].filter(Boolean).join('\n');
  if (!await send(text)) return no(502);
  try { await env.VIZ.put(key, '1', { expirationTtl: 2 * 86400 }); } catch (_) {}
  return no(204);
}
