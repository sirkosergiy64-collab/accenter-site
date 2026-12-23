"""desctr.py — фото опису з 1688 з українськими написами (правило Сергія 23.12.2026).

Запускається лише в GitHub Actions (descphoto.yml). Вхід: розшифрований job (АРТ → desc: картинки опису)
і ops/desctr_list.txt (артикули). Для кожної моделі:
  1) картинки опису → панелі (довгі картинки ріжемо по білих смугах);
  2) tesseract знаходить рядки тексту (китайський/англійський);
  3) модель OpenRouter бачить панелі й рядки → яку панель брати, переклад кожного рядка українською
     («-» = стерти: бренд, серія, гасло; «=» = лишити: цифри й одиниці);
  4) стираємо текст (рівне тло — заливка, фото — inpaint), пишемо український, квадрат 1000×1000;
  5) дублі галереї (dHash проти фото, що вже в картці) і порожні панелі відкидаємо.
Вихід: ops/raw/desctr/АРТ/NN.jpg + _meta.json (лише кількості). Нічого з job (посилання, ціни) у лог і файли не йде.
Бюджет: стоп, коли витрачено BUDGET $ (usage.cost OpenRouter)."""
import json, os, sys, io, re, base64, time, urllib.request, urllib.error
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import pytesseract

K = os.environ['K'].strip(); MODEL = os.environ.get('MODEL', 'anthropic/claude-haiku-5.5')
BUDGET = float(os.environ.get('BUDGET', '1')); OUT = 'ops/raw/desctr'
R2 = 'https://pub-f0b7a707678b4368b5401dcab3609e1b.r2.dev/g/'
UA = {'User-Agent': 'Mozilla/5.0', 'Referer': 'https://www.1688.com/'}
FD = '/usr/share/fonts/opentype/inter/'
FONT = {w: (FD + f'Inter-{w}.otf' if os.path.exists(FD + f'Inter-{w}.otf') else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
        for w in ('Regular', 'Medium', 'SemiBold', 'Bold')}
spent = 0.0
CJK = re.compile(r'[\u3400-\u9fff\uff00-\uffef]')


def fetch(url, t=30):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t).read()


def img(url):
    try:
        return Image.open(io.BytesIO(fetch(url))).convert('RGB')
    except Exception:
        return None


def b64(im, side=640, q=75):
    im = im.copy(); im.thumbnail((side, side * 3)); o = io.BytesIO(); im.save(o, 'JPEG', quality=q)
    return 'data:image/jpeg;base64,' + base64.b64encode(o.getvalue()).decode()


def dhash(im):
    g = np.asarray(im.convert('L').resize((9, 8)), dtype=int)
    return (g[:, 1:] > g[:, :-1]).flatten()


def panels(im):
    """Ширина 1000. Ріжемо лише по широких однотонних смугах (≥ 24 рядки), потім склеюємо сусідні шматки,
    щоб панель була близька до квадрата (0,6–1,3 висоти до ширини). Смуги-обрізки відкидаємо."""
    w, h = im.size
    if w < 300 or h < 200: return []
    im = im.resize((1000, round(h * 1000 / w))); h = im.size[1]
    g = np.asarray(im.convert('L'), dtype=float)
    flat = g.std(axis=1) < 3
    cuts, run = [0], 0
    for y in range(h):
        run = run + 1 if flat[y] else 0
        if run == 24: cuts.append(y - 12)
    cuts.append(h)
    seg = [(a, b) for a, b in zip(cuts, cuts[1:]) if b - a > 40]
    out, cur = [], None
    for a, b in seg:
        if cur is None: cur = [a, b]
        elif b - cur[0] <= 1300: cur[1] = b
        else: out.append(cur); cur = [a, b]
    if cur: out.append(cur)
    res, sd = [], g.std(axis=1)
    while out:
        a, b = out.pop(0)
        if b - a > 1400:                                   # довга суцільна: ріжемо по найспокійнішому рядку в середній третині
            lo, hi = a + (b - a) // 3, a + 2 * (b - a) // 3
            y = lo + int(np.argmin(sd[lo:hi])); out[:0] = [(a, y), (y, b)]; continue
        if b - a >= 600: res.append(im.crop((0, a, 1000, b)))
    return res


def lines(p):
    """Рядки тексту tesseract (два проходи, psm 11 і 6): [{'b':(x0,y0,x1,y1),'t':текст}] з ієрогліфами або латиницею."""
    out = []
    for psm in (11, 6):
        for ln in _lines(p, psm):
            b = ln['b']
            if not any(_ov(b, o['b']) > 0.3 for o in out): out.append(ln)
    a = np.asarray(p).astype(int)
    for ln in out: ln['b'] = _grow(a, ln['b'])
    keep = []
    for ln in sorted(out, key=lambda l: -(l['b'][2] - l['b'][0])):   # після розширення рядки можуть злитися
        if not any(_ov(ln['b'], k['b']) > 0.5 for k in keep): keep.append(ln)
    return groups(keep)


def groups(L):
    """Рядки одного абзацу (один під одним, схожа висота, перекриття по x) → один блок {'b','t','parts':[рамки рядків]}."""
    L = sorted(L, key=lambda l: (l['b'][1], l['b'][0])); G = []
    for ln in L:
        b = ln['b']; h = b[3] - b[1]
        for g in G:
            lb = g['parts'][-1]; lh = lb[3] - lb[1]
            xo = max(0, min(b[2], lb[2]) - max(b[0], lb[0])) / max(1, min(b[2] - b[0], lb[2] - lb[0]))
            if 0 <= b[1] - lb[3] <= 1.1 * max(h, lh) and 0.65 < h / max(1, lh) < 1.5 and (xo > 0.4 or abs(b[0] - lb[0]) < 25):
                g['parts'].append(b); g['t'] += ' ' + ln['t']
                gb = g['b']; g['b'] = [min(gb[0], b[0]), min(gb[1], b[1]), max(gb[2], b[2]), max(gb[3], b[3])]; break
        else:
            G.append({'b': list(b), 't': ln['t'], 'parts': [list(b)]})
    return G


def _grow(a, b):
    """Добрати пропущені OCR ієрогліфи того ж рядка: розширюємо рамку, поки поруч є «чорнило» на рівному тлі."""
    x0, y0, x1, y1 = b; H, W = a.shape[:2]; h = max(8, y1 - y0)
    band = a[y0:y1]; rg = ring(a.astype(np.uint8), b); bg = np.median(rg, axis=0)
    if rg.std(axis=0).mean() >= 10: return b                      # тло — фото, не розширюємо
    ink = (np.abs(band - bg).sum(axis=2) > 120).any(axis=0)
    gap = int(h * 1.3)
    x = x0
    while x > 0 and ink[max(0, x - gap):x].any(): x = max(0, x - gap) + int(np.argmax(ink[max(0, x - gap):x]))
    nx0 = x; x = x1
    while x < W and ink[x:min(W, x + gap)].any(): x = x + int(np.nonzero(ink[x:min(W, x + gap)])[0][-1]) + 1
    nx1 = x
    if (nx1 - nx0) > 3 * (x1 - x0) + 200: return b                # з'їли б картинку — лишаємо як є
    return [nx0, y0, nx1, y1]


def _ov(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    s = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])) or 1
    return ix * iy / s


def residue(im, G):
    """Скільки ієрогліфів лишилось там, де був текст (решту фото не перевіряємо: tesseract «бачить» ієрогліфи у фактурах)."""
    a = np.asarray(im).copy(); m = np.zeros(a.shape[:2], bool)
    for g in G:
        x0, y0, x1, y1 = g['b']; m[max(0, y0 - 15):y1 + 15, max(0, x0 - 40):x1 + 40] = True
    a[~m] = 255
    d = pytesseract.image_to_data(Image.fromarray(a), lang='chi_sim', config='--psm 11', output_type=pytesseract.Output.DICT)
    return sum(len(CJK.findall(t)) for t, c in zip(d['text'], d['conf']) if float(c) > 55)


def _lines(p, psm):
    d = pytesseract.image_to_data(p, lang='chi_sim+eng', config=f'--psm {psm}', output_type=pytesseract.Output.DICT)
    grp = {}
    for i, t in enumerate(d['text']):
        t = t.strip()
        if not t or float(d['conf'][i]) < 45: continue
        k = (d['block_num'][i], d['par_num'][i], d['line_num'][i])
        x, y, ww, hh = d['left'][i], d['top'][i], d['width'][i], d['height'][i]
        g = grp.setdefault(k, {'b': [x, y, x + ww, y + hh], 't': []})
        b = g['b']; g['b'] = [min(b[0], x), min(b[1], y), max(b[2], x + ww), max(b[3], y + hh)]; g['t'].append(t)
    out = []
    for g in grp.values():
        t = ' '.join(g['t'])
        if CJK.search(t) or re.search(r'[A-Za-z]{3,}', t):
            out.append({'b': g['b'], 't': t})
    return out


PROMPT = """You prepare product photos for a Ukrainian premium furniture shop. Product: {cat} — {name}.
The images are panels from the factory's 1688 description page, numbered 0..{n}. For each panel, OCR found text lines (ids below, with OCR text — OCR may be imperfect, look at the image).
Return JSON {{"panels":[{{"i":0,"keep":true,"why":"..."}}...], "lines":{{"<id>":"<Ukrainian text>"}}}}.
keep=false for: custom-made / made-to-order / any-size / customisation offers, brand / series name slides, slogans or poetry only, company/factory info, certificates, shipping/payment/after-sale notes, QR codes, shop banners, price tables, other products, watermarked or very blurry panels.
keep=true for: size drawings, material/structure callouts, fabric/foam/frame/hardware details, colour options, product photos (with or without text).
For every line of a kept panel give the Ukrainian translation: short, natural, accurate, no new facts. Units: "cm"→"см", "mm"→"мм", "kg"→"кг". Never use the word "масив"/"масивний" (forbidden on the site): solid wood (实木) → "натуральне дерево".
"=" keeps the line exactly (pure numbers/sizes like 180cm, 1380MPa). "-" erases it (brand, series, factory, slogan, decoration text, factory model/article numbers like 9810-135, claims of Italian/European origin or "new arrival").
Never write brand names, series names, factory or shop names, 1688, prices, phone numbers, WeChat.
Lines: {lines}"""


QA = """Left: original panel from a Chinese factory page. Right: our version with Ukrainian text, for a premium furniture shop. Product: {name}.
Many panels have nothing to translate (only numbers, sx/dx, or no text): that is fine, keep them. Close-up detail shots, material/fabric/wood samples, size drawings and module diagrams are welcome.
Answer JSON {{"ok":true|false,"why":"..."}}. ok=false if ANY: Chinese characters remain; a Ukrainian label is wrong or sits on the wrong item compared with the original (e.g. colour names on wrong swatches, wrong numbers); texts overlap or are cut; the image is a strip of floor/sky/background or an unrelated scene (workshop, raw logs) with no product or detail; it shows a brand, logo, shop or factory name; it offers custom sizes/colours or made-to-order work; it shows a factory model/article number (like 9810-135) or claims Italian/European origin; it looks messy. ok=true only for a clean, accurate, good-looking catalog image."""


def qa(orig, out, name):
    W = 560; a = orig.copy(); a.thumbnail((W, W)); b = out.copy(); b.thumbnail((W, W))
    c = Image.new('RGB', (W * 2 + 10, max(a.size[1], b.size[1])), 'white'); c.paste(a, (0, 0)); c.paste(b, (W + 10, 0))
    for _ in range(2):
        r = ask([{'type': 'text', 'text': QA.format(name=name)}, {'type': 'image_url', 'image_url': {'url': b64(c, 1130)}}], 1500)
        if r == 'STOP': return r
        if r and 'ok' in r:
            if not r.get('ok'): print('  qa:', str(r.get('why', ''))[:140].replace('\n', ' '))
            return bool(r.get('ok'))
    return False


CROPQA = """Product: {name}. Is this image a clean catalog photo for a premium furniture shop gallery?
Answer JSON {{"ok":true|false,"why":"..."}}. ok=true only if: it shows the product whole, a clear detail of it, or the product in a real scene; there is no text, letters, numbers, logo, icon, watermark or arrow anywhere; the crop does not cut awkwardly through the main object; it is sharp. ok=false for background strips, fragments, collages with gaps, other products, or anything with text."""


def cleancrops(p, G, mx=2):
    """Фото без тексту, вирізані з панелі опису там, де переклад не вдався: смуги без рядків тексту, в них — суцільні ділянки фото."""
    a = np.asarray(p).astype(int); H, W = a.shape[:2]
    txt = np.zeros(H, bool)
    for g in G:
        x0, y0, x1, y1 = g['b']; txt[max(0, y0 - 14):min(H, y1 + 14)] = True
    edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]); bg = np.median(edge, axis=0)
    diff = np.abs(a - bg).sum(axis=2) > 30
    bands, y = [], 0
    while y < H:
        if txt[y]: y += 1; continue
        y1 = y
        while y1 < H and not txt[y1]: y1 += 1
        bands.append((y, y1)); y = y1
    out = []
    for b0, b1 in bands:
        if b1 - b0 < 500: continue
        col = diff[b0:b1].mean(axis=0) > 0.15; x = 0
        while x < W:
            if not col[x]: x += 1; continue
            x1 = x
            while x1 < W and (col[x1] or (x1 + 20 < W and col[x1:x1 + 20].any())): x1 += 1
            rows = diff[b0:b1, x:x1].mean(axis=1) > 0.15; rr = np.where(rows)[0]
            if len(rr):
                y0c, y1c = b0 + rr[0], b0 + rr[-1] + 1; w_, h_ = x1 - x, y1c - y0c
                if min(w_, h_) >= 500 and 0.6 <= w_ / h_ <= 1.7: out.append((w_ * h_, (x, y0c, x1, y1c)))
            x = x1 + 1
    return [p.crop(b) for _, b in sorted(out, reverse=True)[:mx]]


def cropqa(im, name):
    for _ in range(2):
        r = ask([{'type': 'text', 'text': CROPQA.format(name=name)}, {'type': 'image_url', 'image_url': {'url': b64(im, 640)}}], 800)
        if r == 'STOP': return r
        if r and 'ok' in r:
            if not r.get('ok'): print('  cropqa:', str(r.get('why', ''))[:120].replace('\n', ' '))
            return bool(r.get('ok'))
    return False


def ask(parts, maxtok=9000):
    global spent
    bd = {'model': MODEL, 'messages': [{'role': 'user', 'content': parts}], 'temperature': 0, 'max_tokens': maxtok,
          'response_format': {'type': 'json_object'}, 'usage': {'include': True}}
    rq = urllib.request.Request('https://openrouter.ai/api/v1/chat/completions', json.dumps(bd).encode(),
                                {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + K})
    for t in range(3):
        try:
            r = json.load(urllib.request.urlopen(rq, timeout=240)); break
        except urllib.error.HTTPError as e:
            print('http', e.code, flush=True)
            if e.code in (401, 402, 403): print('STOP: баланс/ключ'); return 'STOP'
            time.sleep(20 * (t + 1)); r = None
        except Exception as e:
            print('err', type(e).__name__); time.sleep(10); r = None
    if not r: return None
    spent += float((r.get('usage') or {}).get('cost') or 0)
    txt = (r['choices'][0]['message'].get('content') or '').strip()
    if txt.startswith('```'): txt = txt.strip('`').split('\n', 1)[1].rsplit('```', 1)[0]
    try:
        return json.loads(txt[txt.index('{'):txt.rindex('}') + 1])
    except Exception:
        print('parse fail', r['choices'][0].get('finish_reason'), len(txt)); return None


def ring(a, b, pad=6):
    x0, y0, x1, y1 = b; H, W = a.shape[:2]
    X0, Y0, X1, Y1 = max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)
    r = np.concatenate([a[Y0:y0, X0:X1].reshape(-1, 3), a[y1:Y1, X0:X1].reshape(-1, 3),
                        a[Y0:Y1, X0:x0].reshape(-1, 3), a[Y0:Y1, x1:X1].reshape(-1, 3)])
    return r if len(r) else a[y0:y1, x0:x1].reshape(-1, 3)


def fit(d, s, maxw, maxh, h1):
    """Шрифт від висоти рядка оригіналу вниз, поки абзац (з переносами) не влізе в maxw × maxh."""
    sz = max(12, int(h1 * 1.0))
    while sz >= 11:
        f = ImageFont.truetype(FONT['Medium'], sz); out, cur = [], ''
        for w in s.split():
            t = (cur + ' ' + w).strip()
            if cur and d.textlength(t, font=f) > maxw: out.append(cur); cur = w
            else: cur = t
        out.append(cur)
        if max(d.textlength(x, font=f) for x in out) <= maxw and len(out) * sz * 1.25 <= maxh: return f, out
        sz -= 1
    return f, out


def render(p, G, tr):
    a = np.asarray(p).copy(); H, W = a.shape[:2]
    jobs = []
    for i, g in enumerate(G):
        t = (tr.get(str(i)) or '').strip()
        if t == '=': continue
        if t in ('', '-') and len(CJK.findall(g['t'])) + len(re.findall(r'[A-Za-z]', g['t'])) < 3: continue   # шум OCR на фото — не чіпаємо
        cols, bgs = [], []
        for x0, y0, x1, y1 in g['parts']:
            x0, y0, x1, y1 = max(0, x0 - 3), max(0, y0 - 3), min(W, x1 + 3), min(H, y1 + 3)
            rg = ring(a, (x0, y0, x1, y1)); bg = np.median(rg, axis=0)
            box = a[y0:y1, x0:x1].astype(int); diff = np.abs(box - bg).sum(axis=2); ink = box[diff > 120]
            if len(ink): cols.append(np.median(ink, axis=0))
            bgs.append(rg.std(axis=0).mean())
            if rg.std(axis=0).mean() < 10:
                a[y0:y1, x0:x1] = bg.astype(np.uint8)
            else:
                m = np.zeros((H, W), np.uint8); m[y0:y1, x0:x1] = (diff > 90).astype(np.uint8) * 255
                m = cv2.dilate(m, np.ones((5, 5), np.uint8))
                a = cv2.cvtColor(cv2.inpaint(cv2.cvtColor(a, cv2.COLOR_RGB2BGR), m, 7, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB)
        col = tuple(int(v) for v in (np.median(cols, axis=0) if cols else (30, 30, 30)))
        if t and t != '-': jobs.append((g, t, col))
    im = Image.fromarray(a); d = ImageDraw.Draw(im)
    for g, t, col in jobs:
        x0, y0, x1, y1 = g['b']; h1 = max(b[3] - b[1] for b in g['parts']); cx = (x0 + x1) / 2
        left, right = x0 < W * 0.35, x1 > W * 0.65
        room = (W - 20 - x0) if left and not right else (x1 - 20) if right and not left else min(W - 20, 2 * min(cx, W - cx) - 20)
        maxw = min(room, max(x1 - x0, 0.5 * room))          # трохи ширше за оригінал, якщо є місце
        f, ls = fit(d, t, maxw, max(y1 - y0, h1) * 1.02, h1)
        lh = f.size * 1.25; y = y0 + max(0, (y1 - y0) - lh * len(ls)) / 2
        for s_ in ls:
            tw = d.textlength(s_, font=f)
            x = x0 if left and not right else (x1 - tw if right and not left else cx - tw / 2)
            d.text((max(10, min(W - 10 - tw, x)), y), s_, font=f, fill=col); y += lh
    return im


def square(im, G=(), S=1000):
    """Фото — обрізаємо до квадрата по центру (якщо текст не потрапляє в обріз); креслення/текст — поля кольору краю."""
    w, h = im.size; a = np.asarray(im)
    edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]); bg = np.median(edge, axis=0)
    plain = np.abs(edge.astype(int) - bg).sum(axis=1).mean() < 12
    r = h / w
    if not plain and 0.78 <= r <= 1.3:
        c = (h - w) // 2 if h > w else (w - h) // 2
        top, bot = (c, h - c) if h > w else (0, h)
        if h > w and all(g['b'][1] >= top and g['b'][3] <= bot for g in G):
            return im.crop((0, top, w, top + w)).resize((S, S), Image.LANCZOS)
        if w >= h:
            return im.crop((c, 0, c + h, h)).resize((S, S), Image.LANCZOS)
    cnv = Image.new('RGB', (S, S), tuple(int(v) for v in bg)); k = S / max(w, h)
    fg = im.resize((round(w * k), round(h * k)), Image.LANCZOS); cnv.paste(fg, ((S - fg.size[0]) // 2, (S - fg.size[1]) // 2))
    return cnv


def have_hashes(d):
    hs = []
    for i in range(1, (d.get('g') or 1) + 1):
        if d.get('gr'):
            gi = d.get('gi') or list(range(1, d['g'] + 1)); v = gi[i - 1]
            p = f'catalog/img/g/{d["a"]}/{v[1:]}.jpg' if isinstance(v, str) else None
            im = Image.open(p) if p and os.path.exists(p) else img(f'{R2}{d["a"]}/{v}.webp')
        else:
            p = f'catalog/img/g/{d["a"]}/{i}.jpg'; im = Image.open(p) if os.path.exists(p) else None
        if im: hs.append(dhash(im))
    return hs


def main():
    J = json.load(open(sys.argv[1])); IT = J['items']
    D = {d['a']: d for d in json.load(open('catalog/data.json', encoding='utf-8'))}
    arts = [x.strip() for x in open('ops/desctr_list.txt') if x.strip()]
    SH, NSH = int(os.environ.get('SHARD', '0')), int(os.environ.get('NSHARD', '1'))
    arts = arts[SH::NSH]                                   # паралельні частини: кожна бере свій кожен N-й артикул
    stat = {'arts': len(arts), 'nodesc': 0, 'done': 0, 'photos': 0}
    for a in arts:
        if spent >= BUDGET: print('STOP: бюджет', round(spent, 3)); break
        it, d = IT.get(a) or {}, D.get(a)
        urls = (it.get('desc') or [])[:30]
        if not d and urls:                               # картки ще немає (нові моделі): назва з завдання, без порівняння з галереєю
            d = {'a': a, 'n': it.get('n') or it.get('name') or 'модель', 'c': it.get('c') or 'Меблі'}
        if not d or not urls: stat['nodesc'] += 1; print(a, 'немає картинок опису'); continue
        P = [p for u in urls for im in [img(u)] if im for p in panels(im)][:24]
        if not P: stat['nodesc'] += 1; print(a, 'картинки не завантажились'); continue
        L = [lines(p) for p in P]
        ids, flat = {}, []
        for pi, ls in enumerate(L):
            for li, ln in enumerate(ls):
                k = len(flat); ids[k] = (pi, li); flat.append({'id': k, 'panel': pi, 'ocr': ln['t'][:80]})
        keep, tr, stop = set(), {}, False
        for c0 in range(0, len(P), 12):
            ch = range(c0, min(len(P), c0 + 12))
            fl = [x for x in flat if x['panel'] in ch]
            parts = [{'type': 'text', 'text': PROMPT.format(cat=d['c'], name=d['n'], n=len(P) - 1, lines=json.dumps(fl, ensure_ascii=False)[:7000])}]
            for pi in ch:
                parts += [{'type': 'text', 'text': f'Panel {pi}:'}, {'type': 'image_url', 'image_url': {'url': b64(P[pi], 560)}}]
            r = ask(parts)
            if r == 'STOP': stop = True; break
            if not r: continue
            keep |= {int(x.get('i', -1)) for x in r.get('panels', []) if x.get('keep')}
            tr.update(r.get('lines') or {})
        if stop: break
        if not keep: print(a, 'немає відповіді або нічого не взято'); continue
        old = have_hashes(d); os.makedirs(f'{OUT}/{a}', exist_ok=True); n = 0
        for pi, p in enumerate(P):
            if pi not in keep: continue
            loc = {str(li): tr.get(str(k), '-') for k, (q, li) in ids.items() if q == pi}
            rd = render(p, L[pi], loc); out = square(rd, L[pi])
            rz = residue(rd, L[pi]); q = None
            if rz > 1:                                   # лишились ієрогліфи — на сайт не йде (копія для перевірки)
                stat['residue'] = stat.get('residue', 0) + 1; out.save(f'{OUT}/{a}/rej_{pi:02d}_{rz}.jpg', quality=70)
            else:
                h = dhash(out)
                if any((h != o).sum() <= 8 for o in old): continue
                q = qa(p, out, d['n'])
                if q == 'STOP': stop = True; break
                if q:
                    old.append(h); n += 1; out.save(f'{OUT}/{a}/{n:02d}.jpg', quality=86); continue
                stat['qa'] = stat.get('qa', 0) + 1; out.save(f'{OUT}/{a}/qa_{pi:02d}.jpg', quality=70)
            for ci, cp in enumerate(cleancrops(p, L[pi])):   # переклад не вдався — беремо чисті фото з панелі без тексту
                if lines(cp): continue
                out = square(cp); h = dhash(out)
                if any((h != o).sum() <= 8 for o in old): continue
                q = cropqa(out, d['n'])
                if q == 'STOP': stop = True; break
                if not q: out.save(f'{OUT}/{a}/cq_{pi:02d}_{ci}.jpg', quality=70); continue
                old.append(h); n += 1; stat['crops'] = stat.get('crops', 0) + 1
                out.save(f'{OUT}/{a}/{n:02d}.jpg', quality=86)
            if stop: break
        json.dump({'panels': len(P), 'kept': n}, open(f'{OUT}/{a}/_meta.json', 'w'))
        if stop: break
        stat['done'] += 1; stat['photos'] += n
        print(a, 'панелей', len(P), 'взято моделлю', len(keep), 'фото', n, 'витрачено', round(spent, 3), flush=True)
    stat['spent'] = round(spent, 4); print('ПІДСУМОК', json.dumps(stat))
    json.dump(stat, open(f'{OUT}/_run_{SH}.json', 'w'))


if __name__ == '__main__':
    main()
