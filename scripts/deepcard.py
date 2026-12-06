"""deepcard.py — повна переробка картки за стандартом «Мілано» (OpenRouter, модель бачить картинки).
1) ФОТО: кандидати з R2 (ops/pv2r2/meta) → оцінка кожного фото → ops/pv2r2/gem/АРТ.json (далі apply_gem.py).
2) ОПИС: усі картинки опису зі сторінки 1688 (текст на них — головне джерело) + атрибути й варіанти →
   ops/deep/spec/АРТ.json {d, x, m, sp}: сухий максимальний список характеристик українською.
Вхід — зашифрований job (АРТ → атрибути, варіанти, картинки опису); на сайт не потрапляють посилання 1688, назви фабрик, ціни фабрики.
Бюджет: зупиняється, коли витрачено BUDGET $ (рахує usage.cost від OpenRouter)."""
import json, os, sys, io, base64, time, urllib.request, urllib.error, concurrent.futures as cf
from PIL import Image
K = os.environ['K'].strip(); MODEL = os.environ.get('MODEL', 'google/gemini-4-hydrogen')
BUDGET = float(os.environ.get('BUDGET', '5')); LIM = int(os.environ.get('LIMIT', '2000')); TEST = os.environ.get('TEST')
R2 = 'https://pub-f0b7a707678b4368b5401dcab3609e1b.r2.dev/g/'; SITE = 'https://accenter.agency/catalog/img/'
J = json.load(open(sys.argv[1])); ORDER = J['order']; ITEMS = J['items']
D = {d['a']: d for d in json.load(open('catalog/data.json', encoding='utf-8'))}
os.makedirs('ops/deep/spec', exist_ok=True); os.makedirs('ops/pv2r2/gem', exist_ok=True); os.makedirs('ops/pv2r2/main', exist_ok=True)
UA = {'User-Agent': 'Mozilla/5.0', 'Referer': 'https://www.1688.com/'}
spent = 0.0
def fetch(url, t=30): return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t).read()
def b64(im, q=78):
    o = io.BytesIO(); im.save(o, 'JPEG', quality=q); return 'data:image/jpeg;base64,' + base64.b64encode(o.getvalue()).decode()
def thumb(url, side=640):
    try: im = Image.open(io.BytesIO(fetch(url))).convert('RGB'); im.thumbnail((side, side)); return b64(im)
    except Exception: return None
def tiles(url):
    try: im = Image.open(io.BytesIO(fetch(url))).convert('RGB')
    except Exception: return []
    w, h = im.size
    if w < 200 or h < 120: return []
    if w > 640: im = im.resize((640, int(h * 640 / w))); w, h = im.size
    return [b64(im.crop((0, y, w, min(h, y + 900))), 72) for y in range(0, h, 900) if min(h, y + 900) - y > 80]
def ask(parts, maxtok=4000):
    global spent
    body = json.dumps({'model': MODEL, 'messages': [{'role': 'user', 'content': parts}], 'temperature': 0, 'max_tokens': maxtok,
                       'response_format': {'type': 'json_object'}, 'usage': {'include': True}}).encode()
    rq = urllib.request.Request('https://openrouter.ai/api/v1/chat/completions', body, {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + K})
    for t in range(3):
        try:
            r = json.load(urllib.request.urlopen(rq, timeout=240)); break
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:300]; print('http', e.code, msg[:200], flush=True)
            if e.code in (402, 401, 403): print('STOP: баланс/ключ'); sys.exit(0)
            time.sleep(20 * (t + 1)); r = None
        except Exception as e: print('err', e); time.sleep(10); r = None
    if not r: return None
    spent += float((r.get('usage') or {}).get('cost') or 0)
    txt = r['choices'][0]['message']['content'].strip()
    if txt.startswith('```'): txt = txt.strip('`').split('\n', 1)[1].rsplit('```', 1)[0]
    try: return json.loads(txt)
    except Exception:
        try: return json.loads(txt[txt.index('{'):txt.rindex('}') + 1])
        except Exception:
            print('parse fail', r['choices'][0].get('finish_reason'), (r.get('usage') or {}).get('completion_tokens'), repr(txt[:400]), '...', repr(txt[-200:])); return None

PHOTO = """You check product photos for a premium furniture shop catalog.
Product: {cat} — {name}. Image 0 is the current reference photo of THIS product (may be imperfect). Images 1..{n} are candidates.
Return JSON {{"res":[...]}} with one object per candidate: "i" (index), "same" (same product model; other colour/size of same model is OK),
"text" (any printed text overlay, Chinese characters, brand/shop name, slogan, price, watermark or logo visible; a pure dimension drawing with only numbers = false; decor posters/books in the room = false),
"fragment" (awkward crop, product cut off, mostly wall/floor, collage strip, distorted), "scene" (whole product in a real interior),
"detail" (useful close-up of material, finish, hardware, open drawer/door, mechanism), "quality" (1-5 for a premium shop)."""

SPEC = """You write the technical specification of ONE product for a premium Ukrainian furniture/lighting shop (prices 100–200k UAH).
Product category: {cat}. Current shop name: {name}. Current short line: {d}.
Sources: (1) seller attributes: {attrs}; (2) variants: {sku}; (3) the attached images = the full product description page of the factory (Chinese text on images is the main source: materials, board/core, thickness, E0/E1 and formaldehyde, veneer species, coating/paint layers, hardware brand-free description, drawers/doors, rails, soft-close, push-open, mechanisms, legs, tabletop, back panel, weight, packaging, tests, certificates, dimensions of every size, lighting: power W, lumen, colour temperature K, dimming, IP, cable length, bulb base; sofas: frame, springs, foam density, fabric, removable covers; bathtubs: material, volume, drain).
Current shop spec (may be thin or partly wrong): {cur}.
Write in UKRAINIAN. Use ONLY facts visible in the sources — never invent; if two sources conflict prefer the images; estimates only with "≈". Translate all Chinese.
FORBIDDEN: the word "масив" (write "натуральне дерево" / "фанера з натурального дерева"), brand names, designer names, factory/shop names, prices, 1688, any URLs, marketing hype.
Return JSON: {{"d": short subtitle ≤ 70 chars (key features, lowercase start),
"x": ONE dry sentence ≤ 160 chars describing what it is and its key material,
"m": [main materials, 1-4 short items],
"sp": [[label, value], ...] — as many rows as the sources support (target 12-25), labels like Розміри/Довжина/Глибина/Висота/Допуск розмірів/Корпус/Серцевина плити/Товщина плити/Клас плити/Облицювання/Покриття/Фасади/Шухляди/Двері/Напрямні/Відкривання/Ніжки/Стільниця/Задня стінка/Фурнітура/Механізм/Каркас/Наповнення/Оббивка/Потужність/Світловий потік/Колірна температура/Димування/Захист IP/Цоколь/Висота підвісу/Матеріал/Об'єм/Вага/Пакування/Екологічність/Сертифікати/Колір/Варіанти; values concise, all sizes listed}}"""

done = 0; t0 = time.time()
for a in ORDER:
    if done >= LIM or spent >= BUDGET: break
    if a not in D: continue
    did = False
    # 1) фото
    if not os.path.exists(f'ops/pv2r2/gem/{a}.json') and os.path.exists(f'ops/pv2r2/meta/{a}.json'):
        meta = json.load(open(f'ops/pv2r2/meta/{a}.json'))
        if meta:
            ref = thumb(SITE + urllib.request.quote(a) + '.jpg', 448)
            with cf.ThreadPoolExecutor(8) as ex: cands = list(zip([m[0] for m in meta], ex.map(lambda m: thumb(f'{R2}{urllib.request.quote(a)}/{m[0]}.webp', 448), meta)))
            parts = [{'type': 'text', 'text': PHOTO.format(cat=D[a]['c'], name=D[a]['n'], n=len(cands))}]
            if ref: parts += [{'type': 'text', 'text': 'Image 0:'}, {'type': 'image_url', 'image_url': {'url': ref}}]
            for k, (n, b) in enumerate(cands, 1):
                if b: parts += [{'type': 'text', 'text': f'Image {k}:'}, {'type': 'image_url', 'image_url': {'url': b}}]
            r = ask(parts, 2500)
            if r and isinstance(r.get('res'), list):
                res = r['res']
                for x in res: x['file'] = cands[x['i'] - 1][0] if isinstance(x.get('i'), int) and 1 <= x['i'] <= len(cands) else None
                ok = [x for x in res if x.get('file') and x.get('same') and not x.get('text') and not x.get('fragment') and (x.get('quality') or 0) >= 3]
                ok.sort(key=lambda x: (not x.get('scene'), bool(x.get('detail')), -(x.get('quality') or 0)))
                keep = [x['file'] for x in ok]
                if keep:
                    try:
                        im = Image.open(io.BytesIO(fetch(f'{R2}{urllib.request.quote(a)}/{keep[0]}.webp'))).convert('RGB'); im.thumbnail((800, 800)); im.save(f'ops/pv2r2/main/{a}.jpg', quality=85)
                    except Exception as e: print('main', a, e)
                json.dump({'res': res, 'keep': keep, 'by': 'or'}, open(f'ops/pv2r2/gem/{a}.json', 'w')); did = True
    # 2) опис
    it = ITEMS.get(a)
    if it and not os.path.exists(f'ops/deep/spec/{a}.json'):
        with cf.ThreadPoolExecutor(8) as ex: tl = [t for ts in ex.map(tiles, it.get('desc', [])[:30]) for t in ts][:26]
        if tl:
            d = D[a]; cur = d.get('sp') or []
            parts = [{'type': 'text', 'text': SPEC.format(cat=d['c'], name=d['n'], d=d.get('d', ''), attrs=json.dumps(it.get('attrs') or {}, ensure_ascii=False)[:2500],
                                                         sku=json.dumps(it.get('sku') or [], ensure_ascii=False)[:1500], cur=json.dumps(cur, ensure_ascii=False)[:2000])}]
            parts += [{'type': 'image_url', 'image_url': {'url': t}} for t in tl]
            r = ask(parts, 8000)
            if r and not (isinstance(r.get('sp'), list) and len(r['sp']) >= 4): print('spec bad', a, json.dumps(r, ensure_ascii=False)[:400])
            if r and isinstance(r.get('sp'), list) and len(r['sp']) >= 4:
                json.dump({'d': r.get('d'), 'x': r.get('x'), 'm': r.get('m'), 'sp': r['sp'], 'n_img': len(tl)}, open(f'ops/deep/spec/{a}.json', 'w'), ensure_ascii=False, indent=0); did = True
    if did:
        done += 1; print(a, f'${spent:.3f}', f'{time.time() - t0:.0f}s', flush=True)
    if TEST and done >= int(TEST): break
json.dump({'spent': round(spent, 4), 'done': done, 'model': MODEL}, open('ops/deep/last_run.json', 'w'))
print('DONE', done, 'spent', round(spent, 3))
