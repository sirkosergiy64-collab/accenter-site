"""trimall.py — прибирає рамки/підписи в полях (autotrim) з головних фото й галерей; потім squaremain робить квадрат.
Оброблені файли запам'ятовує в ops/trimmed.json (шлях → розмір файлу), щоб не повторювати."""
import json, os, glob, sys
from PIL import Image
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, 'scripts')
from autotrim import box
T = json.load(open('ops/trimmed.json')) if os.path.exists('ops/trimmed.json') else {}
n = 0
for f in glob.glob('catalog/img/*.jpg') + glob.glob('catalog/img/g/*/*.jpg'):
    sz = os.path.getsize(f)
    if T.get(f) == sz: continue
    im = Image.open(f).convert('RGB'); ch = False
    for _ in range(3):                      # рамка буває подвійна (біле поле + кремова смуга з підписом)
        b = box(im)
        if not b: break
        W0, H0 = im.size
        if max(b[0], W0 - b[2]) < W0 * 0.03 and max(b[1], H0 - b[3]) < H0 * 0.03: break   # дрібниця — не чіпаємо
        im = im.crop(b); ch = True
    if ch: im.save(f, quality=86); n += 1
    T[f] = os.path.getsize(f)
json.dump(T, open('ops/trimmed.json', 'w'))
print('trimmed', n)
