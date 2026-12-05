"""Інтер'єрна сцена з наших моделей для Telegram-поста (GitHub Actions, workflow tgscene.yml).
Вхід ops/tgscene.req: {"n":52,"style":"living","items":[{"a":"SF-01030","n":"Диван Велла","c":"sofa","s":"280 см"}, ...]}
Вихід: assets/tg/scene-<n>.jpg (або ops/tgscene.err з причиною)."""
import base64, io, json, os, sys, urllib.request
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from hero_scene import post, image_of, U

def main():
    req = json.load(open('ops/tgscene.req'))
    os.makedirs('assets/tg', exist_ok=True)
    err = 'no response'
    for attempt in range(2):
        j = post(U, {'items': req['items'], 'style': req.get('style', 'living')}, 300)
        raw = image_of(j) if j else None
        if raw:
            im = Image.open(io.BytesIO(raw)).convert('RGB')
            if min(im.size) < 700:
                im = im.resize((round(im.size[0] * 700 / min(im.size)), round(im.size[1] * 700 / min(im.size))), Image.LANCZOS)
            im.save(f"assets/tg/scene-{req['n']}.jpg", quality=90)
            print('ok', im.size); return
        err = json.dumps(j)[:300] if j else 'http error'
    open('ops/tgscene.err', 'w').write(f"{req['n']}: {err}\n")

if __name__ == '__main__':
    main()
