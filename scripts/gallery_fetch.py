"""Завантаження галерей і фото покупців (запускає GitHub Actions, .github/workflows/gallery.yml).
Вхід: ops/imgjobs.enc — зашифрований (openssl aes-256-cbc, pbkdf2, ключ у секреті IMGKEY) JSON
  {"g": {"АРТ": [url, ...]}, "r": {"АРТ": [url, ...]}}
Посилання в репозиторій не потрапляють і в лог не пишуться: у лозі лише артикули й кількість фото.
Відсіює фото з китайським текстом (OCR), дублікати й довгі банери. Результат:
  catalog/img/g/АРТ/N.jpg (≤1000 px), assets/real/АРТ/N.jpg, catalog/img/АРТ.jpg (800 px, якщо головне фото чисте),
  ops/gallery.json — {АРТ: {"g": k, "rp": m, "main": 0/1}}."""
import json, os, io, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from PIL import Image, ImageOps
import pytesseract

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOBS = json.load(open(sys.argv[1], encoding='utf-8'))
MAXG, MAXR = 10, 8
CJK = re.compile(r'[一-鿿]')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'


def get(url):
    for i in range(3):
        try:
            rq = urllib.request.Request(url, headers={'User-Agent': UA, 'Referer': 'https://detail.1688.com/'})
            with urllib.request.urlopen(rq, timeout=40) as r:
                return r.read()
        except Exception:
            time.sleep(2 + 3 * i)
    return None


def ahash(im):
    g = im.convert('L').resize((16, 16))
    px = list(g.getdata()); m = sum(px) / len(px)
    return sum(1 << i for i, p in enumerate(px) if p > m)


BADCH = set('一二三丨十口')


def cjk_count(im):
    """Кількість упевнено розпізнаних ієрогліфів (обидві полярності: темний і світлий текст).
    Візерунки й лінії дають 0–4 хибних знаки, справжній напис — 10+."""
    g = ImageOps.autocontrast(im.convert('L'))
    r = 1200 / max(g.size); g = g.resize((int(g.width * r), int(g.height * r)))
    n = 0
    for x in (g, ImageOps.invert(g)):
        d = pytesseract.image_to_data(x, lang='chi_sim', config='--psm 11', output_type=pytesseract.Output.DICT)
        n += sum(1 for t, c in zip(d['text'], d['conf']) if float(c) >= 60 for ch in CJK.findall(t or '') if ch not in BADCH)
    return n


def check(blob):
    """-> (ok, reason, jpeg_1000, hash) ; рахується в окремому процесі (OCR)."""
    try:
        im = Image.open(io.BytesIO(blob)); im = ImageOps.exif_transpose(im).convert('RGB')
    except Exception:
        return False, 'bad', None, 0
    w, h = im.size
    if min(w, h) < 450: return False, 'small', None, 0
    if max(w, h) / min(w, h) > 1.6: return False, 'banner', None, 0
    if cjk_count(im) >= 6: return False, 'cn-text', None, 0
    im.thumbnail((1000, 1000), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, 'JPEG', quality=80, optimize=True, progressive=True)
    return True, 'ok', b.getvalue(), ahash(im)


def same(a, b): return bin(a ^ b).count('1') <= 12


def run(kind, jobs, outdir, cap):
    res = {}
    urls = [(a, i, u) for a, us in jobs.items() for i, u in enumerate(us)]
    with ThreadPoolExecutor(12) as tp:
        blobs = list(tp.map(lambda t: get(t[2]), urls))
    with ProcessPoolExecutor(max(2, os.cpu_count() or 2)) as pp:
        checks = list(pp.map(check, [b or b'' for b in blobs], chunksize=4))
    by = {}
    for (a, i, _), c in zip(urls, checks): by.setdefault(a, []).append((i, c))
    for a, lst in by.items():
        keep, hs = [], []
        main_ok = False
        for i, (ok, why, jpg, hh) in sorted(lst, key=lambda t: t[0]):
            if not ok or any(same(hh, x) for x in hs): continue
            if i == 0: main_ok = True
            hs.append(hh); keep.append(jpg)
            if len(keep) >= cap: break
        d = f'{R}/{outdir}/{a}'
        if keep:
            os.makedirs(d, exist_ok=True)
            for n, jpg in enumerate(keep, 1): open(f'{d}/{n}.jpg', 'wb').write(jpg)
            if kind == 'g' and main_ok:
                im = Image.open(io.BytesIO(keep[0])); im = ImageOps.pad(im, (800, 800), color=(255, 255, 255))
                im.save(f'{R}/catalog/img/{a}.jpg', 'JPEG', quality=82, optimize=True, progressive=True)
        res[a] = (len(keep), int(main_ok))
        print(f'{kind} {a}: {len(keep)} з {len(lst)}', flush=True)
    return res


man_p = f'{R}/ops/gallery.json'
man = json.load(open(man_p, encoding='utf-8')) if os.path.exists(man_p) else {}
for a, (k, mo) in run('g', JOBS.get('g', {}), 'catalog/img/g', MAXG).items():
    man.setdefault(a, {}).update({'g': k, 'main': mo})
for a, (k, _) in run('r', JOBS.get('r', {}), 'assets/real', MAXR).items():
    man.setdefault(a, {})['rp'] = k
os.makedirs(f'{R}/ops', exist_ok=True)
json.dump(man, open(man_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
print('models:', len(man))
