"""Вивантаження фото опису для ручного заповнення карток (запускає .github/workflows/descdump.yml).
Вхід: розшифрований JSON {"arts": {"АРТ": [url, ...]}, "txt": 1 — лише текст}.
Вихід: каталог out/АРТ/NN.jpg (ширина ≤900 px, довгі зрізи — частинами) + out/ocr.json {АРТ: {NN: текст}}.
Каталог потім шифрується для одержувача — у репозиторій і лог нічого відкритого не потрапляє."""
import json, os, io, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from PIL import Image, ImageOps
import pytesseract

CFG = json.load(open(sys.argv[1], encoding='utf-8'))
JOBS = CFG['arts']
TXT = bool(CFG.get('txt'))  # лише текст, без вивантаження фото
TXTA = set(CFG.get('txtarts') or [])  # лише текст для цих артикулів
W = int(CFG.get('w') or 900)
OUT = sys.argv[2]
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'


def get(url):
    alts = [url.replace('://cbu01.alicdn.com/', '://img.alicdn.com/'), url] if '://cbu01.alicdn.com/' in url else [url]
    for _ in range(2):
        for u in alts:
            try:
                rq = urllib.request.Request(u, headers={'User-Agent': UA, 'Referer': 'https://detail.1688.com/'})
                with urllib.request.urlopen(rq, timeout=20) as r:
                    b = r.read()
                if len(b) > 1000:
                    return b
            except Exception:
                pass
        time.sleep(2)
    return None


def work(t):
    a, i, blob = t
    if not blob:
        return a, i, [], ''
    try:
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(blob))).convert('RGB')
    except Exception:
        return a, i, [], ''
    if im.width < 200:
        return a, i, [], ''
    if im.width > W:
        im = im.resize((W, int(im.height * W / im.width)), Image.LANCZOS)
    parts = []
    for y in range(0, 0 if TXT or a in TXTA else im.height, 1400 if W <= 900 else 2400):
        p = im.crop((0, y, im.width, min(im.height, y + (1400 if W <= 900 else 2400))))
        if p.height < 60:
            continue
        b = io.BytesIO(); p.save(b, 'JPEG', quality=80, optimize=True); parts.append(b.getvalue())
    try:
        txt = pytesseract.image_to_string(im, lang='chi_sim+eng', config='--psm 6')
    except Exception:
        txt = ''
    return a, i, parts, txt


items = [(a, i, u) for a, us in JOBS.items() for i, u in enumerate(us, 1)]
with ThreadPoolExecutor(16) as tp:
    blobs = list(tp.map(lambda t: get(t[2]), items))
print('завантажено', sum(1 for b in blobs if b), 'з', len(items), flush=True)
with ProcessPoolExecutor(max(2, os.cpu_count() or 2)) as pp:
    res = list(pp.map(work, [(a, i, b) for (a, i, _), b in zip(items, blobs)], chunksize=2))
ocr = {}
for a, i, parts, txt in res:
    os.makedirs(f'{OUT}/{a}', exist_ok=True)
    for k, p in enumerate(parts):
        open(f'{OUT}/{a}/{i:02d}{chr(97 + k)}.jpg', 'wb').write(p)
    ocr.setdefault(a, {})[f'{i:02d}'] = txt
json.dump(ocr, open(f'{OUT}/ocr.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print({a: len(v) for a, v in ocr.items()})
