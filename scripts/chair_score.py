"""Оцінка фото крісел (ops/raw/CA*/): CLIP-імовірності класів. Запускає .github/workflows/chairscore.yml. Вихід: ops/chairscore.json"""
import json, os, glob
import torch, open_clip
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
model, _, prep = open_clip.create_model_and_transforms('ViT-B-32', pretrained='laion2b_s34b_b79k'); model.eval()
tok = open_clip.get_tokenizer('ViT-B-32'); torch.set_num_threads(os.cpu_count() or 2)
P = ['a photo of a whole chair standing in a beautifully furnished room interior',          # 0 головне
     'a person sitting in an armchair in a cozy room',                                       # 1
     'a full view of a chair on a plain white or grey background',                           # 2 предметне
     'a close-up detail of leather, fabric, foam or wood texture',                           # 3
     'a cropped photo showing only part of a chair',                                         # 4
     'an infographic with chinese text, labels, arrows and icons',                           # 5
     'a collage of several small photos',                                                    # 6
     'a factory, certificates, office building or warehouse']                               # 7
with torch.no_grad():
    T = model.encode_text(tok(P)); T = T / T.norm(dim=-1, keepdim=True)
res = {}
for d in sorted(glob.glob(f'{R}/ops/raw/CA*')):
    fs = sorted(glob.glob(d + '/*.jpg')); ok = []; ims = []
    for f in fs:
        try: ims.append(prep(Image.open(f).convert('RGB'))); ok.append(f)
        except Exception: pass
    out = {}
    with torch.no_grad():
        for i in range(0, len(ims), 64):
            e = model.encode_image(torch.stack(ims[i:i + 64])); e = e / e.norm(dim=-1, keepdim=True)
            pr = (100 * e @ T.T).softmax(-1).tolist()
            for f, p in zip(ok[i:i + 64], pr): out[os.path.basename(f)] = [round(x, 3) for x in p]
    res[os.path.basename(d)] = out
json.dump(res, open(f'{R}/ops/chairscore.json', 'w'), separators=(',', ':'))
print('keys', len(res))
