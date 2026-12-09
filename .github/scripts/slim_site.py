"""Зменшує копію сайту перед публікацією на GitHub Pages (ліміт 1 ГБ).
Оригінали в репозиторії не змінюються: працює лише з /tmp/site.
1) прибирає фото моделей, яких уже немає в catalog/data.json;
2) перестискає JPEG понад 25 КБ (макс. 1100 px, якість 64), якщо так менше."""
import io, json, os, re, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
def shrink(p):
    try:
        o = os.path.getsize(p)
        if o < 25000: return 0
        im = Image.open(p).convert('RGB'); im.thumbnail((1100, 1100))
        b = io.BytesIO(); im.save(b, 'JPEG', quality=64, optimize=True, progressive=True)
        if len(b.getvalue()) < o:
            open(p, 'wb').write(b.getvalue()); return o - len(b.getvalue())
    except Exception: pass
    return 0
def main():
    R = sys.argv[1]
    live = {x['a'] for x in json.load(open(os.path.join(R, 'catalog/data.json'), encoding='utf-8'))}
    img = os.path.join(R, 'catalog/img')
    rm = 0
    for f in os.listdir(img):
        if f.endswith('.jpg') and f[:-4] not in live:
            os.remove(os.path.join(img, f)); rm += 1
    g = os.path.join(img, 'g')
    if os.path.isdir(g):
        import shutil
        for a in os.listdir(g):
            if a not in live:
                p = os.path.join(g, a)
                shutil.rmtree(p) if os.path.isdir(p) else os.remove(p); rm += 1
    files = [os.path.join(r, f) for r, _, F in os.walk(R) for f in F if f.lower().endswith(('.jpg', '.jpeg'))]
    with ProcessPoolExecutor() as ex:
        saved = sum(ex.map(shrink, files, chunksize=64))
    print(f'removed {rm} orphan entries, saved {saved/1e6:.0f} MB on {len(files)} jpgs')

if __name__ == '__main__':
    main()
