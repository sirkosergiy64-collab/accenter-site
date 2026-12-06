"""Gemini як «очі»: для кожної картки з ops/pv2r2/meta бере нові фото з R2 і головне фото з сайту,
питає модель про кожне фото (той самий товар? текст/логотип? обрізок? інтер'єр? якість) → ops/pv2r2/gem/АРТ.json.
Без 1688-посилань. Зупиняється на денному ліміті (429) — наступний запуск продовжить."""
import json, os, glob, base64, io, time, urllib.request, urllib.error, sys
from PIL import Image
K = os.environ['K'].strip(); M = os.environ.get('GEM_MODEL', 'gemini-3.5-flash-lite')
R2 = 'https://pub-f0b7a707678b4368b5401dcab3609e1b.r2.dev/g/'
SITE = 'https://accenter.agency/catalog/img/'
LIM = int(os.environ.get('LIMIT', '230')); GAP = float(os.environ.get('GAP', '7'))
D = {d['a']: d for d in json.load(open('catalog/data.json', encoding='utf-8'))}
os.makedirs('ops/pv2r2/gem', exist_ok=True)

def img(url, side=640):
    try:
        b = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30).read()
        im = Image.open(io.BytesIO(b)).convert('RGB'); im.thumbnail((side, side))
        o = io.BytesIO(); im.save(o, 'JPEG', quality=80); return base64.b64encode(o.getvalue()).decode()
    except Exception: return None

PROMPT = """You check product photos for a furniture shop catalog.
Product: {cat} — {name}. Image 0 is the current reference photo of THIS product (it may be imperfect).
Images 1..{n} are candidate gallery photos. For EACH candidate return JSON fields:
"i" (index), "same" (true if it shows this same product model — another color/size of the same model is OK; another product, other furniture as the main subject, or a different model = false),
"text" (true if ANY printed text overlay, Chinese characters, brand/shop name, slogan, price, watermark or logo is visible; text that is part of a dimension drawing counts as false only if it is just numbers with cm/mm; a poster or book in the room decor is false),
"fragment" (true if it is an awkward crop: product cut off badly, a sliver, mostly wall/floor/decor, a strip of a collage, rotated or distorted),
"scene" (true if the whole product is shown in a real interior/terrace),
"quality" (1-5: sharpness, light, attractiveness for a premium shop).
Return ONLY a JSON array, no prose."""

done = 0
arts = sorted(os.path.basename(f)[:-5] for f in glob.glob('ops/pv2r2/meta/*.json'))
for a in arts:
    if done >= LIM: break
    if os.path.exists(f'ops/pv2r2/gem/{a}.json') or a not in D: continue
    meta = json.load(open(f'ops/pv2r2/meta/{a}.json'))
    if not meta: json.dump([], open(f'ops/pv2r2/gem/{a}.json', 'w')); continue
    ref = img(SITE + urllib.request.quote(a) + '.jpg', 512)
    cands = [(m[0], img(f'{R2}{urllib.request.quote(a)}/{m[0]}.webp')) for m in meta]
    parts = [{'text': PROMPT.format(cat=D[a]['c'], name=D[a]['n'], n=len(cands))}]
    if ref: parts += [{'text': 'Image 0:'}, {'inline_data': {'mime_type': 'image/jpeg', 'data': ref}}]
    for k, (n, b) in enumerate(cands, 1):
        if b: parts += [{'text': f'Image {k} (file {n}):'}, {'inline_data': {'mime_type': 'image/jpeg', 'data': b}}]
    body = json.dumps({'contents': [{'parts': parts}], 'generationConfig': {'temperature': 0, 'responseMimeType': 'application/json'}}).encode()
    rq = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{M}:generateContent', body,
                                {'Content-Type': 'application/json', 'x-goog-api-key': K})
    for t in range(4):
        try:
            r = json.load(urllib.request.urlopen(rq, timeout=120)); break
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:300]
            if e.code == 429 and ('PerDay' in msg or 'per day' in msg.lower() or 'quota' in msg.lower()): print('daily limit', a); sys.exit(0)
            print('http', e.code, msg[:160]); time.sleep(30 * (t + 1)); r = None
        except Exception as e: print('err', e); time.sleep(10); r = None
    if not r: continue
    try:
        txt = r['candidates'][0]['content']['parts'][0]['text']; res = json.loads(txt)
        for x in res: x['file'] = cands[x['i'] - 1][0] if 1 <= x['i'] <= len(cands) else None
    except Exception as e:
        print('parse', a, e); continue
    ok = [x for x in res if x.get('file') and x.get('same') and not x.get('text') and not x.get('fragment') and x.get('quality', 0) >= 3]
    ok.sort(key=lambda x: (not x.get('scene'), -x.get('quality', 0)))
    keep = [x['file'] for x in ok]
    if keep:   # головне фото 800 px — найкраща сцена
        try:
            b = urllib.request.urlopen(f'{R2}{urllib.request.quote(a)}/{keep[0]}.webp', timeout=30).read()
            im = Image.open(io.BytesIO(b)).convert('RGB'); im.thumbnail((800, 800)); os.makedirs('ops/pv2r2/main', exist_ok=True)
            im.save(f'ops/pv2r2/main/{a}.jpg', quality=85)
        except Exception as e: print('main', a, e)
    json.dump({'res': res, 'keep': keep}, open(f'ops/pv2r2/gem/{a}.json', 'w')); done += 1
    print(a, len(keep), '/', len(res), flush=True)
    time.sleep(GAP)
print('done', done)
