#!/bin/bash
# Відкат сайту: scripts/vidkat/vidkat.sh <коміт злиття PR №6>. Готує коміт у чистій копії main і нічого не надсилає: перевірити й зробити push.
# Сервер заявок НЕ відкочуємо: viz/ і його розгортання лишаються новими, бо mgr.yml розгортає viz/ з main сам, коли міняється ops/mgr.enc.
# Старому кошику додається koshyk.patch: розмір, вибраний на новому сайті, він просить вибрати ще раз, а не підставляє свій.
set -euo pipefail
M=$(git rev-parse --verify "$1^{commit}"); cd "$(git rev-parse --show-toplevel)"
[ -z "$(git status --porcelain)" ] || { echo "Копія не чиста"; exit 1; }
git revert -m 1 --no-commit "$M"
git checkout "$M" -- viz .github/workflows/viz-worker.yml
git show "$M:scripts/vidkat/koshyk.patch" | git apply --index
git commit -qm "Відкат сайту до стану перед $(git rev-parse --short "$M"), сервер заявок лишається новим"
git show --stat --oneline HEAD | tail -1
