"""autotrim.py — прибирає світлі рамки й смуги з підписами навколо фото.
Для кожного краю: від краю вглиб (до 25%) шукаємо перше місце, звідки ≥6 рядків поспіль — «фото»
(>60% пікселів відрізняються від кольору краю). Усе до нього — рамка, якщо в середньому вона
переважно кольору краю (<35% відмінних пікселів; підпис у полі сюди вкладається). Край має бути світлим і однорідним."""
import numpy as np
from PIL import Image

def box(im, tol=30):
    a = np.asarray(im.convert('RGB')).astype(int); H, W, _ = a.shape
    def edge(get, n):
        e = get(0); bc = np.median(e, 0)
        if np.abs(e - bc).max(1).mean() > 20 or bc.mean() < 190: return 0
        lim = int(n * 0.13)
        fr = np.array([(np.abs(get(i) - bc).max(1) > tol).mean() for i in range(lim + 6)])
        for i in range(1, lim):
            if (fr[i:i + 6] > 0.6).all():
                return i if fr[:i].mean() < 0.35 and i <= n * 0.12 else 0
        return 0
    t = edge(lambda i: a[i], H); b = edge(lambda i: a[H - 1 - i], H)
    l = edge(lambda i: a[:, i], W); r = edge(lambda i: a[:, W - 1 - i], W)
    if t + b + l + r == 0: return None
    return (l, t, W - r, H - b)

def autotrim(im):
    b = box(im)
    return im.crop(b) if b else im
