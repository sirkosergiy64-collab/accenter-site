"""vidmatch.py — кадри з відео відгуків → схожі товари каталогу (CLIP). Результат: ops/rev/match.json + монтажі ops/rev/m_<q>.jpg."""
import json, os, subprocess, sys, glob, urllib.request
import torch, open_clip
from PIL import Image, ImageDraw
R2B = 'https://pub-f0b7a707678b4368b5401dcab3609e1b.r2.dev'
Q = json.load(open('ops/rev/mq.json'))
D = json.load(open('catalog/data.json'))
model, _, prep = open_clip.create_model_and_transforms('ViT-B-32', pretrained='laion2b_s34b_b79k'); model.eval()
def emb(ims):
    out = []
    for i in range(0, len(ims), 64):
        with torch.no_grad():
            e = model.encode_image(torch.stack([prep(x) for x in ims[i:i+64]]))
        out.append(e / e.norm(dim=-1, keepdim=True))
    return torch.cat(out)
os.makedirs('/tmp/v', exist_ok=True)
cache = {}
res = {}
for q in Q:
    cats = q['cats']
    if tuple(cats) not in cache:
        arts, ims = [], []
        for x in D:
            if x['c'] not in cats: continue
            fs = [f'catalog/img/{x["a"]}.jpg'] + sorted(glob.glob(f'catalog/img/g/{x["a"]}/*.jpg'))[:4]
            for f in fs:
                if os.path.exists(f):
                    try: ims.append(Image.open(f).convert('RGB')); arts.append((x['a'], f))
                    except Exception: pass
        cache[tuple(cats)] = (arts, emb(ims))
        print(cats, len(arts), flush=True)
    arts, E = cache[tuple(cats)]
    src = f'/tmp/v/{q["src"]}.mp4'
    if not os.path.exists(src): subprocess.run(['curl', '-sSfL', '-A', 'Mozilla/5.0', '-o', src, f'{R2B}/rev/src/{q["src"]}.mp4'], check=True)
    fr = []
    for t in q['t']:
        p = f'/tmp/v/{q["id"]}_{t}.jpg'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(t), '-i', src, '-frames:v', '1', p], check=True)
        im = Image.open(p).convert('RGB'); fr.append(im)
        w, h = im.size; fr.append(im.crop((0, 0, w, h * 2 // 3)))
    qe = emb(fr)
    s = (qe @ E.T).max(0).values
    best = {}
    for i, v in enumerate(s.tolist()):
        a, f = arts[i]
        if v > best.get(a, (0,))[0]: best[a] = (v, f)
    top = sorted(best.items(), key=lambda z: -z[1][0])[:12]
    res[q['id']] = [[a, round(v, 3)] for a, (v, f) in top]
    W = 260; mont = Image.new('RGB', (W * 7, W * 2 + 40), 'white'); dr = ImageDraw.Draw(mont)
    th = fr[0].copy(); th.thumbnail((W, W)); mont.paste(th, (0, 0))
    for k, (a, (v, f)) in enumerate(top):
        k1 = k + 1; x0, y0 = (k1 % 7) * W, (k1 // 7) * (W + 20)
        im = Image.open(f).convert('RGB'); im.thumbnail((W - 6, W - 6)); mont.paste(im, (x0, y0))
        dr.rectangle((x0, y0, x0 + 150, y0 + 18), fill='black'); dr.text((x0 + 3, y0 + 3), f'{a} {v:.2f}', fill='yellow')
    mont.save(f'ops/rev/m_{q["id"]}.jpg', quality=80)
json.dump(res, open('ops/rev/match.json', 'w'), ensure_ascii=False, indent=0)
