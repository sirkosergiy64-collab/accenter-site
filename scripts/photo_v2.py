"""Фото v2: оригінали в повній якості → нарізка довгих банерів → вирізання ділянок без тексту → відсів інфографіки/колажів/знаків
→ дедуплікація → апскейл слабких → ранжування (головне — модель цілком в інтер'єрі) → WebP 1400 px.
Вхід: розшифрований JSON {АРТ: [url, ...]} (посилання не потрапляють ні в лог, ні в результат).
Вихід: OUT/<АРТ>/<N>.webp і OUT/<АРТ>/meta.json [[n, src_i, w, h, class, score], ...]."""
import json, os, io, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
import pytesseract, torch, open_clip

JOBS = json.load(open(sys.argv[1], encoding='utf-8'))
OUT = sys.argv[2]
MAXN = int(os.environ.get('MAXN', '10'))
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
TXT = re.compile(r'[㐀-鿿]|[A-Za-z]{3,}|\d{2,}')
torch.set_num_threads(2)


def orig(u):
    u = u.split('?')[0]
    return re.sub(r'(\.(?:jpg|jpeg|png|webp))_.*$', r'\1', u, flags=re.I)


def get(url):
    for u in (orig(url), url):
        for v in ([u.replace('://cbu01.alicdn.com/', '://img.alicdn.com/'), u] if '://cbu01.alicdn.com/' in u else [u]):
            for _ in range(2):
                try:
                    rq = urllib.request.Request(v, headers={'User-Agent': UA, 'Referer': 'https://detail.1688.com/'})
                    with urllib.request.urlopen(rq, timeout=30) as r: b = r.read()
                    if len(b) > 3000: return b
                except Exception: time.sleep(1)
    return None


def segments(im):
    """Довгий банер → частини за горизонтальними «розділювачами» (рівні однотонні смуги)."""
    W, H = im.size
    if H < 1.45 * W: return [(0, 0, W, H)]
    g = np.asarray(im.convert('L').resize((200, max(1, int(H * 200 / W)))), dtype=np.float32)
    k = H / g.shape[0]
    flat = g.std(axis=1) < 5
    cuts, y, n = [], 0, len(flat)
    while y < n:
        if flat[y]:
            z = y
            while z < n and flat[z]: z += 1
            if z - y >= 2: cuts.append((y + z) // 2)
            y = z
        else: y += 1
    bounds = [0] + cuts + [n]
    segs = []
    for a, b in zip(bounds, bounds[1:]):
        h = (b - a) * k
        if h >= max(380, 0.3 * W): segs.append((0, int(a * k), W, int(b * k)))
    out = []
    for x0, y0, x1, y1 in segs:          # дуже довгі шматки ріжемо ще на квадрати з перекриттям
        h = y1 - y0
        if h <= 1.6 * W: out.append((x0, y0, x1, y1)); continue
        step = int(W * 0.85); s = y0
        while s + 0.6 * W < y1:
            out.append((x0, s, x1, min(y1, s + W))); s += step
    return out or [(0, 0, W, H)]


def text_mask(im, G=24):
    W, H = im.size
    sc = 900 / max(W, H); s = im.convert('L').resize((max(1, int(W * sc)), max(1, int(H * sc))))
    d = pytesseract.image_to_data(s, lang='chi_sim+eng', config='--psm 11', output_type=pytesseract.Output.DICT)
    m = np.zeros((G, G), bool); n = 0
    for t, c, l, tp, w, h in zip(d['text'], d['conf'], d['left'], d['top'], d['width'], d['height']):
        try: c = float(c)
        except Exception: continue
        if c < 45 or not TXT.search(t or '') or h < 6: continue
        n += 1
        x0 = int(l / s.width * G) - 1; x1 = int((l + w) / s.width * G) + 1
        y0 = int(tp / s.height * G) - 1; y1 = int((tp + h) / s.height * G) + 1
        m[max(0, y0):min(G, y1 + 1), max(0, x0):min(G, x1 + 1)] = True
    return m, n


def max_rect(free):
    """Найбільший прямокутник з вільних клітинок (гістограмний алгоритм)."""
    G = free.shape[0]; h = np.zeros(free.shape[1], int); best = (0, None)
    for r in range(G):
        h = np.where(free[r], h + 1, 0); st = []
        for c in range(len(h) + 1):
            cur = h[c] if c < len(h) else 0
            s = c
            while st and st[-1][1] >= cur:
                s, hh = st.pop()
                a = hh * (c - s)
                if a > best[0]: best = (a, (s, r - hh + 1, c, r + 1))
            st.append((s, cur))
    return best[1]


model, _, prep = open_clip.create_model_and_transforms('ViT-B-32', pretrained='laion2b_s34b_b79k'); model.eval()
tok = open_clip.get_tokenizer('ViT-B-32')
P = ['a photo of the whole furniture or lamp in a beautiful real interior or terrace',      # 0 сцена
     'a photo of furniture on a plain white or grey studio background',                       # 1 предметне
     'a close-up detail photo of material, fabric, weave, wood grain or hardware',            # 2 деталь
     'an infographic with text, arrows, dimension lines and icons',                           # 3 інфографіка
     'a collage of several small photos in a grid',                                           # 4 колаж
     'a factory, workshop, warehouse, certificate or packaging boxes',                        # 5 фабрика
     'a size chart or technical drawing with measurements',                                   # 6 креслення
     'a color swatch palette or fabric samples chart',                                        # 7 палітра
     'a photo with a large semi-transparent watermark logo over it']                          # 8 знак
with torch.no_grad():
    T = model.encode_text(tok(P)); T = T / T.norm(dim=-1, keepdim=True)


def clip(im):
    s = im.copy(); s.thumbnail((448, 448))
    with torch.no_grad():
        e = model.encode_image(prep(s).unsqueeze(0)); e = e / e.norm(dim=-1, keepdim=True)
        return (100 * e @ T.T).softmax(-1)[0].numpy()


def dhash(im, n=16):
    g = np.asarray(im.convert('L').resize((n + 1, n)), dtype=np.int16)
    return (g[:, 1:] > g[:, :-1]).flatten()


SR = None
def upscale(im):
    global SR
    try:
        if SR is None:
            import spandrel
            SR = spandrel.ModelLoader().load_from_file('/tmp/sr/RealESRGAN_x4plus.pth').eval()
        im0 = im.copy(); im0.thumbnail((600, 600)); x = torch.from_numpy(np.asarray(im0, dtype=np.float32) / 255).permute(2, 0, 1)[None]
        with torch.no_grad(): y = SR(x)[0].clamp(0, 1).permute(1, 2, 0).numpy()
        out = Image.fromarray((y * 255).astype(np.uint8))
        k = 1400 / max(out.size); return out.resize((int(out.width * k), int(out.height * k)), Image.LANCZOS)
    except Exception as e:
        print('sr fail', e); k = 1400 / max(im.size); return im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)


def card(art, urls):
    with ThreadPoolExecutor(8) as ex: raw = list(ex.map(get, urls))
    segs = []
    for i, b in enumerate(raw):
        if not b: continue
        try: im = Image.open(io.BytesIO(b)).convert('RGB')
        except Exception: continue
        if min(im.size) < 300: continue
        for box in segments(im):
            seg = im.crop(box)
            if min(seg.size) < 380: continue
            p = clip(seg)
            if p[3] + p[4] + p[5] + p[6] + p[7] + p[8] > 0.75: continue      # явна інфографіка/колаж — без OCR
            segs.append((i, seg))
    def ocr_crop(item):
        i, seg = item
        m, nt = text_mask(seg)
        if nt:
            r = max_rect(~m)
            if not r: return None
            G = m.shape[0]; c0, r0, c1, r1 = r
            cw, ch = seg.width / G, seg.height / G
            box = (int(c0 * cw), int(r0 * ch), int(c1 * cw), int(r1 * ch))
            bw, bh = box[2] - box[0], box[3] - box[1]
            if bw * bh < 0.4 * seg.width * seg.height or min(bw, bh) < 420 or not 0.5 <= bw / max(1, bh) <= 2.2: return None
            seg = seg.crop(box)
        if min(seg.size) < 420 or not 0.45 <= seg.width / seg.height <= 2.3: return None
        return i, seg
    with ThreadPoolExecutor(4) as ex: okl = [x for x in ex.map(ocr_crop, segs) if x]
    cands = []
    for i, seg in okl:
        p = clip(seg)
        bad = p[3] + p[4] + p[5] + p[6] + p[7] + p[8]
        if bad > 0.35: continue
        cls = int(np.argmax(p[:3]))
        score = p[0] * 1.0 + p[1] * 0.55 + p[2] * 0.45 - bad + min(1, min(seg.size) / 1000) * 0.3
        cands.append([score, cls, i, seg, dhash(seg), p[0]])
    cands.sort(key=lambda c: -c[0]); keep = []
    for c in cands:
        if any((c[4] != k[4]).sum() <= 40 for k in keep): continue
        keep.append(c)
    # головне: найкраща сцена (не деталь), далі сцени, предметні, деталі
    scenes = [c for c in keep if c[1] == 0]; rest = [c for c in keep if c[1] != 0]
    order = sorted(scenes, key=lambda c: -c[5]) + sorted(rest, key=lambda c: (c[1], -c[0]))
    order = order[:MAXN]
    d = f'{OUT}/{art}'; os.makedirs(d, exist_ok=True); meta = []; UPS = [0]
    for n, (score, cls, i, seg, _, ps) in enumerate(order, 1):
        im = seg
        if max(im.size) < 820 and UPS[0] < int(os.environ.get('MAXUP', '4')): im = upscale(im); UPS[0] += 1
        elif max(im.size) < 1400:
            from PIL import ImageFilter
            k = 1400 / max(im.size); im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 60, 2))
        im.thumbnail((1400, 1400), Image.LANCZOS)
        im.save(f'{d}/{n}.webp', 'WEBP', quality=82, method=5)
        meta.append([n, i, im.width, im.height, cls, round(float(score), 3)])
    json.dump(meta, open(f'{d}/meta.json', 'w'))
    return art, len(meta)


for a, u in JOBS.items():
    t = time.time(); r = card(a, u); print(r, round(time.time() - t), 's', flush=True)
