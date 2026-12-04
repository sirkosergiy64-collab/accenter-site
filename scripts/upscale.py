"""Покращення фото нейромережею Real-ESRGAN (домальовує текстуру) → до 1200 px.
ops/upscale.req: {"globs": [...], "min": 1000, "src_small": {файл: коефіцієнт}}
src_small — фото, які вже були «роздуті» з малого оригіналу: спершу повертаємо справжній розмір, потім ×4."""
import json, glob, numpy as np, torch
from PIL import Image, ImageFilter
from spandrel import ModelLoader
torch.set_num_threads(4)
req = json.load(open('ops/upscale.req'))
MIN = req.get('min', 1000)
model = ModelLoader().load_from_file('/tmp/sr/RealESRGAN_x4plus.pth').eval()
def sr(img):
    x = torch.from_numpy(np.asarray(img).astype(np.float32) / 255).permute(2, 0, 1)[None]
    T, P = 256, 16; _, _, h, w = x.shape; out = torch.zeros(1, 3, h * 4, w * 4)
    with torch.inference_mode():
        for y0 in range(0, h, T):
            for x0 in range(0, w, T):
                ys, xs = max(0, y0 - P), max(0, x0 - P); ye, xe = min(h, y0 + T + P), min(w, x0 + T + P)
                o = model(x[:, :, ys:ye, xs:xe]).clamp(0, 1)
                oy, ox = (y0 - ys) * 4, (x0 - xs) * 4; th, tw = min(T, h - y0) * 4, min(T, w - x0) * 4
                out[:, :, y0 * 4:y0 * 4 + th, x0 * 4:x0 * 4 + tw] = o[:, :, oy:oy + th, ox:ox + tw]
    return Image.fromarray((out[0].permute(1, 2, 0).numpy() * 255).round().astype(np.uint8))
files = sorted({f for g in req['globs'] for f in glob.glob(g)})
n = 0
for f in files:
    im = Image.open(f).convert('RGB'); w, h = im.size
    k = req.get('src_small', {}).get(f)
    if max(w, h) >= MIN and not k: continue
    if k: im = im.resize((round(w * k), round(h * k)), Image.LANCZOS)
    if max(im.size) > 600: im.thumbnail((600, 600), Image.LANCZOS)   # швидкість на CPU; результат ×4 однаково > 1200
    p = sr(im); p.thumbnail((1200, 1200), Image.LANCZOS)
    p.save(f, quality=90, optimize=True, progressive=True); n += 1
    print(f, (w, h), '→', p.size, flush=True)
print('покращено', n, 'з', len(files))
