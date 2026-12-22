"""Кандидати фото для доповнення галерей (запускає .github/workflows/photoadd.yml).
Вхід: розшифрований JSON {"АРТ": [url, ...]} (посилання в репозиторій і лог не потрапляють).
Відсіює: малі (<450 px), банери (сторони > 1.6), фото з китайським текстом або водяними знаками (OCR),
дублікати між собою й з наявною галереєю catalog/img/g/АРТ/*.jpg.
Вихід: ops/raw/cand/АРТ/N.jpg (≤1000 px) — лише для перегляду; у картки їх переносять вручну, потім ops/raw прибирають."""
import json, os, io, re, sys, glob, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from PIL import Image, ImageOps
import pytesseract

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOBS = json.load(open(sys.argv[1], encoding='utf-8'))
CAP = 16
CJK = re.compile(r'[一-鿿]')
BADCH = set('一二三丨十口')
WM = re.compile(r'1688|\.com|www\.|taobao|tmall|alibaba|alicdn', re.I)
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'


def get(url):
    alts = [url.replace('://cbu01.alicdn.com/', '://img.alicdn.com/'), url] if '://cbu01.alicdn.com/' in url else [url]
    for _ in range(2):
        for u in alts:
            try:
                rq = urllib.request.Request(u, headers={'User-Agent': UA, 'Referer': 'https://detail.1688.com/'})
                with urllib.request.urlopen(rq, timeout=15) as r:
                    b = r.read()
                if len(b) > 1000:
                    return b
            except Exception:
                pass
        time.sleep(2)
    return None


def ahash(im):
    g = im.convert('L').resize((16, 16))
    px = list(g.getdata()); m = sum(px) / len(px)
    return sum(1 << i for i, p in enumerate(px) if p > m)


def same(a, b):
    return bin(a ^ b).count('1') <= 12


def cjk_count(im):
    g = ImageOps.autocontrast(im.convert('L'))
    r = 1200 / max(g.size); g = g.resize((int(g.width * r), int(g.height * r)))
    n = 0
    for x in (g, ImageOps.invert(g)):
        d = pytesseract.image_to_data(x, lang='chi_sim', config='--psm 11', output_type=pytesseract.Output.DICT)
        n += sum(1 for t, c in zip(d['text'], d['conf']) if float(c) >= 60 for ch in CJK.findall(t or '') if ch not in BADCH)
    return n


def check(blob):
    try:
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(blob))).convert('RGB')
    except Exception:
        return None
    w, h = im.size
    if min(w, h) < 450 or max(w, h) / min(w, h) > 1.6:
        return None
    if cjk_count(im) >= 6:
        return None
    g = ImageOps.autocontrast(im.convert('L')); r = 1200 / max(g.size); g = g.resize((int(g.width * r), int(g.height * r)))
    if WM.search(pytesseract.image_to_string(g, lang='eng', config='--psm 11').replace(' ', '')):
        return None
    im.thumbnail((1000, 1000), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, 'JPEG', quality=82, optimize=True)
    return b.getvalue(), ahash(im)


urls = [(a, u) for a, us in JOBS.items() for u in us]
with ThreadPoolExecutor(16) as tp:
    blobs = list(tp.map(lambda t: get(t[1]), urls))
print('завантажено', sum(1 for b in blobs if b), 'з', len(urls), flush=True)
with ProcessPoolExecutor(max(2, os.cpu_count() or 2)) as pp:
    res = list(pp.map(check, [b or b'' for b in blobs], chunksize=4))
by = {}
for (a, _), r in zip(urls, res):
    by.setdefault(a, []).append(r)
tot = 0
for a, lst in by.items():
    hs = [ahash(Image.open(p)) for p in glob.glob(f'{R}/catalog/img/g/{a}/*.jpg')]
    d = f'{R}/ops/raw/cand/{a}'; n = 0
    for r in lst:
        if not r or any(same(r[1], x) for x in hs):
            continue
        hs.append(r[1]); n += 1
        os.makedirs(d, exist_ok=True); open(f'{d}/{n}.jpg', 'wb').write(r[0])
        if n >= CAP:
            break
    tot += n
    print(a, n, flush=True)
print('кандидатів', tot)
