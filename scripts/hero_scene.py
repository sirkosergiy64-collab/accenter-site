"""Генерує сцену для головної: інтер'єр з 5–6 моделей каталогу + координати міток.
Запуск у GitHub Actions (workflow hero.yml) за ops/hero.req:
{"variants":[{"slug":"living","style":"living","items":[{"a":"SF-01010","n":"Диван Фаджо","c":"Диван","s":"240 см"}, ...]}]}
Результат: assets/hero/<slug>.jpg і assets/hero/<slug>.json ({"items":[...], "boxes":[{"i":1,"box":[ymin,xmin,ymax,xmax]}]})."""
import base64, io, json, os, sys, urllib.request
from PIL import Image
U = open('ops/viz_url.txt').read().strip()
H = {'Content-Type': 'application/json', 'Origin': 'https://accenter.agency', 'User-Agent': 'Mozilla/5.0 (accenter-hero)'}

def post(url, body, timeout=240):
    r = urllib.request.Request(url, data=json.dumps(body).encode(), headers=H)
    try:
        return json.load(urllib.request.urlopen(r, timeout=timeout))
    except urllib.error.HTTPError as e:
        print('HTTP', e.code, e.read()[:400]); return None

def image_of(j):
    for o in (j.get('data') or []):
        if o.get('b64_json'): return base64.b64decode(o['b64_json'])
        if o.get('url', '').startswith('data:'): return base64.b64decode(o['url'].split(',', 1)[1])
        if o.get('url'): return urllib.request.urlopen(o['url']).read()
    for c in (j.get('candidates') or []):
        for p in c.get('content', {}).get('parts', []):
            d = p.get('inlineData') or p.get('inline_data')
            if d: return base64.b64decode(d['data'])
    print('no image in', json.dumps(j)[:400]); return None

def main():
    req = json.load(open('ops/hero.req'))
    os.makedirs('assets/hero', exist_ok=True)
    for v in req['variants']:
        j = post(U, {'items': v['items'], 'style': v.get('style', 'living')})
        if not j: continue
        raw = image_of(j)
        if not raw: continue
        im = Image.open(io.BytesIO(raw)).convert('RGB')
        im.save(f"assets/hero/{v['slug']}.jpg", quality=88)
        sm = im.copy(); sm.thumbnail((640, 640)); b = io.BytesIO(); sm.save(b, 'JPEG', quality=80)
        loc = post(U + '/locate', {'img': 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode(), 'items': [{'n': x['n'], 'c': x['c']} for x in v['items']]}, 120) or {}
        json.dump({'items': v['items'], 'boxes': loc.get('boxes', []), 'size': im.size}, open(f"assets/hero/{v['slug']}.json", 'w'), ensure_ascii=False)
        print(v['slug'], im.size, len(loc.get('boxes', [])))

if __name__ == '__main__': main()
