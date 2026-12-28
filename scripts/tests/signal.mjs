/* Сигнал про зупинку публікації: справжній .github/scripts/publish_signal.sh, підставний gh і справжній код Worker на localhost. Назовні нічого. */
import fs from 'node:fs'; import http from 'node:http'; import os from 'node:os'; import { spawn } from 'node:child_process';
import { ROOT, backend, checker } from './env.mjs';
const ok = checker('сигнал'), b = await backend(), D = fs.mkdtempSync(os.tmpdir() + '/sig-'); b.env.TG_TOKEN = 'test-key';
fs.writeFileSync(D + '/gh', `#!/bin/bash
case "$2" in list) cat ${D}/open 2>/dev/null;; create) echo 7 > ${D}/open; printf '%s' "$*" > ${D}/body;; close) rm -f ${D}/open;; esac\n`, { mode: 0o755 });
const srv = http.createServer((q, s) => { let d = ''; q.on('data', (x) => d += x); q.on('end', async () => { const r = await b.call('/site-signal', { body: d, headers: { Origin: '' } }); s.writeHead(r.status); s.end(await r.text()); }); });
await new Promise((y) => srv.listen(0, '127.0.0.1', y));
const url = `http://127.0.0.1:${srv.address().port}/site-signal`;
const run = (arg, env = {}) => new Promise((y) => { let o = ''; const p = spawn('bash', [ROOT + '.github/scripts/publish_signal.sh', arg], { cwd: ROOT, env: { PATH: D + ':' + process.env.PATH, REPO: 'x/y', RUN_URL: 'https://run', TG_TOKEN: 'test-key', SIGNAL_URL: url, no_proxy: '127.0.0.1', ...env } }); p.stdout.on('data', (x) => o += x); p.stderr.on('data', (x) => o += x); p.on('close', (c) => y([c, o])); });
fs.writeFileSync('/tmp/google.log', 'Google: курс\n::error::Ціни розходяться (1), публікацію зупинено: SB-02008: на сторінці $1950, у каталозі $1900\n');
await run('ok'); ok('усе працює: тиша', !b.tgSent.length);
let r = await run('fail'); ok('публікація зупинилась: одне повідомлення з моделлю і ціною та завдання на GitHub', b.tgSent.length === 1 && /SB-02008.*\$1950/.test(b.tgSent[0]) && /SB-02008/.test(fs.readFileSync(D + '/body', 'utf8')), [r, b.tgSent]);
await run('fail'); await run('fail'); ok('наступні зупинки не засипають чат', b.tgSent.length === 1);
await run('ok'); ok('публікація ожила: одне повідомлення, завдання закрите', b.tgSent.length === 2 && /знову працює/.test(b.tgSent[1]) && !fs.existsSync(D + '/open'), b.tgSent);
r = await run('fail', { TG_TOKEN: 'wrong' }); ok('чужий ключ: у чат нічого, завдання на GitHub усе одно є, видно попередження', b.tgSent.length === 2 && fs.existsSync(D + '/open') && /::warning::/.test(r[1]), r);
srv.close(); fs.rmSync(D, { recursive: true }); fs.rmSync('/tmp/google.log');
process.exit(ok.end() ? 1 : 0);
