#!/bin/bash
# Вивантажує готові картки з $OUT у R2 і комітить meta/прев'ю/головні фото. Викликається з photo_v2.py кожні 12 карток.
cd "$GITHUB_WORKSPACE" || exit 0
mkdir -p ops/pv2r2/meta ops/pv2r2/prev ops/pv2r2/main
n=0
for d in "$OUT"/*/; do
  [ -f "$d/meta.json" ] || continue
  a=$(basename "$d")
  ls "$d"/*.webp >/dev/null 2>&1 && aws s3 cp "$d" "s3://accenter-img/g/$a/" --recursive --exclude "*" --include "*.webp" --content-type image/webp --cache-control "public, max-age=31536000" --endpoint-url "https://$ACC.r2.cloudflarestorage.com" --only-show-errors
  cp "$d/meta.json" "ops/pv2r2/meta/$a.json"
  [ -f "$d/1.webp" ] && python3 -c "from PIL import Image;import sys;i=Image.open(sys.argv[1]).convert('RGB');i.thumbnail((800,800));i.save(sys.argv[2],quality=85)" "$d/1.webp" "ops/pv2r2/main/$a.jpg"
  [ -f "$PREV/$a.jpg" ] && mv "$PREV/$a.jpg" ops/pv2r2/prev/
  rm -rf "$d"; n=$((n+1))
done
[ $n -gt 0 ] || exit 0
git add ops/pv2r2 && git commit -q -m "Фото v2→R2: +$n карток (частина $SHARD)" || exit 0
for i in 1 2 3 4 5 6 7 8; do git pull -q --rebase origin main && git push -q origin main && break; sleep $((RANDOM % 20 + 5)); done
