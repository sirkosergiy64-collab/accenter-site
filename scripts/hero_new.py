"""Новинки для головної (Сергій 07.12: заставка динамічна, щодня — новинки).
Сергій 11.12: на головну лише найкращі моделі й найкращі фото — без сірих смуг, без пікселів, модель цілком,
без написів і водяних знаків фабрик, на телефоні й комп'ютері.
Як: для кожної свіжої моделі Gemini один раз дивиться головне фото й кілька фото галереї (написи/логотипи, модель
цілком, колаж чи розмиті поля, якість 1–5, де саме модель на фото). Беремо найкраще фото, вирізаємо кадр 4:3 так,
щоб модель була цілком, а розмиті поля — поза кадром, і кладемо в assets/hero/n/АРТ.jpg (потім Real-ESRGAN до 1200 px).
Вердикти — в ops/hero_qc.json, щоб не питати двічі. Без вердикту модель на головну не потрапляє."""
import sys, json, os, glob, base64, io, time, random, datetime, urllib.request, urllib.error, hashlib
import numpy as np
from PIL import Image
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if sys.argv[1:] == ['--final']:   # після покращення якості: версія файлу в адресі, щоб браузер не тримав старе фото
    j = json.load(open('assets/hero/new.json'))
    for x in j['items']:
        f = x['h'].split('?')[0].lstrip('/')
        x['h'] = '/' + f + '?v=' + hashlib.md5(open(f, 'rb').read()).hexdigest()[:8]
    json.dump(j, open('assets/hero/new.json', 'w'), ensure_ascii=False); print('final', len(j['items'])); sys.exit()
D = json.load(open('catalog/data.json', encoding='utf-8'))
HID = set(json.load(open('catalog/hidden.json'))) if os.path.exists('catalog/hidden.json') else set()
G = json.load(open('ops/gallery.json')) if os.path.exists('ops/gallery.json') else {}
QC_F = 'ops/hero_qc.json'
QC = json.load(open(QC_F)) if os.path.exists(QC_F) else {}
K = os.environ.get('K', '').strip(); M = os.environ.get('GEM_MODEL', 'gemini-3.5-flash-lite')
LIM = int(os.environ.get('LIMIT', '40')); GAP = float(os.environ.get('GAP', '6'))
OUT = 'assets/hero/n'; os.makedirs(OUT, exist_ok=True)
MINW = 450          # мінімальна ширина вирізаного кадру в пікселях оригіналу (далі ×4 нейромережею)

def price(d):
    p = [r[1] for r in d.get('p', []) if r[1]]
    return min(p) if p else None

def energy(im):
    g = np.asarray(im.convert('L'), dtype=np.float32); lap = np.zeros_like(g)
    lap[1:-1, 1:-1] = np.abs(g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:])
    return lap

def content_box(im):
    """Справжній знімок без розмитих/порожніх полів, які фабрики додають до квадрата."""
    lap = energy(im)
    def edge(v):
        k = 9; s = np.convolve(v, np.ones(k) / k, mode='same'); n = len(v)
        thr = max(1.5, 0.3 * float(np.median(s[n // 3:2 * n // 3])))
        a = 0
        while a < n // 3 and s[a] < thr: a += 1
        b = n - 1
        while b > 2 * n // 3 and s[b] < thr: b -= 1
        return a, b + 1
    x0, x1 = edge(lap.mean(0)); y0, y1 = edge(lap.mean(1))
    pad = 6
    if x0 > 0: x0 += pad
    if y0 > 0: y0 += pad
    if x1 < im.width: x1 -= pad
    if y1 < im.height: y1 -= pad
    return x0, y0, x1, y1

def crop43(im, bb):
    """Найбільший кадр 4:3 у межах справжнього знімка, в який модель (bb у 0..1000) входить цілком з запасом."""
    W, H = im.size; x0, y0, x1, y1 = content_box(im)
    ym, xm, yM, xM = [v / 1000 for v in bb]
    px0, px1, py0, py1 = xm * W, xM * W, ym * H, yM * H
    mx, my = 0.03 * W, 0.03 * H
    px0, px1, py0, py1 = px0 - mx, px1 + mx, py0 - my, py1 + my
    bw, bh = x1 - x0, y1 - y0
    w = min(bw, bh * 4 / 3); h = w * 3 / 4
    if px1 - px0 > w or py1 - py0 > h: return None, 'модель не входить у кадр 4:3'
    if w < MINW: return None, f'замало пікселів ({int(w)})'
    cx = min(max((px0 + px1) / 2 - w / 2, x0), x1 - w)
    cy = min(max((py0 + py1) / 2 - h / 2, y0), y1 - h)
    if px0 < cx - 1 or px1 > cx + w + 1 or py0 < cy - 1 or py1 > cy + h + 1:
        return None, 'модель обрізається полями'
    return im.crop((int(cx), int(cy), int(cx + w), int(cy + h))), None

def b64(path, side=768):
    im = Image.open(path).convert('RGB'); im.thumbnail((side, side))
    o = io.BytesIO(); im.save(o, 'JPEG', quality=85); return base64.b64encode(o.getvalue()).decode()

PROMPT = """You are a strict photo editor choosing images for the homepage banner of a premium furniture shop.
Product: {cat} — {name}. You get {n} photos (Image 0..{last}). For EACH photo return a JSON object:
"i" (index),
"same" (true if the main subject is this same product model),
"text" (true if ANY watermark, logo, shop/brand name, URL, Chinese or other characters, price, sticker or text overlay is visible ANYWHERE, even small, faint, semi-transparent or in a corner; dimension drawings are true too),
"collage" (true if it is a collage/split image, has blurred, mirrored or blank padding bars or borders, a frame, or is a close-up of a detail),
"whole" (true only if the ENTIRE product is visible and not cut by the image edges — all legs, top, sides, canopy, pole, base),
"quality" (1-5: 5 = sharp, well lit, beautiful styled interior or terrace scene worthy of a luxury magazine; 3 = ok catalog shot; 1 = blurry, dark, pixelated, distorted or ugly),
"box" ([ymin, xmin, ymax, xmax] of the whole product in 0..1000 coordinates, including every part of it).
Be strict: when unsure about text or a watermark, answer true. Return ONLY a JSON array."""

def ask(d, files):
    parts = [{'text': PROMPT.format(cat=d['c'], name=d['n'], n=len(files), last=len(files) - 1)}]
    for k, f in enumerate(files):
        parts += [{'text': f'Image {k}:'}, {'inline_data': {'mime_type': 'image/jpeg', 'data': b64(f)}}]
    body = json.dumps({'contents': [{'parts': parts}], 'generationConfig': {'temperature': 0, 'responseMimeType': 'application/json'}}).encode()
    rq = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{M}:generateContent', body,
                                {'Content-Type': 'application/json', 'x-goog-api-key': K})
    for t in range(3):
        try:
            r = json.load(urllib.request.urlopen(rq, timeout=120))
            return json.loads(r['candidates'][0]['content']['parts'][0]['text'])
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:300]; print('http', e.code, msg[:160])
            if e.code == 429 and ('day' in msg.lower() or 'quota' in msg.lower()): return 'limit'
            time.sleep(20 * (t + 1))
        except Exception as e:
            print('err', d['a'], e); time.sleep(10)
    return None

def check(d):
    a = d['a']; main = f'catalog/img/{a}.jpg'
    gal = sorted(glob.glob(f'catalog/img/g/{a}/*.jpg'), key=lambda f: int(os.path.basename(f)[:-4]) if os.path.basename(f)[:-4].isdigit() else 99)[:5]
    files = [main] + [f for f in gal if f != main]
    res = ask(d, files)
    if res in (None, 'limit'): return res
    best = None; why = []
    for x in sorted(res, key=lambda x: -x.get('quality', 0)):
        i = x.get('i')
        if not isinstance(i, int) or not 0 <= i < len(files): continue
        f = files[i]; tag = os.path.relpath(f, 'catalog/img')
        if not x.get('same'): why.append(f'{tag}: інший товар'); continue
        if x.get('text'): why.append(f'{tag}: напис/знак'); continue
        if x.get('collage'): why.append(f'{tag}: колаж/поля/деталь'); continue
        if not x.get('whole'): why.append(f'{tag}: модель не цілком'); continue
        if x.get('quality', 0) < 4: why.append(f'{tag}: якість {x.get("quality")}'); continue
        bb = x.get('box')
        if not (isinstance(bb, list) and len(bb) == 4): why.append(f'{tag}: без рамки'); continue
        im = Image.open(f).convert('RGB'); c, err = crop43(im, bb)
        if c is None: why.append(f'{tag}: {err}'); continue
        best = (f, c, x); break
    rec = {'v': d.get('iv', ''), 't': datetime.date.today().isoformat(), 'ok': bool(best), 'why': why[:6]}
    if best:
        f, c, x = best
        c.thumbnail((1200, 900), Image.LANCZOS)
        out = f'{OUT}/{a}.jpg'; c.save(out, quality=90, optimize=True, progressive=True)
        rec.update(src=os.path.relpath(f, 'catalog/img'), q=x.get('quality'), w=c.width,
                   h=hashlib.md5(open(out, 'rb').read()).hexdigest()[:8])
    return rec

# кандидати: свіжі моделі з ціною, не приховані, не декор
cand = [d for d in D if d.get('nw') and d['a'] not in HID and price(d) and os.path.exists(f'catalog/img/{d["a"]}.jpg')
        and (d.get('g') or G.get(d['a'], {}).get('g') or 0) >= 3 and d['c'] not in ('Декор',)]
cand.sort(key=lambda d: d['nw'], reverse=True); cand = cand[:150]
asked = 0
for d in cand:
    q = QC.get(d['a'])
    if q and q.get('v') == d.get('iv', '') and (not q.get('ok') or os.path.exists(f'{OUT}/{d["a"]}.jpg')): continue
    if not K or asked >= LIM: break
    r = check(d)
    if r == 'limit': print('daily limit'); break
    if r is None: continue
    QC[d['a']] = r; asked += 1
    print(d['a'], 'OK' if r['ok'] else 'ні', r.get('src', ''), '|', '; '.join(r['why'][:3]), flush=True)
    time.sleep(GAP)
json.dump(QC, open(QC_F, 'w'), ensure_ascii=False, indent=0)

ok = [d for d in cand if QC.get(d['a'], {}).get('ok') and QC[d['a']].get('v') == d.get('iv', '') and os.path.exists(f'{OUT}/{d["a"]}.jpg')]
today = datetime.date.today()
newest = [d for d in ok if d['nw'] == ok[0]['nw']][:3] if ok else []
pool = [d for d in ok if d not in newest]
rnd = random.Random(today.toordinal()); rnd.shuffle(pool)
pick = list(newest); seen = {}
for d in newest: seen[d['c']] = seen.get(d['c'], 0) + 1
for d in pool:   # щодня різні категорії: не більше двох з однієї
    if len(pick) >= 8: break
    if seen.get(d['c'], 0) >= 2: continue
    pick.append(d); seen[d['c']] = seen.get(d['c'], 0) + 1
out = {'d': today.isoformat(), 'items': [{'a': d['a'], 'n': d['n'], 'c': d['c'], 'p': price(d), 'v': d.get('iv', ''),
                                          'h': f'/{OUT}/{d["a"]}.jpg'} for d in pick]}
json.dump(out, open('assets/hero/new.json', 'w'), ensure_ascii=False)
small = [f'{OUT}/{d["a"]}.jpg' for d in pick if QC[d['a']].get('w', 0) < 1100 and not QC[d['a']].get('up')]
open('/tmp/hero_up.json', 'w').write(json.dumps({'globs': small, 'min': 1100}))
for d in pick:
    if f'{OUT}/{d["a"]}.jpg' in small: QC[d['a']]['up'] = 1
json.dump(QC, open(QC_F, 'w'), ensure_ascii=False, indent=0)
print('hero new', len(pick), [d['a'] for d in pick], 'на покращення:', len(small))
