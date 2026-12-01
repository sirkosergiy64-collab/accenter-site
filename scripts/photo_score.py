"""Оцінка фото з ops/raw за CLIP. Завдання — ops/photoscore.req: {"glob": "G*", "kind": "lamp"|"chair"|"bath"|"garden"}. Вихід: ops/photoscore.json {ключ: {файл: [p...]}}
Класи: 0 предмет в інтер'єрі, 1 людина/сцена, 2 предметне фото на однотонному фоні, 3 крупний план, 4 частина предмета, 5 текст/інфографіка, 6 колаж, 7 цех/сертифікати."""
import json, os, glob
import torch, open_clip
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
job = json.load(open(f'{R}/ops/photoscore.req'))
OBJ = {'lamp': 'a designer lamp', 'chair': 'a chair', 'bath': 'a bathtub or washbasin', 'garden': 'outdoor patio furniture', 'sofa': 'a sofa', 'bed': 'a double bed'}[job.get('kind', 'lamp')]
ROOM = {'garden': 'on a beautiful terrace or garden', 'bath': 'in a beautiful modern bathroom', 'bed': 'in a beautiful modern bedroom', 'sofa': 'in a beautiful modern living room'}.get(job.get('kind'), 'in a beautifully furnished room interior')
P = [f'a photo of {OBJ} {ROOM}', f'a person relaxing near {OBJ} in a cozy scene', f'a product photo of {OBJ} on a plain white or grey background',
     'a close-up detail of material, texture or hardware', f'a cropped photo showing only part of {OBJ}', 'an infographic with chinese text, labels, arrows and icons',
     'a collage of several small photos', 'a factory, certificates, office building or warehouse']
model, _, prep = open_clip.create_model_and_transforms('ViT-B-32', pretrained='laion2b_s34b_b79k'); model.eval()
tok = open_clip.get_tokenizer('ViT-B-32'); torch.set_num_threads(os.cpu_count() or 2)
with torch.no_grad():
    T = model.encode_text(tok(P)); T = T / T.norm(dim=-1, keepdim=True)
res = {}
for d in sorted(glob.glob(f"{R}/ops/raw/{job['glob']}")):
    fs = sorted(glob.glob(d + '/*.jpg')); ok = []; ims = []
    for f in fs:
        try: ims.append(prep(Image.open(f).convert('RGB'))); ok.append(f)
        except Exception: pass
    out = {}
    with torch.no_grad():
        for i in range(0, len(ims), 64):
            e = model.encode_image(torch.stack(ims[i:i + 64])); e = e / e.norm(dim=-1, keepdim=True)
            for f, p in zip(ok[i:i + 64], (100 * e @ T.T).softmax(-1).tolist()): out[os.path.basename(f)] = [round(x, 3) for x in p]
    res[os.path.basename(d)] = out
json.dump(res, open(f'{R}/ops/photoscore.json', 'w'), separators=(',', ':'))
print('keys', len(res))
