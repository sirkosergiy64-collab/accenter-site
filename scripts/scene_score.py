"""Яке фото ставити головним: CLIP оцінює, чи це інтер'єр (а не білий фон, креслення, крупний план, цех).
Запускає .github/workflows/scene.yml. Вихід: ops/scene.json {АРТ: {"c": p_картки, "g": [p...]}} — імовірність «інтер'єр»."""
import json, os, glob
import torch, open_clip
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
model, _, prep = open_clip.create_model_and_transforms('ViT-B-32', pretrained='laion2b_s34b_b79k'); model.eval()
tok = open_clip.get_tokenizer('ViT-B-32'); torch.set_num_threads(os.cpu_count() or 2)
P = ['a photo of furniture or a lamp in a beautifully decorated room interior',
     'a stylish living room interior with furniture and decor',
     'a product photo on a plain white background',
     'a technical dimension drawing with measurements and text',
     'a close-up detail photo of a material or hardware',
     'an image with large chinese text and labels',
     'furniture in a factory workshop or warehouse']
NI = 2   # перші NI підказок — «інтер'єр»
with torch.no_grad():
    T = model.encode_text(tok(P)); T = T / T.norm(dim=-1, keepdim=True)
def score(paths):
    out = []
    with torch.no_grad():
        for i in range(0, len(paths), 64):
            x = torch.stack([prep(Image.open(p).convert('RGB')) for p in paths[i:i + 64]])
            e = model.encode_image(x); e = e / e.norm(dim=-1, keepdim=True)
            pr = (100 * e @ T.T).softmax(-1)
            out += pr[:, :NI].sum(-1).tolist()
    return out
key = lambda p: int(os.path.basename(p)[:-4])
res = {}
for card in sorted(glob.glob(f'{R}/catalog/img/*.jpg')):
    a = os.path.basename(card)[:-4]
    g = sorted(glob.glob(f'{R}/catalog/img/g/{a}/*.jpg'), key=key)
    s = score([card] + g)
    res[a] = {'c': round(s[0], 3), 'g': [round(x, 3) for x in s[1:]]}
json.dump(res, open(f'{R}/ops/scene.json', 'w'), separators=(',', ':'))
print('models', len(res))
