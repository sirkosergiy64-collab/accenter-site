"""Відбір фото опису з таблицями розмірів (для ручного читання). Вхід: {"k": {KEY: [url,...]}}.
Вихід: ops/raw/DM/KEY_N.jpg (до 3 найімовірніших фото на модель, ширина ≤1000)."""
import json, re, sys, io, os, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import pytesseract
J = json.load(open(sys.argv[1]))['k']
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
os.makedirs('ops/raw/DM', exist_ok=True)
def get(u):
    for v in ([u.replace('://cbu01.alicdn.com/', '://img.alicdn.com/'), u] if 'cbu01' in u else [u]):
        try:
            rq = urllib.request.Request(v, headers={'User-Agent': UA, 'Referer': 'https://detail.1688.com/'})
            with urllib.request.urlopen(rq, timeout=20) as r: return r.read()
        except Exception: pass
def score(im):
    g = im.convert('L')
    if g.width > 1000: g = g.resize((1000, int(g.height * 1000 / g.width)))
    try: s = pytesseract.image_to_string(g, lang='chi_sim+eng', config='--psm 11')
    except Exception: return 0
    nums = [int(x) for x in re.findall(r'(?<!\d)(\d{2,4})(?!\d)', s)]
    n = sum(1 for x in nums if 40 <= x <= 400 or 400 < x <= 4000 and x % 10 == 0)
    kw = len(re.findall(r'尺寸|规格|长|宽|高|深|cm|CM|mm|MM|坐高|座深', s))
    return n + 2 * kw
def one(item):
    k, urls = item; sc = []
    for i, u in enumerate(urls):
        b = get(u)
        if not b: continue
        try: im = Image.open(io.BytesIO(b)).convert('RGB')
        except Exception: continue
        if im.height > 2.6 * im.width:   # довгі банери — нарізати на шматки
            parts = [im.crop((0, y, im.width, min(im.height, y + int(im.width * 1.3)))) for y in range(0, im.height, int(im.width * 1.2))]
        else: parts = [im]
        for j, p in enumerate(parts): sc.append((score(p), i, j, p))
    sc.sort(key=lambda x: -x[0]); n = 0
    for s, i, j, p in sc[:3]:
        if s < 4: break
        p.thumbnail((1000, 1400)); n += 1; p.save(f'ops/raw/DM/{k}_{n}.jpg', quality=82)
    print(k, n, [x[0] for x in sc[:3]], flush=True)
with ThreadPoolExecutor(6) as ex: list(ex.map(one, J.items()))
