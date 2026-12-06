"""Gemini розмічає картки за головним фото: стиль(і) і кольори з фіксованих списків (scripts/styles.py).
Пакет — 8 карток на запит. Результат: ops/tags.json {арт: {st:[...], cl:[...]}}. Продовжує з місця зупинки."""
import json, os, io, base64, time, sys, urllib.request, urllib.error
from PIL import Image
sys.path.insert(0, 'scripts'); from styles import STYLES, COLORS
K = os.environ['K'].strip(); M = os.environ.get('GEM_MODEL', 'gemini-3.5-flash-lite')
LIM = int(os.environ.get('LIMIT', '200')); B = 8
D = [d for d in json.load(open('catalog/data.json', encoding='utf-8'))]
os.makedirs('ops', exist_ok=True)
try: T = json.load(open('ops/tags.json', encoding='utf-8'))
except Exception: T = {}
todo = [d for d in D if d['a'] not in T]
SL = '\n'.join(f'- {n}: {tip}' for n, _, _, tip, _ in STYLES)
CL = ', '.join(c[0] for c in COLORS)
P = f"""You are an interior designer tagging furniture for a Ukrainian shop. For each product photo give:
"st": 1-3 interior styles it fits best, ONLY from this list (Ukrainian names exactly):
{SL}
"cl": 1-3 main colors of the PRODUCT itself (not the room), ONLY from: {CL}
Answer ONLY a JSON array: [{{"a":"<article>","st":[...],"cl":[...]}}, ...] in the same order."""

def img(a):
    try:
        b = urllib.request.urlopen(urllib.request.Request(f'https://accenter.agency/catalog/img/{urllib.request.quote(a)}.jpg', headers={'User-Agent': 'Mozilla/5.0'}), timeout=30).read()
        im = Image.open(io.BytesIO(b)).convert('RGB'); im.thumbnail((384, 384)); o = io.BytesIO(); im.save(o, 'JPEG', quality=80)
        return base64.b64encode(o.getvalue()).decode()
    except Exception: return None

n = 0
for k in range(0, len(todo), B):
    if n >= LIM: break
    batch = todo[k:k + B]; parts = [{'text': P}]
    for d in batch:
        b = img(d['a'])
        parts.append({'text': f'Article {d["a"]} — {d["c"]}: {d["n"]}'})
        if b: parts.append({'inline_data': {'mime_type': 'image/jpeg', 'data': b}})
    body = json.dumps({'contents': [{'parts': parts}], 'generationConfig': {'temperature': 0, 'responseMimeType': 'application/json'}}).encode()
    rq = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{M}:generateContent', body, {'Content-Type': 'application/json', 'x-goog-api-key': K})
    r = None
    for t in range(4):
        try: r = json.load(urllib.request.urlopen(rq, timeout=120)); break
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:400]; print('http', e.code, msg[:200], flush=True)
            if e.code == 429 and ('day' in msg.lower() or 'quota' in msg.lower()): r = 'STOP'; break
            if e.code in (400, 403, 404): r = 'STOP'; break
            time.sleep(30 * (t + 1))
        except Exception as e: print('err', e); time.sleep(10)
    if r == 'STOP': break
    if not r: continue
    try:
        res = json.loads(r['candidates'][0]['content']['parts'][0]['text'])
        for x in res:
            if x.get('a') in {d['a'] for d in batch}: T[x['a']] = {'st': x.get('st', [])[:3], 'cl': x.get('cl', [])[:3]}
    except Exception as e: print('parse', e); continue
    n += 1; print(k + B, 'tagged', len(T), flush=True)
    json.dump(T, open('ops/tags.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    time.sleep(float(os.environ.get('GAP', '5')))
print('done', n, 'requests;', len(T), 'tagged')
