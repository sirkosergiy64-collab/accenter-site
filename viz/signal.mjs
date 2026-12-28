/* Сигнал про публікацію сайту (28.12.2026). GitHub знає ключ бота, але не знає чату, чат знає лише Worker. Тож GitHub надсилає текст сюди
   з підписом HMAC(ключ бота, час + текст): без ключа чужий нічого в чат не напише, старий підпис за 10 хвилин не діє. */
export async function siteSignal(req, env, send, now = Date.now()) {
  const out = (status, b) => new Response(JSON.stringify(b), { status, headers: { 'Content-Type': 'application/json' } });
  let b; try { b = await req.json(); } catch (_) { return out(400, { error: 'bad' }); }
  const t = String(b.t || ''), text = String(b.text || '');
  if (!env.TG_TOKEN || !text || text.length > 3000 || !/^[0-9a-f]{64}$/.test(b.sig || '') || !(Math.abs(now - t * 1000) < 6e5)) return out(403, { error: 'sig' });
  const e = new TextEncoder(), key = await crypto.subtle.importKey('raw', e.encode(env.TG_TOKEN), { name: 'HMAC', hash: 'SHA-256' }, false, ['verify']);
  const sig = Uint8Array.from(b.sig.match(/../g), (x) => parseInt(x, 16));
  if (!await crypto.subtle.verify('HMAC', key, sig, e.encode(t + '\n' + text))) return out(403, { error: 'sig' });
  return await send(env, text) ? out(200, { ok: 1 }) : out(502, { error: 'tg' });
}
