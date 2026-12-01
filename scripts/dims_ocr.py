"""Розміри з фото-описів (OCR). Вхід: розшифрований JSON {"k": {KEY: [url, ...]}}.
Вихід ops/dims.json — лише числа: {KEY: {"t": [[L,D,H],...], "d": [...], "h": [...]}} (без тексту, посилань і назв)."""
import json, re, sys, io, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import pytesseract
J = json.load(open(sys.argv[1]))['k']
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
TRI = re.compile(r'(?<![\d.])(\d{2,4}(?:\.\d)?)\s*[*xX×＊]\s*(\d{2,4}(?:\.\d)?)\s*[*xX×＊]\s*(\d{2,4}(?:\.\d)?)(?![\d.])\s*(mm|MM|cm|CM)?')
def get(u):
    for v in ([u.replace('://cbu01.alicdn.com/', '://img.alicdn.com/'), u] if 'cbu01' in u else [u]):
        try:
            rq = urllib.request.Request(v, headers={'User-Agent': UA, 'Referer': 'https://detail.1688.com/'})
            with urllib.request.urlopen(rq, timeout=20) as r: return r.read()
        except Exception: pass
    return None
def cm(v, u=''):
    v = float(v)
    return v / 10 if (u.lower() == 'mm' or v >= 600) else v
def ocr(b):
    try:
        im = Image.open(io.BytesIO(b)).convert('L')
        if im.width > 1000: im = im.resize((1000, int(im.height * 1000 / im.width)))
        if im.height > 4000: return ''
        return pytesseract.image_to_string(im, lang='chi_sim+eng', config='--psm 11')
    except Exception: return ''
def one(item):
    k, urls = item; t, dd, hh = [], [], []
    for u in urls:
        b = get(u)
        if not b: continue
        s = ocr(b).replace(' ', '')
        for m in TRI.finditer(s):
            a, b2, c = (cm(x, m.group(4) or '') for x in m.groups()[:3])
            if 50 <= a <= 600 and 40 <= b2 <= 300 and 20 <= c <= 200: t.append([round(a), round(b2), round(c)])
        for m in re.finditer(r'(?<!坐)深[:：]?(\d{2,4})', s): v = cm(m.group(1)); 40 <= v <= 300 and dd.append(round(v))
        for m in re.finditer(r'(?<!坐)(?<!扶手)(?<!脚)(?<!床头)高[:：]?(\d{2,4})', s): v = cm(m.group(1)); 20 <= v <= 200 and hh.append(round(v))
    print(k, len(t), len(dd), len(hh), flush=True)
    return k, {'t': t, 'd': dd, 'h': hh}
with ThreadPoolExecutor(6) as ex: R = dict(ex.map(one, J.items()))
json.dump(R, open('ops/dims.json', 'w'))
