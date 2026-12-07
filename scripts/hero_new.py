"""Новинки для головної (Сергій 07.12: заставка динамічна, щодня — новинки).
Без ШІ й без грошей: беремо найновіші моделі каталогу (поле nw) з хорошими фото, щодня інший набір → assets/hero/new.json.
Заставка показує ШІ-сцену, а потім по черзі новинки з назвою й ціною."""
import json, os, random, datetime
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = json.load(open('catalog/data.json', encoding='utf-8'))
HID = set(json.load(open('catalog/hidden.json'))) if os.path.exists('catalog/hidden.json') else set()
G = json.load(open('ops/gallery.json')) if os.path.exists('ops/gallery.json') else {}
def price(d):
    p = [r[1] for r in d.get('p', []) if r[1]]
    return min(p) if p else None
ok = [d for d in D if d.get('nw') and d['a'] not in HID and price(d) and os.path.exists(f'catalog/img/{d["a"]}.jpg')
      and (d.get('g') or G.get(d['a'], {}).get('g') or 0) >= 3 and d['c'] not in ('Декор',)]
ok.sort(key=lambda d: d['nw'], reverse=True)
today = datetime.date.today()
newest = [d for d in ok if d['nw'] == ok[0]['nw']][:3] if ok else []
pool = [d for d in ok[:120] if d not in newest]
rnd = random.Random(today.toordinal())
# щодня різні категорії: не більше двох з однієї
rnd.shuffle(pool); pick = list(newest); seen = {}
for d in newest: seen[d['c']] = seen.get(d['c'], 0) + 1
for d in pool:
    if len(pick) >= 8: break
    if seen.get(d['c'], 0) >= 2: continue
    pick.append(d); seen[d['c']] = seen.get(d['c'], 0) + 1
out = {'d': today.isoformat(), 'items': [{'a': d['a'], 'n': d['n'], 'c': d['c'], 'p': price(d), 'v': d.get('iv', '')} for d in pick]}
os.makedirs('assets/hero', exist_ok=True)
json.dump(out, open('assets/hero/new.json', 'w'), ensure_ascii=False)
print('hero new', len(pick), [d['a'] for d in pick])
