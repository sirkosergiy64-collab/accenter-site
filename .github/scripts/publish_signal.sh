#!/bin/bash
# Сигнал про публікацію сайту. fail: сайт не опублікувався, пишемо в Телеграм і відкриваємо завдання на GitHub;
# поки воно відкрите, наступні зупинки мовчать (боти публікують по кілька разів на день). ok: публікація знову йде, закриваємо й пишемо про це.
# Текст у Телеграм надсилає Worker (viz/signal.mjs): у GitHub є лише ключ бота, чату нема. Репозиторій відкритий: у тексті лише артикули й ціни з сайту.
set -u
T="Публікація сайту зупинилась"
N=$(gh issue list -R "$REPO" --state open --limit 100 --json number,title -q "[.[]|select(.title==\"$T\")][0].number // empty") || N=""
tg() {
  TEXT="$1" python3 - <<'P' || echo "::warning::Телеграм не прийняв сигнал про публікацію"
import hashlib, hmac, json, os, time, urllib.request
k, t, x = os.environ.get('TG_TOKEN', ''), str(int(time.time())), os.environ['TEXT']
if not k: raise SystemExit('нема ключа бота в секретах GitHub')
sig = hmac.new(k.encode(), (t + '\n' + x).encode(), hashlib.sha256).hexdigest()
url = os.environ.get('SIGNAL_URL') or open('ops/viz_url.txt').read().strip() + '/site-signal'
r = urllib.request.Request(url, json.dumps({'t': t, 'text': x, 'sig': sig}).encode(), {'Content-Type': 'application/json', 'User-Agent': 'accenter-publish'})
print('Телеграм:', urllib.request.urlopen(r, timeout=20).status)
P
}
case "$1" in
  fail)
    [ -n "$N" ] && { echo "Про цю зупинку вже сказано: завдання №$N"; exit 0; }
    WHY=$(grep -h '^::error::' /tmp/google.log 2>/dev/null | head -1); WHY=${WHY#::error::}; [ -n "$WHY" ] || WHY="Причина в журналі запуску."
    M="$WHY

На сайті лишається попередня версія, нові ціни й моделі не виходять. Журнал: $RUN_URL"
    gh issue create -R "$REPO" --title "$T" --body "$M" || echo "::warning::завдання не створено"
    tg "$T. $M";;
  ok)
    [ -n "$N" ] || exit 0
    gh issue close "$N" -R "$REPO" --comment "Публікація знову йде: $RUN_URL"
    tg "Публікація сайту знову працює.";;
esac
