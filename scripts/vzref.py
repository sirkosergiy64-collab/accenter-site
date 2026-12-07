# Підбір для ШІ-інтер'єру фото моделі на білому фоні (07.12.2026). Запуск: python3 scripts/vzref.py catalog/vzref.json
import json, glob, os, sys
from PIL import Image, ImageStat
from concurrent.futures import ProcessPoolExecutor
def score(f):
    try:
        im = Image.open(f).convert('L'); im.thumbnail((200, 200)); w, h = im.size
        b = max(3, int(min(w, h) * .06))
        strips = [im.crop((0, 0, w, b)), im.crop((0, h-b, w, h)), im.crop((0, 0, b, h)), im.crop((w-b, 0, w, h))]
        ms = [ImageStat.Stat(s) for s in strips]
        mean = sum(m.mean[0] for m in ms)/4; sd = sum(m.stddev[0] for m in ms)/4
        # центр не має бути порожнім (не білий аркуш)
        c = ImageStat.Stat(im.crop((w//4, h//4, 3*w//4, 3*h//4))).stddev[0]
        clean = mean > 215 and sd < 18 and c > 20
        return f, round(mean), round(sd, 1), clean
    except Exception:
        return f, 0, 99, False
d = json.load(open('catalog/data.json'))
files = []
for x in d:
    a = x['a']; files += [f'catalog/img/{a}.jpg'] + sorted(glob.glob(f'catalog/img/g/{a}/*.jpg'))
with ProcessPoolExecutor() as ex: res = {f: r for f, *r in ex.map(score, files, chunksize=50)}
out = {}
for x in d:
    a = x['a']; main = f'catalog/img/{a}.jpg'
    if res.get(main, (0, 99, False))[2]: continue
    cands = [f for f in sorted(glob.glob(f'catalog/img/g/{a}/*.jpg')) if res[f][2]]
    if cands:
        best = min(cands, key=lambda f: res[f][1])
        out[a] = best.split('catalog/img/')[1]
mainclean = sum(1 for x in d if res.get(f"catalog/img/{x['a']}.jpg", (0,99,False))[2])
print('models', len(d), 'main already clean', mainclean, 'replaced by gallery', len(out), 'none clean', len(d)-mainclean-len(out))
json.dump(out, open(sys.argv[1], 'w'), ensure_ascii=False, separators=(',', ':'))
