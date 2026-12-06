"""Застосовує перевірку Gemini (ops/pv2r2/gem) до галерей: нові фото з R2 замінюють старі,
лише якщо гарних ≥4 і не менше, ніж було. Головне фото — найкраща сцена (ops/pv2r2/main)."""
import json, glob, os, shutil
G = json.load(open('ops/gallery.json', encoding='utf-8'))
try: AP = json.load(open('ops/r2_applied.json', encoding='utf-8'))
except Exception: AP = {}
n = 0
for f in sorted(glob.glob('ops/pv2r2/gem/*.json')):
    a = os.path.basename(f)[:-5]; j = json.load(open(f))
    keep = j.get('keep') if isinstance(j, dict) else None
    if not keep: continue
    old = len(glob.glob(f'catalog/img/g/{a}/*.jpg')) or (G.get(a, {}).get('g', 0) if not G.get(a, {}).get('r2') else 0)
    if AP.get(a) == keep: continue
    if len(keep) < 4 or len(keep) < old: continue
    e = G.get(a, {}); e.update({'g': len(keep), 'r2': 1, 'gi': keep, 'main': 1}); G[a] = e
    if os.path.exists(f'ops/pv2r2/main/{a}.jpg') and os.path.exists(f'catalog/img/{a}.jpg'): shutil.copy(f'ops/pv2r2/main/{a}.jpg', f'catalog/img/{a}.jpg')
    AP[a] = keep; n += 1
json.dump(G, open('ops/gallery.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
json.dump(AP, open('ops/r2_applied.json', 'w', encoding='utf-8'))
print('applied', n, 'total r2', len(AP))
