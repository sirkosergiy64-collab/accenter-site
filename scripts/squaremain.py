"""squaremain.py [ART ...] — головне фото картки робить квадратним, не обрізаючи модель:
фото вписується цілком, а порожні поля заповнюються розмитим продовженням того ж фото.
Картки в каталозі показують квадрат (object-fit: cover), тож без цього в торшерів, люстр і крісел обрізалися верх/низ.
Квадратні фото пропускає (повторний запуск нічого не псує)."""
import json, sys, glob, os
from PIL import Image, ImageFilter, ImageEnhance
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def square(im, S=800):
    im = im.convert('RGB'); w, h = im.size
    if abs(w - h) <= max(w, h) * 0.03: return None
    bg = im.copy(); k = S / min(w, h); bg = bg.resize((round(w * k) + 1, round(h * k) + 1))
    bw, bh = bg.size; bg = bg.crop(((bw - S) // 2, (bh - S) // 2, (bw - S) // 2 + S, (bh - S) // 2 + S))
    bg = bg.filter(ImageFilter.GaussianBlur(28)); bg = ImageEnhance.Brightness(bg).enhance(0.92)
    k2 = S / max(w, h); fg = im.resize((round(w * k2), round(h * k2)), Image.LANCZOS)
    bg.paste(fg, ((S - fg.size[0]) // 2, (S - fg.size[1]) // 2)); return bg

arts = sys.argv[1:] or [d['a'] for d in json.load(open('catalog/data.json'))]
n = 0
for a in arts:
    f = f'catalog/img/{a}.jpg'
    if not os.path.exists(f): continue
    r = square(Image.open(f))
    if r: r.save(f, quality=86); n += 1
print('square', n)
