"""Зіставлення моделей каталогу з оголошеннями за фото (CLIP), запускає .github/workflows/match.yml.
Вхід: зашифрований JSON {"L": {"<номер>": [url, ...]}, "cat": ["АРТ", ...]} — фото каталогу беруться з catalog/img/АРТ.jpg.
Вихід: ops/match.json {АРТ: [[номер, схожість], ... топ-3]}. Посилань і ID оголошень у виході немає."""
import json, sys, io, os, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import torch, open_clip
from PIL import Image

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = json.load(open(sys.argv[1], encoding='utf-8'))
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'


def get(u):
    for alt in ([u.replace('://cbu01.alicdn.com/', '://img.alicdn.com/'), u] if '://cbu01.alicdn.com/' in u else [u]):
        try:
            rq = urllib.request.Request(alt, headers={'User-Agent': UA, 'Referer': 'https://detail.1688.com/'})
            with urllib.request.urlopen(rq, timeout=20) as r:
                b = r.read()
            if len(b) > 1000:
                im = Image.open(io.BytesIO(b)).convert('RGB'); im.thumbnail((320, 320)); return im  # менше пам'яті на тисячах фото
        except Exception:
            time.sleep(1)
    return None


model, _, prep = open_clip.create_model_and_transforms('ViT-B-32', pretrained='laion2b_s34b_b79k')
model.eval()


def emb(ims):
    out = []
    with torch.no_grad():
        for i in range(0, len(ims), 32):
            x = torch.stack([prep(im) for im in ims[i:i + 32]])
            e = model.encode_image(x); out.append(e / e.norm(dim=-1, keepdim=True))
    return torch.cat(out)


if 'P' in J:  # режим «кожна модель — лише зі своїми кандидатами»: {"P": {АРТ: {ключ: url}}} → топ-5
    flat = [(a, k, u) for a, d in J['P'].items() for k, u in d.items()]
    with ThreadPoolExecutor(16) as tp:
        ims = list(tp.map(lambda t: get(t[2]), flat))
    ok = [(a, k, im) for (a, k, _), im in zip(flat, ims) if im is not None]
    print('candidate images', len(ok), 'of', len(flat), flush=True)
    E_ = emb([im for _, _, im in ok])
    arts = sorted({a for a, _, _ in ok if os.path.exists(f'{R}/catalog/img/{a}.jpg')})
    CE = emb([Image.open(f'{R}/catalog/img/{a}.jpg').convert('RGB') for a in arts]); ci = {a: i for i, a in enumerate(arts)}
    res = {}
    for j, (a, k, _) in enumerate(ok):
        if a in ci: res.setdefault(a, []).append([k, round(float(CE[ci[a]] @ E_[j]), 4)])
    res = {a: sorted(v, key=lambda x: -x[1])[:5] for a, v in res.items()}
    os.makedirs(f'{R}/ops', exist_ok=True)
    json.dump(res, open(f'{R}/ops/match.json', 'w'), indent=0, sort_keys=True)
    print('matched', len(res)); sys.exit(0)

pairs = [(k, u) for k, us in J['L'].items() for u in us]
with ThreadPoolExecutor(16) as tp:
    ims = list(tp.map(lambda t: get(t[1]), pairs))
ok = [(k, im) for (k, _), im in zip(pairs, ims) if im is not None]
print('listing images', len(ok), 'of', len(pairs), flush=True)
LE = emb([im for _, im in ok]); LK = [k for k, _ in ok]
cat = [a for a in J['cat'] if os.path.exists(f'{R}/catalog/img/{a}.jpg')]
CE = emb([Image.open(f'{R}/catalog/img/{a}.jpg').convert('RGB') for a in cat])
S = CE @ LE.T
res = {}
for i, a in enumerate(cat):
    best = {}
    for j in torch.argsort(S[i], descending=True)[:40].tolist():
        k = LK[j]
        if k not in best: best[k] = round(float(S[i, j]), 4)
        if len(best) == 3: break
    res[a] = [[k, v] for k, v in best.items()]
os.makedirs(f'{R}/ops', exist_ok=True)
json.dump(res, open(f'{R}/ops/match.json', 'w'), indent=0, sort_keys=True)
print('matched', len(res))
