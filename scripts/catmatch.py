"""catmatch.py — фото моделей з каталогу фабрики → схожі товари з пошуку 1688 (CLIP).
Вхід (зашифрований job): items (offerId, images, price, saledCount), q: {мітка: jpg у base64}.
Вихід: ops/rev/cm_N.jpg (рядок = модель каталогу + 6 найближчих, підписи лише номерами), ops/rev/cm.enc (номер→товар)."""
import json, os, sys, io, base64, subprocess, urllib.request, concurrent.futures as cf
import torch, open_clip
from PIL import Image, ImageDraw
J = json.load(open(sys.argv[1])); T = os.environ.get('RUNNER_TEMP', '/tmp'); items = J['items']
model, _, prep = open_clip.create_model_and_transforms('ViT-B-32', pretrained='laion2b_s34b_b79k'); model.eval()
def emb(ims):
    out = []
    for i in range(0, len(ims), 64):
        with torch.no_grad(): e = model.encode_image(torch.stack([prep(x) for x in ims[i:i + 64]]))
        out.append(e / e.norm(dim=-1, keepdim=True))
    return torch.cat(out)
def get(u):
    try:
        b = urllib.request.urlopen(urllib.request.Request(u + '_400x400.jpg', headers={'User-Agent': 'Mozilla/5.0', 'Referer': 'https://www.1688.com/'}), timeout=20).read()
        return Image.open(io.BytesIO(b)).convert('RGB')
    except Exception: return None
jobs = [(i, u) for i, it in enumerate(items) for u in (it.get('images') or [])[:3]]
with cf.ThreadPoolExecutor(24) as ex: imgs = list(ex.map(lambda j: get(j[1]), jobs))
ok = [n for n in range(len(jobs)) if imgs[n] is not None]; print('imgs', len(ok), flush=True)
E = emb([imgs[n] for n in ok])
labs = sorted(J['q']); Q = [Image.open(io.BytesIO(base64.b64decode(J['q'][l]))).convert('RGB') for l in labs]
QE = emb(Q); S = (QE @ E.T)
priv = {}; W = 200; rows = []
for qi, l in enumerate(labs):
    best = {}
    for k, v in zip(ok, S[qi].tolist()):
        i = jobs[k][0]
        if v > best.get(i, (0,))[0]: best[i] = (v, k)
    top = sorted(best.items(), key=lambda z: -z[1][0])[:6]
    priv[l] = [[i, items[i]['offerId'], round(v, 3)] for i, (v, k) in top]
    rows.append((l, Q[qi], [(i, v, imgs[k]) for i, (v, k) in top]))
for p in range(0, len(rows), 8):
    part = rows[p:p + 8]; mont = Image.new('RGB', (W * 7, W * len(part)), 'white'); dr = ImageDraw.Draw(mont)
    for r, (l, qim, top) in enumerate(part):
        q = qim.copy(); q.thumbnail((W - 6, W - 6)); mont.paste(q, (0, r * W)); dr.rectangle((0, r * W, 60, r * W + 16), fill='red'); dr.text((3, r * W + 2), l, fill='white')
        for c, (i, v, im) in enumerate(top):
            x = (c + 1) * W; t = im.copy(); t.thumbnail((W - 6, W - 6)); mont.paste(t, (x, r * W))
            it = items[i]; pr = (it.get('price') or {}).get('min')
            dr.rectangle((x, r * W, x + 150, r * W + 16), fill='black'); dr.text((x + 3, r * W + 2), f'#{i} {v:.2f} ¥{pr} s{it.get("saledCount")}', fill='yellow')
    mont.save(f'ops/rev/cm_{p // 8}.jpg', quality=80)
json.dump(priv, open(f'{T}/cm.json', 'w'))
subprocess.run(['openssl', 'enc', '-aes-256-cbc', '-pbkdf2', '-iter', '200000', '-salt', '-pass', 'env:IMGKEY', '-in', f'{T}/cm.json', '-out', 'ops/rev/cm.enc'], check=True)
