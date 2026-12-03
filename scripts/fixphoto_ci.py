"""Очищення фото з описів 1688 (у GitHub Actions).
Вхід: ops/fixphoto.req = {"glob": "ops/raw/D16*"}.
Для кожної папки: ріже довгі банери на окремі кадри, шукає будь-який текст (RapidOCR, детектор DBNet),
обрізає підписи вгорі/внизу, дрібні логотипи замальовує (inpaint), кадри з текстом посередині відкидає,
прибирає дублікати, підтягує якість. Вихід: ops/fx/<папка>/NN.jpg + _sheet.jpg (контактний аркуш з номерами)."""
import json, glob, os
import numpy as np, cv2
from PIL import Image, ImageFilter, ImageDraw
from rapidocr_onnxruntime import RapidOCR

ENG = RapidOCR()

def segments(im):
    a = np.asarray(im.convert('L'), dtype=np.float32); h, w = a.shape
    if h / w < 1.6: return [im]
    flat = a.std(axis=1) < 6
    segs, start, run = [], 0, 0
    for y in range(h):
        if flat[y]: run += 1
        else:
            if run >= 10:
                if y - run - start > 0.35 * w: segs.append((start, y - run))
                start = y
            run = 0
    if h - start > 0.35 * w: segs.append((start, h))
    out = [im.crop((0, s, w, e)) for s, e in segs]
    return [o for o in out if 0.4 <= o.height / o.width <= 1.9]

def boxes(img):
    a = cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2BGR)
    r, _ = ENG(a, use_det=True, use_cls=False, use_rec=False)
    out = []
    for b in (r or []):
        p = np.array(b[0] if isinstance(b[0], (list, tuple)) and len(b[0]) == 4 and isinstance(b[0][0], (list, tuple)) else b, dtype=float).reshape(-1, 2)
        x0, y0 = p.min(0); x1, y1 = p.max(0)
        out.append((int(x0), int(y0), int(x1 - x0), int(y1 - y0)))
    return out

def flatfrac(img):
    g = np.asarray(img.convert('L').resize((96, 96)), dtype=np.float32)
    v = cv2.blur((g - cv2.blur(g, (7, 7))) ** 2, (7, 7))
    return float((v < 4).mean())

def ahash(img):
    g = np.asarray(img.convert('L').resize((16, 16)), dtype=np.float32)
    return (g > g.mean()).flatten()

def clean(seg):
    W, H = seg.size
    B = boxes(seg)
    if B:
        area = sum(w * h for x, y, w, h in B) / (W * H)
        small = all(w * h / (W * H) < 0.004 for x, y, w, h in B) and area < 0.01 and len(B) <= 3
        if small:
            a = cv2.cvtColor(np.asarray(seg), cv2.COLOR_RGB2BGR); m = np.zeros(a.shape[:2], np.uint8)
            for x, y, w, h in B:
                p = max(6, h // 2); cv2.rectangle(m, (max(0, x - p), max(0, y - p)), (x + w + p, y + h + p), 255, -1)
            seg = Image.fromarray(cv2.cvtColor(cv2.inpaint(a, m, 9, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB))
        else:
            best = None
            for axis in (0, 1):
                L = H if axis == 0 else W; occ = np.zeros(L, bool)
                for x, y, w, h in B:
                    s0, s1 = (y, y + h) if axis == 0 else (x, x + w)
                    occ[max(0, s0 - 12):min(L, s1 + 12)] = True
                run = st = 0; bs = (0, 0)
                for i in range(L + 1):
                    if i < L and not occ[i]: run += 1
                    else:
                        if run > bs[1] - bs[0]: bs = (i - run, i)
                        run = 0
                box = (0, bs[0], W, bs[1]) if axis == 0 else (bs[0], 0, bs[1], H)
                bw, bh = box[2] - box[0], box[3] - box[1]
                if bw * bh >= 0.45 * W * H and 0.45 <= bh / max(bw, 1) <= 2.0 and (best is None or bw * bh > best[0]): best = (bw * bh, box)
            if best is None: return None, 'text'
            seg = seg.crop(best[1])
        if boxes(seg): return None, 'text2'
    if flatfrac(seg) > 0.6: return None, 'flat'
    return seg, 'ok'

def run(d):
    key = os.path.basename(d); od = f'ops/fx/{key}'; os.makedirs(od, exist_ok=True)
    kept, hashes, log = [], [], {}
    for f in sorted(glob.glob(d + '/*.jpg')):
        try: im = Image.open(f).convert('RGB')
        except Exception: continue
        if im.width > 1600: im.thumbnail((1600, 99999))
        for j, seg in enumerate(segments(im)):
            if min(seg.size) < 300: continue
            o, why = clean(seg)
            log[f'{os.path.basename(f)}:{j}'] = why
            if o is None: continue
            hsh = ahash(o)
            if any((hsh != h).sum() <= 20 for h in hashes): log[f'{os.path.basename(f)}:{j}'] = 'dup'; continue
            hashes.append(hsh)
            if min(o.size) < 900:
                s = 900 / min(o.size); o = o.resize((round(o.width * s), round(o.height * s)), Image.LANCZOS)
            o.thumbnail((1400, 1400))
            o = o.filter(ImageFilter.UnsharpMask(radius=1.6, percent=60, threshold=3))
            n = len(kept); o.save(f'{od}/{n:02d}.jpg', quality=84); kept.append(f'{os.path.basename(f)}:{j}')
    T = 220; cols = 8; rows = max(1, (len(kept) + cols - 1) // cols)
    sh = Image.new('RGB', (cols * T, rows * T), 'white'); dr = ImageDraw.Draw(sh)
    for i in range(len(kept)):
        t = Image.open(f'{od}/{i:02d}.jpg'); t.thumbnail((T - 6, T - 6))
        x, y = (i % cols) * T, (i // cols) * T; sh.paste(t, (x + 3, y + 3))
        dr.rectangle((x + 3, y + 3, x + 30, y + 22), fill='black'); dr.text((x + 7, y + 6), f'{i:02d}', fill='yellow')
    sh.save(f'{od}/_sheet.jpg', quality=80)
    json.dump({'kept': kept, 'log': log}, open(f'{od}/_log.json', 'w'))
    print(key, len(kept), flush=True)

if __name__ == '__main__':
    req = json.load(open('ops/fixphoto.req'))
    for d in sorted(glob.glob(req['glob'])):
        if os.path.isdir(d): run(d)
