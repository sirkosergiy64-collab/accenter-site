"""vidcand.py — кандидати з датасету (ID в зашифрованому job) → CLIP-порівняння з кадрами відео.
Монтажі ops/rev/c_<q>.jpg підписані лише номерами; відповідність номер→товар шифрується в ops/rev/cand.enc."""
import json, os, subprocess, sys, io, urllib.request, concurrent.futures as cf
import torch, open_clip
from PIL import Image, ImageDraw
J = json.load(open(sys.argv[1])); T = os.environ.get('RUNNER_TEMP', '/tmp')
R2B = 'https://pub-f0b7a707678b4368b5401dcab3609e1b.r2.dev'
url = f'https://api.apify.com/v2/datasets/{J["ds"]}/items?clean=1&fields=offerId,sourceKeyword,images,price,saledCount,title'
items = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})))
print('items', len(items), flush=True)
model, _, prep = open_clip.create_model_and_transforms('ViT-B-32', pretrained='laion2b_s34b_b79k'); model.eval()
def emb(ims):
    with torch.no_grad(): e = model.encode_image(torch.stack([prep(x) for x in ims]))
    return e / e.norm(dim=-1, keepdim=True)
def get(u):
    try:
        b = urllib.request.urlopen(urllib.request.Request(u + '_400x400.jpg', headers={'User-Agent': 'Mozilla/5.0', 'Referer': 'https://www.1688.com/'}), timeout=20).read()
        return Image.open(io.BytesIO(b)).convert('RGB')
    except Exception: return None
jobs = [(i, k, u) for i, it in enumerate(items) for k, u in enumerate((it.get('images') or [])[:4])]
with cf.ThreadPoolExecutor(16) as ex: imgs = list(ex.map(lambda j: get(j[2]), jobs))
mezz = {}
def frames(src, ts):
    if src not in mezz:
        m = f'{T}/{src}.mp4'; subprocess.run(['curl', '-sSfL', '-A', 'Mozilla/5.0', '-o', m, f'{R2B}/rev/src/{src}.mp4'], check=True); mezz[src] = m
    out = []
    for t in ts:
        p = f'{T}/f_{src}_{t}.jpg'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(t), '-i', mezz[src], '-frames:v', '1', p], check=True)
        im = Image.open(p).convert('RGB'); w, h = im.size; out += [im, im.crop((0, 0, w, h * 2 // 3))]
    return out
priv = {}
for q in J['q']:
    fr = frames(q['src'], q['t']); qe = emb(fr)
    cand = [(n, jobs[n][0]) for n in range(len(jobs)) if imgs[n] is not None and items[jobs[n][0]].get('sourceKeyword') in q['kw']]
    if not cand: continue
    E = torch.cat([emb([imgs[n] for n, _ in cand[i:i + 64]]) for i in range(0, len(cand), 64)])
    s = (qe @ E.T).max(0).values.tolist(); best = {}
    for (n, i), v in zip(cand, s):
        if v > best.get(i, (0,))[0]: best[i] = (v, n)
    top = sorted(best.items(), key=lambda z: -z[1][0])[:20]
    W = 240; cols = 7; rows = (len(top) + cols) // cols
    mont = Image.new('RGB', (W * cols, rows * (W + 4)), 'white'); dr = ImageDraw.Draw(mont)
    th = fr[0].copy(); th.thumbnail((W, W)); mont.paste(th, (0, 0))
    for k, (i, (v, n)) in enumerate(top):
        k1 = k + 1; x0, y0 = (k1 % cols) * W, (k1 // cols) * (W + 4)
        im = imgs[n].copy(); im.thumbnail((W - 4, W - 4)); mont.paste(im, (x0, y0))
        it = items[i]; pr = (it.get('price') or {}).get('min')
        dr.rectangle((x0, y0, x0 + 200, y0 + 16), fill='black'); dr.text((x0 + 3, y0 + 2), f'#{i} {v:.2f} ¥{pr} s{it.get("saledCount")}', fill='yellow')
    mont.save(f'ops/rev/c_{q["id"]}.jpg', quality=80)
    priv[q['id']] = [[i, items[i]['offerId'], round(v, 3)] for i, (v, n) in top]
json.dump(priv, open(f'{T}/cand.json', 'w'))
subprocess.run(['openssl', 'enc', '-aes-256-cbc', '-pbkdf2', '-iter', '200000', '-salt', '-pass', 'env:IMGKEY', '-in', f'{T}/cand.json', '-out', 'ops/rev/cand.enc'], check=True)
