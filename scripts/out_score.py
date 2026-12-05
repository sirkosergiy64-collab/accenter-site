"""Оцінка фото для нових карток (тераса / мангали / перголи). Запускає .github/workflows/outscore.yml.
Вхід: розшифрований JSON {ключ: [url, ...]} (посилання не пишуться ні в лог, ні в результат).
Вихід: ops/outscore.json {ключ: {"i": [[n, w, h, t, b, mid, p0..p7, hash], ...]}} — n = номер фото в списку."""
import json, os, io, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import pytesseract, torch, open_clip
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOBS = json.load(open(sys.argv[1], encoding='utf-8'))
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
CJK = re.compile(r'[一-鿿]|[A-Za-z]{4,}')
def get(url):
    for u in ([url.replace('://cbu01.alicdn.com/', '://img.alicdn.com/'), url] if '://cbu01.alicdn.com/' in url else [url]):
        for _ in range(2):
            try:
                rq = urllib.request.Request(u, headers={'User-Agent': UA, 'Referer': 'https://detail.1688.com/'})
                with urllib.request.urlopen(rq, timeout=25) as r: b = r.read()
                if len(b) > 1000: return b
            except Exception: time.sleep(1)
    return None
def ocr(im):
    w = 800; h = int(im.height * w / im.width); s = im.convert('L').resize((w, h))
    d = pytesseract.image_to_data(s, lang='chi_sim+eng', config='--psm 11', output_type=pytesseract.Output.DICT)
    bx = []
    for t, c, top, hh in zip(d['text'], d['conf'], d['top'], d['height']):
        try: c = float(c)
        except Exception: continue
        if c >= 45 and CJK.search(t or '') and hh >= 5: bx.append((top / h, (top + hh) / h))
    if not bx: return 0, 0, 0
    if all(y1 <= 0.3 for _, y1 in bx): return int(max(y1 for _, y1 in bx) * 100) + 3, 0, 0
    if all(y0 >= 0.7 for y0, _ in bx): return 0, int((1 - min(y0 for y0, _ in bx)) * 100) + 3, 0
    return 0, 0, len(bx)
def ahash(im):
    g = im.convert('L').resize((9, 8)); p = list(g.getdata())
    return ''.join('1' if p[r * 9 + c] > p[r * 9 + c + 1] else '0' for r in range(8) for c in range(8))
model, _, prep = open_clip.create_model_and_transforms('ViT-B-32', pretrained='laion2b_s34b_b79k'); model.eval()
tok = open_clip.get_tokenizer('ViT-B-32'); torch.set_num_threads(1)
P = ['a photo of outdoor furniture, a grill or a pergola on a beautiful terrace, garden or poolside', 'people relaxing or cooking outdoors in a lifestyle scene',
     'a product photo on a plain white or grey background', 'a close-up detail of material, texture or hardware', 'a cropped photo showing only part of the product',
     'an infographic with chinese text, labels, arrows, dimensions and icons', 'a collage of several small photos', 'a factory, certificates, office building or warehouse']
with torch.no_grad():
    T = model.encode_text(tok(P)); T = T / T.norm(dim=-1, keepdim=True)
res = {}
def one(item):
    k, urls = item; out = []
    def dl(iu):
        i, u = iu; b = get(u)
        if not b: return None
        try:
            im = Image.open(io.BytesIO(b)).convert('RGB')
        except Exception: return None
        return i, im
    with ThreadPoolExecutor(8) as ex: ims = [x for x in ex.map(dl, enumerate(urls)) if x]
    for i, im in ims:
        W, H = im.size
        if H > 2.2 * W: out.append([i, W, H, 0, 0, 99] + [0] * 8 + ['']); continue
        sm = im.copy(); sm.thumbnail((900, 900))
        t, b, mid = ocr(sm)
        with torch.no_grad():
            e = model.encode_image(prep(sm).unsqueeze(0)); e = e / e.norm(dim=-1, keepdim=True)
            p = (100 * e @ T.T).softmax(-1)[0].tolist()
        out.append([i, W, H, t, b, mid] + [round(x, 3) for x in p] + [ahash(sm)])
    return k, out
n = 0
ex4 = ThreadPoolExecutor(4)
for k, out in ex4.map(one, JOBS.items()):
    res[k] = out; n += 1
    if n % 25 == 0: print('done', n, flush=True)
json.dump(res, open(f'{R}/ops/outscore.json', 'w'), separators=(',', ':'))
print('keys', len(res))
