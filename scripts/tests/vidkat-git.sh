#!/bin/bash
# Порядок відкату в тимчасовому репозиторії: старий сайт → злиття PR №6 → боти міняють ціни → scripts/vidkat/vidkat.sh.
# Запуск: scripts/tests/vidkat-git.sh <папка старого сайту> <порожня папка>. У ній лишається відкочений сайт для scripts/tests/vidkat.mjs
set -euo pipefail
cd "$(dirname "$0")/../.."; NEW=$PWD; OLD=$(cd "$1" && pwd); mkdir -p "$2"; T=$(cd "$2" && pwd)
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
put() { (cd "$1"; shopt -s nullglob; cp -r --parents assets/*.js assets/*.mjs viz ops/viz_url.txt index.html catalog/*.json catalog/index.html catalog/komody/index.html catalog/m/{SB-01001,CT-01001,SF-01010} .github/workflows/viz-worker.yml "$T"); }
ok() { if eval "$2"; then echo "OK   [відкат, git] $1"; else echo "ПОМИЛКА [відкат, git] $1"; exit 1; fi; }
git init -q -b main "$T"; G="git -C $T"
put "$OLD"; cp "$NEW/catalog/rates.json" "$T/catalog/"   # курс щодня міняє бот, а не PR: після відкату він сьогоднішній
$G add -A; $G commit -qm old
$G checkout -q -b pr; put "$NEW"; cp -r --parents scripts/vidkat "$T"; $G add -A; $G commit -qm pr
$G checkout -q main; $G merge -q --no-ff -m merge pr; M=$($G rev-parse HEAD)
# боти: нова ціна в data.json і на картці, яку міняв і PR; рядок категорії поруч із новим скриптом
python3 - "$T" <<'P'
import json, re, sys
T = sys.argv[1]; p = T + '/catalog/data.json'; D = json.load(open(p))
for d in D:
    if d['a'] in ('CT-01001', 'SF-01010'): d['p'] = [[r[0], r[1] + 30, r[2] + 30, *r[3:]] for r in d['p']]
json.dump(D, open(p, 'w'), ensure_ascii=False, separators=(',', ':'))
def sub(f, a, b): s = open(T + f).read(); n = re.sub(a, b, s); assert n != s, f; open(T + f, 'w').write(n)
sub('/catalog/m/SF-01010/index.html', r'(<(?:div class="kv"|section class="spec")[^\n]*)', r'\1<!--бот-->')
sub('/catalog/komody/index.html', r'(assets/(?:fav|chat)\.js\?v=)\d+', r'\g<1>99')
P
$G commit -qam bot; B=$($G rev-parse HEAD)
$G revert -m 1 --no-commit "$M" >/dev/null 2>&1 && C=0 || C=$($G diff --name-only --diff-filter=U | wc -l); $G reset -q --hard "$B"
ok "звичайний git revert тут справді спотикається ($C файли)" '[ "$C" -ge 3 ]'
(cd "$T" && bash scripts/vidkat/vidkat.sh "$M")
ok "копія чиста, конфліктів нема" '[ -z "$($G status --porcelain)" ] && ! $G grep -q "^<<<<<<<"'
ok "каталог сьогоднішній" '$G diff --quiet $B HEAD -- catalog/data.json catalog/m/SF-01010'
ok "сервер заявок новий" '$G diff --quiet $B HEAD -- viz .github/workflows/viz-worker.yml'
ok "сторінка категорії сьогоднішня й без «Показати ще»" 'grep -q "chat.js?v=99" $T/catalog/komody/index.html && ! grep -q pager.js $T/catalog/komody/index.html'
ok "код сайту старий, з правкою кошика" '$G diff --quiet $M^1 HEAD -- index.html assets ":!assets/fav.js" && grep -q "Після відкату на цей сайт" $T/catalog/index.html'
# файл, який скрипт сам не зведе: зупинка з назвою, без коміту
H=$($G rev-parse HEAD); $G checkout -q -b x "$B"; sed -i 's/<title>[^<]*/<title>Інше/; s/\(name="description" content="\)[^"]*/\1Інше/' "$T/index.html"; $G commit -qam x; X=$($G rev-parse HEAD)
if (cd "$T" && bash scripts/vidkat/vidkat.sh "$M") > "$T/.git/out" 2>&1; then C=0; else C=1; fi
ok "чужа правка головної: зупинка й назва файлу, коміту нема" '[ $C = 1 ] && grep -q "^  index.html" $T/.git/out && [ "$($G rev-parse HEAD)" = $X ]'
$G reset -q --hard "$X"; $G checkout -q --detach "$H"
