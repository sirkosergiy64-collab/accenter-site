#!/bin/bash
# Відкат сайту: scripts/vidkat/vidkat.sh <коміт злиття PR №6>. Готує коміт у чистій копії main і нічого не надсилає: перевірити й зробити push.
# Сервер заявок НЕ відкочуємо: viz/ і його розгортання лишаються новими, бо mgr.yml розгортає viz/ з main сам, коли міняється ops/mgr.enc.
# Каталог теж сьогоднішній: ціни й моделі, які боти змінили після викладки, не повертаємо. Відкочуємо код сайту.
# Старому кошику додається koshyk.patch: розмір, вибраний на новому сайті, він просить вибрати ще раз, а не підставляє свій.
set -euo pipefail
M=$(git rev-parse --verify "$1^{commit}"); cd "$(git rev-parse --show-toplevel)"
[ -z "$(git status --porcelain)" ] || { echo "Копія не чиста"; exit 1; }
git revert -m 1 --no-commit "$M" || [ -n "$(git ls-files -u)" ]
git checkout HEAD -- viz .github/workflows/viz-worker.yml
git checkout HEAD -- catalog/data.json   # один рядок на весь каталог: частковий відкат дав би старі ціни або конфлікт
BAD=()
while IFS= read -r f; do
  case "$f" in
    catalog/index.html) BAD+=("$f");;
    catalog/*.json|ops/deep/*|*sitemap*.xml) git checkout HEAD -- "$f";;
    catalog/*/index.html|ru/catalog/*|stil/*|materialy/*)   # сторінки з каталогу: сьогоднішні
      git checkout HEAD -- "$f";;
    *) BAD+=("$f");;
  esac
done < <(git -c core.quotePath=false diff --name-only --diff-filter=U)
if [ ${#BAD[@]} -gt 0 ]; then
  echo "Відкат НЕ готовий, ці файли після викладки змінив ще хтось, їх треба звести руками:"; printf '  %s\n' "${BAD[@]}"
  echo "Повернути копію як була: git reset --hard HEAD"; exit 1
fi
# «Показати ще» на старому сайті нема: прибираємо виклик і зі сторінок, які боти зробили після викладки
{ git grep -lz 'assets/pager\.js' -- '*.html' || true; } | xargs -0r sed -i '/assets\/pager\.js/d'; git add -u
git show "$M:scripts/vidkat/koshyk.patch" | git apply --index
git commit -qm "Відкат сайту до стану перед $(git rev-parse --short "$M"), сервер заявок і каталог лишаються новими"
git show --stat --oneline HEAD | tail -1
