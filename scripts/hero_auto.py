"""Нова сцена для головної раз на 2 дні (workflow hero-auto.yml).
Випадкові моделі каталогу → ШІ-інтер'єр → пошук місць моделей → assets/hero/scene.jpg, scene-800.jpg, scene.json.
Якщо результат поганий (мало знайдених моделей, помилка) — лишається попередня сцена."""
import base64, io, json, os, random, sys, datetime, urllib.request
from PIL import Image
sys.path.insert(0, 'scripts')
from hero_scene import post, image_of, U

D = json.load(open('catalog/data.json', encoding='utf-8'))
HID = set(json.load(open('catalog/hidden.json', encoding='utf-8'))) if os.path.exists('catalog/hidden.json') else set()
OLD = {}
try: OLD = json.load(open('assets/hero/scene.json', encoding='utf-8'))
except Exception: pass
recent = set(OLD.get('recent', []))

def pool(c, sc=None, exc=()):
    r = [d for d in D if d['c'] == c and (sc is None or d.get('sc') in (sc if isinstance(sc, (list, tuple, set)) else [sc]))
         and d['a'] not in HID and d['p'] and d['p'][0][1] and (d.get('g') or 0) >= 3 and not d.get('nf') and d.get('sc') not in exc]
    fresh = [d for d in r if d['a'] not in recent]
    return fresh or r

# (тип для ШІ, категорія, підкатегорія)
SCENES = [
    ('living',  [('Диван', "М'які меблі", 'dyvany'), ('Журнальний стіл', 'Журнальні столи', None), ('Крісло', 'Крісла', 'dlia-vidpochynku'),
                 ('Приставний столик', 'Приставні столики', None), ('Торшер', 'Світильники', 'torshery'), ('Картина', 'Картини', None)]),
    ('bedroom', [('Ліжко', "М'які меблі", 'lizhka'), ('Люстра', 'Світильники', 'lyustry'), ('Туалетний столик', 'Туалетні столики', None),
                 ('Настільна лампа', 'Світильники', ['nastilni', 'nichnyky']), ('Картина', 'Картини', None), ('Крісло', 'Крісла', 'dlia-vidpochynku')]),
    ('living',  [('Кутовий диван', "М'які меблі", 'kutovi'), ('Журнальний стіл', 'Журнальні столи', None), ('ТВ-тумба', 'ТВ-тумби', None),
                 ('Торшер', 'Світильники', 'torshery'), ('Картина', 'Картини', None), ('Приставний столик', 'Приставні столики', None)]),
    ('dining',  [('Обідній стіл', 'Обідні столи', None), ('Люстра', 'Світильники', 'lyustry'), ('Буфет', 'Буфети', None),
                 ('Картина', 'Картини', None), ('Арт-об’єкт', 'Арт-об’єкти', None), ('Бра', 'Світильники', 'bra')]),
]
# Корпусні меблі: комоди, шафи, консолі, буфети — чергуються з іншими сценами
CAB = [
    ('living',  [('Комод', 'Комоди', None), ('Шафа-вітрина', 'Шафи й вітрини', None), ('Крісло', 'Крісла', 'dlia-vidpochynku'),
                 ('Настільна лампа', 'Світильники', ['nastilni', 'nichnyky']), ('Картина', 'Картини', None), ('Арт-об’єкт', 'Арт-об’єкти', None)]),
    ('living',  [('Консоль', 'Консолі', None), ('Буфет', 'Буфети', None), ('Торшер', 'Світильники', 'torshery'),
                 ('Картина', 'Картини', None), ('Арт-об’єкт', 'Арт-об’єкти', None), ('Крісло', 'Крісла', 'dlia-vidpochynku')]),
]
SCENES = [x for pair in zip(SCENES, CAB + CAB) for x in pair]
STYLES = ['living', 'classic', 'scandi', 'dark']
n = int(datetime.date.today().strftime('%j')) // 2 + int(os.environ.get('HERO_SHIFT', '0'))
if os.environ.get('HERO_KIND'): n = int(os.environ['HERO_KIND'])
kind, plan = SCENES[n % len(SCENES)]
style = 'bedroom' if kind == 'bedroom' else ('classic' if kind == 'dining' and n % 2 else STYLES[n % len(STYLES)])
if kind == 'dining' and style == 'living': style = 'scandi'

def size_hint(d):
    lab = d['p'][0][0] if d['p'] else ''
    return lab.split('·')[0].strip()[:40]

def pick():
    out = []
    for typ, c, sc in plan:
        p = pool(c, sc)
        if p: d = random.choice(p); out.append({'a': d['a'], 'n': d['n'], 'c': typ, 's': size_hint(d)})
    return out

def spot(item, box):
    y0, x0, y1, x1 = [v / 10 for v in box]
    if not (0 <= x0 < x1 <= 100 and 0 <= y0 < y1 <= 100): return None
    area = (x1 - x0) * (y1 - y0)
    if area < 0.4 or area > 6000: return None
    x = (x0 + x1) / 2
    y = y0 + (y1 - y0) * (0.22 if item['c'] in ('Торшер', 'Настільна лампа') else 0.78 if item['c'] == 'Люстра' else 0.42)
    return [round(min(94, max(6, x)), 1), round(min(92, max(8, y)), 1)]

def spread(pts):
    for _ in range(20):
        moved = False
        for i in range(len(pts)):
            for j in range(i):
                dx, dy = pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]
                if dx * dx + dy * dy < 49: pts[i][1] = min(92, pts[i][1] + 5); moved = True
        if not moved: break
    return pts

best = None
for attempt in range(2):
    items = pick()
    if len(items) < 5: continue
    j = post(U, {'items': items, 'style': style})
    raw = image_of(j) if j else None
    if not raw: continue
    im = Image.open(io.BytesIO(raw)).convert('RGB')
    if im.width < 800: continue
    sm = im.copy(); sm.thumbnail((640, 640)); b = io.BytesIO(); sm.save(b, 'JPEG', quality=80)
    loc = post(U + '/locate', {'img': 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode(),
                               'items': [{'n': x['n'], 'c': x['c']} for x in items]}, 120) or {}
    spots = []
    for bx in loc.get('boxes', []):
        i = bx.get('i', 0) - 1
        if 0 <= i < len(items) and bx.get('box'):
            s = spot(items[i], bx['box'])
            if s and items[i]['a'] not in [x['a'] for x in spots]: spots.append({'a': items[i]['a'], 'xy': s})
    print('attempt', attempt, kind, style, len(items), 'found', len(spots))
    if len(spots) >= 4 and (not best or len(spots) > len(best[1])): best = (im, spots, items)
    if best and len(best[1]) >= 5: break

if not best: print('Сцену не оновлено — лишається попередня'); sys.exit(0)
im, spots, items = best
pts = spread([s['xy'] for s in spots])
BY = {d['a']: d for d in D}
def lowp(d):
    pr = [r[1] for r in d.get('p', []) if r[1]]
    sv = [x[0] for x in (d.get('ps') or []) if x and x[0]]
    if not pr: return None, 0
    return (min(sv), 1) if sv and min(sv) < min(pr) else (min(pr), 0)
W, H = im.size
if W > 1200: im = im.resize((1200, round(H * 1200 / W)), Image.LANCZOS); W, H = im.size
im.save('assets/hero/scene.jpg', quality=86, optimize=True, progressive=True)
s8 = im.resize((800, round(H * 800 / W)), Image.LANCZOS); s8.save('assets/hero/scene-800.jpg', quality=84, optimize=True, progressive=True)
v = datetime.datetime.utcnow().strftime('%Y%m%d%H%M')
names = {'Диван': 'диван', 'Кутовий диван': 'кутовий диван', 'Ліжко': 'ліжко', 'Обідній стіл': 'обідній стіл'}
hs = []
for s, (x, y) in zip(spots, pts):
    d = BY[s['a']]; pv, sea = lowp(d)
    hs.append({'a': s['a'], 'n': d['n'], 'p': pv, 's': sea, 'x': x, 'y': y})
room = {'bedroom': 'Спальня', 'dining': 'Їдальня'}.get(kind, 'Вітальня')
json.dump({'v': v, 'w': W, 'h': H, 'alt': f'{room} з моделей каталогу Accenter: ' + ', '.join(d['n'] for d in (BY[s['a']] for s in spots)),
           'hs': hs, 'recent': [s['a'] for s in spots] + list(recent)[:24]},
          open('assets/hero/scene.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('OK', v, kind, style, [h['a'] for h in hs])
