"""Запасний шлях без конвеєра cats: додає/оновлює моделі з catalog/extra/*.json у catalog/data.json
(з тим самим округленням цін, що й build_site.py). Звичайний шлях — cats/build_site.py, який теж читає catalog/extra/."""
import json, glob, math, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def nice(v):
    if v is None: return None
    if v < 100: return int(math.ceil(v / 5) * 5)
    if v < 1000:
        h, r = divmod(int(math.ceil(v)), 100)
        for s in (0, 20, 50, 80):
            if r <= s: return h * 100 + s
        return (h + 1) * 100
    if v < 5000: return int(math.ceil(v / 50) * 50)
    return int(math.ceil(v / 100) * 100)
D = json.load(open(f'{R}/catalog/data.json', encoding='utf-8'))
idx = {d['a']: i for i, d in enumerate(D)}
n = 0
for f in sorted(glob.glob(f'{R}/catalog/extra/*.json')):
    for x in json.load(open(f, encoding='utf-8')):
        x['p'] = [[r[0], nice(r[1]), nice(r[2])] for r in x['p']]
        if x['a'] in idx: D[idx[x['a']]] = x
        else: idx[x['a']] = len(D); D.append(x)
        n += 1
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from apply_fix import apply as _fix
_fix(D)
# дублікати однієї моделі від різних фабрик — показуємо одну картку (catalog/hidden.json)
_HD = set(json.load(open(f'{R}/catalog/hidden.json'))) if os.path.exists(f'{R}/catalog/hidden.json') else set()
D = [x for x in D if x['a'] not in _HD]
for x in D:
    x['p'] = [[r[0], nice(r[1]), nice(r[2])] for r in x['p']]
from pricing import apply as _price          # нова формула ціни й приховування збиткових моделей
D, _hid = _price(D)
print('сховано (мала маржа або декор):', len(_hid))
from media import apply as _media          # галереї, фото покупців, характеристики
_media(D)
# ціни залізницею/морем для меблів, перераховані 30.11.2026 (catalog/prices.json: лише роздрібні ціни)
_PR = json.load(open(f'{R}/catalog/prices.json', encoding='utf-8')) if os.path.exists(f'{R}/catalog/prices.json') else {}
for x in D:
    q = _PR.get(x['a'])
    if q and [r[0] for r in q['p']] == [r[0] for r in x['p']]: x['p'] = q['p']; x['ps'] = q['ps']
json.dump(D, open(f'{R}/catalog/data.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('merged', n, 'total', len(D))
