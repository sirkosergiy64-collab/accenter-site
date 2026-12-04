"""Підвищує якість дрібних/розмитих фото (EDSR, нейромережа ×2/×4) → 1200 px, легке підвищення різкості.
ops/upscale.req: {"globs": ["catalog/img/g/ART/*.jpg", ...], "min": 1000}"""
import json, glob, cv2
from PIL import Image, ImageFilter
req = json.load(open('ops/upscale.req'))
MIN = req.get('min', 1000)
sr = {}
def model(k):
    if k not in sr:
        m = cv2.dnn_superres.DnnSuperResImpl_create(); m.readModel(f'/tmp/sr/EDSR_x{k}.pb'); m.setModel('edsr', k); sr[k] = m
    return sr[k]
files = sorted({f for g in req['globs'] for f in glob.glob(g)})
n = 0
for f in files:
    im = cv2.imread(f)
    if im is None: continue
    h, w = im.shape[:2]
    # «засвічені» картинки 800×800, збільшені з малих оригіналів, теж проганяємо через зменшення → EDSR
    src = req.get('src_small', {}).get(f)
    if max(h, w) >= MIN and not src: continue
    if src:
        im = cv2.resize(im, (int(w * src), int(h * src)), interpolation=cv2.INTER_AREA); h, w = im.shape[:2]
    k = 4 if max(h, w) * 2 < MIN else 2
    out = model(k).upsample(im)
    p = Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGR2RGB))
    p.thumbnail((1200, 1200), Image.LANCZOS)
    p = p.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))
    p.save(f, quality=90, optimize=True, progressive=True); n += 1
    print(f, (w, h), '→', p.size, f'x{k}', flush=True)
print('покращено', n, 'з', len(files))
