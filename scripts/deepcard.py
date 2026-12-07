"""deepcard.py — повна переробка картки за стандартом «Мілано» (OpenRouter, модель бачить картинки).
1) ФОТО: кандидати з R2 (ops/pv2r2/meta) → оцінка кожного фото → ops/pv2r2/gem/АРТ.json (далі apply_gem.py).
2) ОПИС: усі картинки опису зі сторінки 1688 (текст на них — головне джерело) + атрибути й варіанти →
   ops/deep/spec/АРТ.json {d, x, m, sp}: сухий максимальний список характеристик українською.
Вхід — зашифрований job (АРТ → атрибути, варіанти, картинки опису); на сайт не потрапляють посилання 1688, назви фабрик, ціни фабрики.
Бюджет: зупиняється, коли витрачено BUDGET $ (рахує usage.cost від OpenRouter)."""
import json, os, sys, io, base64, time, urllib.request, urllib.error, concurrent.futures as cf
from PIL import Image
GEM = os.environ.get('PROVIDER') == 'gemini'
K = (os.environ.get('GK') if GEM else os.environ['K']).strip(); MODEL = os.environ.get('MODEL', 'google/gemini-4-hydrogen')
BUDGET = float(os.environ.get('BUDGET', '5')); LIM = int(os.environ.get('LIMIT', '2000')); TEST = os.environ.get('TEST')
R2 = 'https://pub-f0b7a707678b4368b5401dcab3609e1b.r2.dev/g/'; SITE = 'https://accenter.agency/catalog/img/'
J = json.load(open(sys.argv[1])); ORDER = J['order']; ITEMS = J['items']
D = {d['a']: d for d in json.load(open('catalog/data.json', encoding='utf-8'))}
os.makedirs('ops/deep/spec', exist_ok=True); os.makedirs('ops/pv2r2/gem', exist_ok=True); os.makedirs('ops/pv2r2/main', exist_ok=True)
UA = {'User-Agent': 'Mozilla/5.0', 'Referer': 'https://www.1688.com/'}
spent = 0.0
def finish():
    os.makedirs('ops/deep/spec', exist_ok=True); json.dump({'spent': round(spent, 4), 'done': globals().get('done', 0), 'model': MODEL}, open(f"ops/deep/spec/_run{os.environ.get('SHARD','0')}.json", 'w'))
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
    bd = {'model': MODEL, 'messages': [{'role': 'user', 'content': parts}], 'temperature': 0, 'max_tokens': maxtok, 'response_format': {'type': 'json_object'}}
    if not GEM: bd['usage'] = {'include': True}
    url = 'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions' if GEM else 'https://openrouter.ai/api/v1/chat/completions'
    rq = urllib.request.Request(url, json.dumps(bd).encode(), {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + K})
    for t in range(3):
        try:
            r = json.load(urllib.request.urlopen(rq, timeout=240)); break
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:300]; print('http', e.code, msg[:200], flush=True)
            if e.code in (402, 401, 403) or (GEM and e.code == 429 and ('day' in msg.lower() or 'quota' in msg.lower())): print('STOP: баланс/ключ/ліміт'); finish(); sys.exit(0)
            time.sleep(20 * (t + 1)); r = None
        except Exception as e: print('err', e); time.sleep(10); r = None
    if not r: return None
    spent += float((r.get('usage') or {}).get('cost') or 0)
    try: txt = (r['choices'][0]['message'].get('content') or '').strip()
    except Exception: txt = ''
    if not txt: print('empty reply'); return None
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
FORBIDDEN: the word "масив" (write "натуральне дерево" / "фанера з натурального дерева"); ANY Chinese characters in the output (translate everything, no originals in brackets); brand names, designer names, factory/shop names, prices, 1688, URLs, marketing hype.
NEVER include the seller's service terms — our shop has its own: no delivery/shipping, lifting to the floor, installation/assembly service, warranty/guarantee, after-sales, payment, MOQ, "for whom", room/space, style, product type rows.
Glossary: 岩板 = керамограніт; 实木 = натуральне дерево; 多层板/多层实木板 = багатошарова фанера з натурального дерева; 颗粒板 = ДСП; 密度板 = МДФ; 欧松板 = OSB; 烤漆 = емаль з запіканням; 钢琴烤漆 = глянцева емаль; 钢化玻璃 = загартоване скло; 不锈钢 = нержавіюча сталь; 碳钢 = вуглецева сталь; 铝合金 = алюміній; 黄铜 = латунь; 科技布 = технотканина; 雪尼尔 = шеніл; 头层牛皮 = натуральна шкіра; 海绵 = піна; 乳胶 = латекс; 阻尼 = з доводчиком; 反弹 = натиском (push-open).
Write correct Ukrainian (Cyrillic only, no Latin letters inside Ukrainian words; units: см, мм, кг, Вт, лм, K).
Return JSON: {{"d": short subtitle ≤ 70 chars (key features, lowercase start),
"x": ONE dry sentence ≤ 160 chars describing what it is and its key material,
"m": [main materials, 1-4 short items],
"sp": [[label, value], ...] — as many rows as the sources support (target 12-25), labels like Розміри/Довжина/Глибина/Висота/Допуск розмірів/Корпус/Серцевина плити/Товщина плити/Клас плити/Облицювання/Покриття/Фасади/Шухляди/Двері/Напрямні/Відкривання/Ніжки/Стільниця/Задня стінка/Фурнітура/Механізм/Каркас/Наповнення/Оббивка/Потужність/Світловий потік/Колірна температура/Димування/Захист IP/Цоколь/Висота підвісу/Матеріал/Об'єм/Вага/Пакування/Екологічність/Сертифікати/Колір/Варіанти; values concise, all sizes listed}}"""

import re
CJK = re.compile(r'\s*[（(][^)）]*[\u3400-\u9fff][^)）]*[)）]|[\u3000-\u303f\u3400-\u9fff\uff00-\uffef]+')
BADL = re.compile(r'^(тип|простір|приміщення|стиль|для кого|призначення|гарантія|доставка|встановлення|монтаж|збирання|оплата|ціна|сервіс|післяпродаж|обслуговування|мінімальне замовлення)', re.I)
BADV = re.compile(r'доставк|на поверх|гаранті|безкоштовн|монтаж включ|встановлення включ|післяпродаж|1688|淘宝', re.I)
def cl(t): return re.sub(r'\s{2,}', ' ', CJK.sub('', str(t or ''))).strip(' ;,')
def clean(r):
    sp = []
    for row in r.get('sp') or []:
        if not (isinstance(row, list) and len(row) == 2): continue
        k, v = cl(row[0]), cl(row[1])
        if not k or not v or BADL.search(k) or BADV.search(v): continue
        v = re.sub(r'(?i)\bмасив\w*', 'натуральне дерево', v); sp.append([k, v])
    r['sp'] = sp; r['d'] = cl(r.get('d')); r['x'] = re.sub(r'(?i)\bмасив\w*', 'натуральне дерево', cl(r.get('x')))
    r['m'] = [cl(x) for x in (r.get('m') or []) if cl(x)][:4]
    return r
done = 0; t0 = time.time()
SH = int(os.environ.get('SHARD', '0')); NSH = int(os.environ.get('SHARDS', '1'))
ORDER = [a for i, a in enumerate(ORDER) if i % NSH == SH]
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
                r = clean(r)
                json.dump({'d': r.get('d'), 'x': r.get('x'), 'm': r.get('m'), 'sp': r['sp'], 'n_img': len(tl)}, open(f'ops/deep/spec/{a}.json', 'w'), ensure_ascii=False, indent=0); did = True
    if did:
        done += 1; print(a, f'${spent:.3f}', f'{time.time() - t0:.0f}s', flush=True)
    if TEST and done >= int(TEST): break
finish()
def _x(): pass
os.makedirs('ops/deep/spec', exist_ok=True); json.dump({'spent': round(spent, 4), 'done': done, 'model': MODEL}, open(f'ops/deep/spec/_run{SH}.json', 'w'))
print('DONE', done, 'spent', round(spent, 3))
