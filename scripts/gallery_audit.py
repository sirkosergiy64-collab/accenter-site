"""Перевірка галерей: чи не змішано в одній картці різні моделі (CLIP). Запускає .github/workflows/audit.yml.
Для кожної моделі порівнює кожне фото галереї (catalog/img/g/АРТ/N.jpg) і фото покупців (assets/real/АРТ/N.jpg)
з карткою (catalog/img/АРТ.jpg) та з першим фото галереї. Вихід: ops/audit.json {АРТ: {"g": [схожість...], "r": [...]}}."""
import json, os, glob
import torch, open_clip
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
model, _, prep = open_clip.create_model_and_transforms('ViT-B-32', pretrained='laion2b_s34b_b79k'); model.eval()
torch.set_num_threads(os.cpu_count() or 2)

def emb(paths):
    out = []
    with torch.no_grad():
        for i in range(0, len(paths), 64):
            x = torch.stack([prep(Image.open(p).convert('RGB')) for p in paths[i:i + 64]])
            e = model.encode_image(x); out.append(e / e.norm(dim=-1, keepdim=True))
    return torch.cat(out) if out else torch.zeros(0, 512)

arts = sorted({os.path.basename(os.path.dirname(p)) for p in glob.glob(f'{R}/catalog/img/g/*/1.jpg')} |
              {os.path.basename(os.path.dirname(p)) for p in glob.glob(f'{R}/assets/real/*/1.jpg')})
res = {}
for a in arts:
    card = f'{R}/catalog/img/{a}.jpg'
    if not os.path.exists(card): continue
    key = lambda p: int(os.path.basename(p)[:-4])
    g = sorted(glob.glob(f'{R}/catalog/img/g/{a}/*.jpg'), key=key)
    r = sorted(glob.glob(f'{R}/assets/real/{a}/*.jpg'), key=key)
    E = emb([card] + g + r)
    ref = E[0:1] if not g else torch.cat([E[0:1], E[1:2]]).mean(0, keepdim=True)
    ref = ref / ref.norm(dim=-1, keepdim=True)
    s = (E @ ref.T).squeeze(1).tolist()
    res[a] = {'g': [round(x, 3) for x in s[1:1 + len(g)]], 'r': [round(x, 3) for x in s[1 + len(g):]]}
os.makedirs(f'{R}/ops', exist_ok=True)
json.dump(res, open(f'{R}/ops/audit.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('models', len(res))
