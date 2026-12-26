"""Наступний пост для Telegram-каналу @accentr_home.

python3 scripts/tg_next.py            -> JSON з типом поста й матеріалами
python3 scripts/tg_next.py --record ID TYPE [KEY] [TOPIC]
python3 scripts/tg_next.py --bad KEY [KEY…]
                                     -> фото моделі з ієрогліфами/логотипами: більше не пропонувати
                                     -> дописати опублікований пост у ops/tg-log.json

Правила черги (номер поста N = кількість записів у журналі + 1):
  N % 10 == 0 -> tech   (доставка, упаковка, перевірка якості, оплата…)
  N % 5  == 0 -> trend  (тренди, виставки, матеріали, зручність, технології)
  інакше       -> problem / model / collage / expert / category / problem / model / designers по колу
  Сергій 07.12: контент для різних станів аудиторії (поле stage): помітити проблему (problem),
  показати рішення (category, collage, trend), довести компетентність (expert, tech),
  чітка пропозиція (model, designers); news — пізнавальне.
  model  — категорії строго по черзі CAT_ORDER (Сергій 05.12: «не тільки дивани»)
  collage — композиція 3–4 товарів різних категорій в одному стилі (картинка
            генерується в assets/tg/, прямі посилання на кожен товар)
"""
import json, os, random, sys, datetime, importlib.util

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://accenter.agency'
LOG = os.path.join(ROOT, 'ops', 'tg-log.json')
# Фото з китайськими ієрогліфами, логотипами чи вотермарками — не публікуємо (Сергій 30.11)
BAD = os.path.join(ROOT, 'ops', 'tg-bad-photos.json')

def load_bad():
    try:
        return set(json.load(open(BAD, encoding='utf-8')))
    except FileNotFoundError:
        return set()

def load_log():
    try:
        return json.load(open(LOG, encoding='utf-8'))
    except FileNotFoundError:
        return []

def seo_pages():
    spec = importlib.util.spec_from_file_location('seo', os.path.join(ROOT, 'scripts', 'seo.py'))
    src = open(spec.origin, encoding='utf-8').read()
    ns = {}
    start = src.index('PAGES = ['); end = src.index(']\n', start) + 2
    exec(src[start:end], ns)
    return [(p[0], p[1], p[2]) for p in ns['PAGES']]

TECH = [
    'Перевірка якості на складі в Гуанчжоу: комплектація, сколи, відповідність замовленню; фото й відео перед відправкою',
    'Упаковка: камінь, скло й дзеркала їдуть у посиленій упаковці з дерев\'яною обрешіткою',
    'Що входить у ціну під ключ: доставка по Китаю, перевірка, упаковка, море, розмитнення, доставка до Львова',
    'Етапи замовлення: розрахунок, передоплата 50%, виготовлення, склад, перевірка, море, Львів, перевізник',
    'Оплата в гривнях, безготівково на рахунок ФОП',
    'Скільки триває доставка: залізницею 30–40 днів або морем 2–2,5 місяця дешевше плюс обробка замовлення, зазвичай до 3 тижнів',
    'Вологість дерева: чому недосушене дерево деформується в гарячому контейнері і навіщо перевіряти це до відправки',
    'Кілька фабрик в одному замовленні: збираємо все на складі в одну партію',
    'Доставка по Україні: зі Львова Новою поштою або іншим перевізником за тарифом перевізника; підйом на поверх — окремо',
    'Виготовлення під проєкт: змінюємо розмір, колір і оздоблення моделі',
]
TREND = [
    'Новини меблевих виставок (Salone del Mobile, Maison&Objet, Design Shanghai, CIFF Guangzhou тощо): що показали',
    'Тренд сезону в інтер\'єрі: кольори, форми, текстури',
    'Матеріали, що зараз у моді: травертин, кап, рифлене дерево, метал, букле',
    'Зручність і ергономіка: як обрати висоту столу, глибину консолі, розміри приліжкової тумби',
    'Технологічність меблів: доводчики, приховані ручки, стійкі покриття, догляд за каменем',
    'Стилі: італійський мінімалізм, світла розкіш, вінтаж, ваб-сабі — як поєднувати',
    'Як підібрати меблі під розмір кімнати й не перевантажити простір',
    'Колір року та як вписати його в інтер\'єр через меблі й декор',
]

# Сергій 03.12: хоча б раз на день — пізнавальний пост-новина зі світу дизайну
NEWS = [
    'Виставки й ярмарки дизайну: що показали (Salone del Mobile, Maison&Objet, Design Miami, Dutch Design Week тощо)',
    'Новинки меблевих брендів і дизайнерів: свіжі колекції цього тижня',
    'Кухні: нові рішення, матеріали й техніка, про які пишуть дизайн-медіа',
    'Будинки й квартири зірок: хто що купив чи як оформив інтер\'єр',
    'Мода × інтер\'єр: модні доми, що випускають меблі й декор',
    'Готелі, ресторани й бутики з інтер\'єром, про який говорять',
    'Колір, матеріал чи форма, що зараз у тренді: свіжі дані та прогнози',
    'Архітектура й дизайн: цікава новина чи премія тижня',
]
# Сергій 07.12: етапи готовності клієнта — пости не лише прямою рекламою
STAGE = {
    'problem': 'помітити проблему: читач упізнає свою ситуацію; без ціни й без продажу, м\'який місток до каталогу в кінці',
    'category': 'показати рішення: як цю задачу вирішують меблі/декор; ціну можна не писати',
    'collage': 'показати рішення: як речі складаються в простір',
    'trend': 'показати рішення: що зараз роблять в інтер\'єрах',
    'expert': 'довести компетентність: як ми працюємо, процес, підхід, експертна порада; без ціни моделі',
    'tech': 'довести компетентність: прозорі умови доставки й оплати',
    'model': 'чітка пропозиція: конкретна модель, ціна з доставкою до Львова, заклик написати менеджеру',
    'designers': 'чітка пропозиція для дизайнерів і агенцій',
    'news': 'пізнавальне: цікава новина світу дизайну',
}
# «Помітити проблему»: (проблема читача, категорія-рішення)
PROBLEM = [
    ('Кімната виглядає порожньою, хоча меблі є: голі стіни, нема акценту', 'Картини'),
    ('Вечорами похмуро: одна люстра на всю кімнату, нема затишного світла', 'Світильники'),
    ('Диван «губиться» у великій вітальні або, навпаки, займає півкімнати', "М'які меблі"),
    ('Передпокій без характеру: ніде покласти ключі, голе місце біля входу', 'Консолі'),
    ('Речі лежать на видноті, бо ніде зберігати у вітальні чи спальні', 'Комоди'),
    ('Обідній стіл не за розміром: тісно сидіти або важко пройти', 'Обідні столи'),
    ('Журнальний стіл не тієї висоти чи форми: незручно й виглядає випадково', 'Журнальні столи'),
    ('Нема свого куточка, щоб почитати чи випити кави в тиші', 'Крісла'),
    ('ТВ-зона з проводами й хаосом замість спокійної стіни', 'ТВ-тумби'),
    ('Інтер\'єр «як з каталогу»: все гарне, але без жодної речі з характером', 'Арт-об’єкти'),
    ('У спальні нема місця зібратися зранку: косметика на підвіконні', 'Туалетні столики'),
    ('Посуд і келихи нікуди поставити, їдальня без «серця»', 'Буфети'),
]
# «Довести компетентність» — лише те, що є на сайті (index.html, dostavka/, designers/)
EXPERT = [
    'Підбір за фото чи референсом: надсилаєте картинку — шукаємо таку модель і показуємо варіанти',
    'Виготовлення під проєкт: змінюємо розмір, колір і оздоблення моделі',
    'Що ми перевіряємо на складі в Гуанчжоу перед відправкою і чому надсилаємо фото й відео',
    'З чого складається ціна під ключ до Львова: розмитнення й упаковка вже в ціні',
    'Як зібрати кімнату з меблів різних категорій в одному стилі: порада з досвіду',
    'Як заміряти простір перед замовленням меблів: прохід, висота, двері, ліфт',
    'Як ми працюємо з дизайнерами: каталог без цін і бренду для клієнтів, 3D-моделі, розміри проєкту',
    'Від заявки до Львова: розрахунок, передоплата 50%, виготовлення, склад, море 2–2,5 місяця',
]
# Сергій 07.12: «для загального розвитку заглядай туди час від часу, щоб робити цікавий контент»
INSPIRATION = [
    ('oblist.com', 'сучасний дизайн і рідкісний вінтаж'),
    ('slancha.com', 'лімітовані колекції молодих дизайнерів'),
    ('galerie-philia.com', 'меблі на межі дизайну й скульптури'),
    ('pamono.eu', 'вінтажні меблі й світло з усього світу'),
    ('thenewcraftsmen.com', 'авторські предмети британських майстрів'),
]
# Сергій 03.12: «дуже однотипні пости» — подача щоразу інша
FORMATS = [
    'питання до читачів на початку (напр. «Що обрали б ви?»), далі коротко',
    '3 короткі факти чи поради списком з тире',
    'міні-історія: одна сцена з життя в інтер\'єрі',
    'одне сміливе твердження + пояснення в 2 реченнях',
    'порівняння: два варіанти / до і після / так чи так',
    'лаконічно: 2–3 речення, без списків',
    'порада дизайнера: як поєднати чи де поставити',
]

# Сергій 05.12: постити все по черзі, а не лише м'які меблі
CAT_ORDER = ['Світильники', "М'які меблі", 'Картини', 'Консолі', 'Комоди', 'Крісла',
             'Журнальні столи', 'Буфети', 'Арт-об’єкти', 'Обідні столи', 'Приставні столики',
             'ТВ-тумби', 'Туалетні столики', 'Шафи й вітрини', 'Сантехніка', 'Меблі для тераси', 'Вогонь і гриль', 'Перголи й альтанки']
# Композиції «зібраний інтер'єр»: назва + категорії (перша — головна, велике фото)
COMBOS = [
    ('Вітальня', ["М'які меблі", 'Журнальні столи', 'Світильники', 'Картини']),
    ('Їдальня', ['Обідні столи', 'Світильники', 'Буфети', 'Картини']),
    ('Передпокій', ['Консолі', 'Арт-об’єкти', 'Світильники', 'Картини']),
    ('Куточок для читання', ['Крісла', 'Приставні столики', 'Світильники', 'Картини']),
    ('Спальня', ['Комоди', 'Туалетні столики', 'Світильники', 'Картини']),
    ('Зона ТВ', ['ТВ-тумби', "М'які меблі", 'Світильники', 'Арт-об’єкти']),
    ('Вітальня з характером', ['Крісла', 'Журнальні столи', 'Буфети', 'Світильники']),
]
# Стиль сцени у Worker-і візуалізації (viz/worker.js STYLES)
SCENE_STYLE = {'Вітальня': 'living', 'Їдальня': 'classic', 'Передпокій': 'classic', 'Куточок для читання': 'scandi',
               'Спальня': 'bedroom', 'Зона ТВ': 'dark', 'Вітальня з характером': 'dark'}
EN = {"М'які меблі": 'sofa', 'Журнальні столи': 'coffee table', 'Світильники': 'lamp', 'Картини': 'wall painting',
      'Обідні столи': 'dining table', 'Буфети': 'sideboard', 'Консолі': 'console table', 'Арт-об’єкти': 'decorative art object',
      'Крісла': 'armchair', 'Приставні столики': 'side table', 'Комоди': 'chest of drawers', 'Туалетні столики': 'dressing table',
      'ТВ-тумби': 'TV stand'}

def git(*a, timeout=120):
    import subprocess
    return subprocess.run(['git', '-C', ROOT, '-c', 'user.name=Accenter', '-c', 'user.email=accenter@users.noreply.github.com', *a],
                          check=True, timeout=timeout, capture_output=True, text=True).stdout

def gen_scene(items, title, N, sizes):
    """Сергій 05.12: не склейка, а справжній інтер'єр з наших моделей (Nano Banana через Worker, GitHub Actions).
    Повертає шлях assets/tg/scene-N.jpg або None."""
    import time
    rel = f'assets/tg/scene-{N}.jpg'
    if os.path.exists(os.path.join(ROOT, rel)):
        return rel
    req = {'n': N, 'style': SCENE_STYLE.get(title, 'living'),
           'items': [{'a': i['key'], 'n': i['name'], 'c': EN.get(i['category'], 'furniture'), 's': sz}
                     for i, sz in zip(items, sizes)]}
    json.dump(req, open(os.path.join(ROOT, 'ops', 'tgscene.req'), 'w', encoding='utf-8'), ensure_ascii=False)
    try:
        git('add', 'ops/tgscene.req'); git('commit', '-q', '-m', f'Telegram: замовити інтер\'єр №{N}', '--', 'ops/tgscene.req')
        git('pull', '-q', '--rebase', 'origin', 'main'); git('push', '-q', 'origin', 'main')
        for _ in range(30):  # до ~7,5 хв
            time.sleep(15)
            git('fetch', '-q', 'origin', 'main')
            files = git('ls-tree', '--name-only', '-r', 'origin/main', '--', 'assets/tg', 'ops/tgscene.err')
            if rel in files.split():
                git('pull', '-q', '--rebase', 'origin', 'main'); return rel
            if 'ops/tgscene.err' in files.split() and f'{N}:' in git('show', 'origin/main:ops/tgscene.err'):
                print('scene failed:', git('show', 'origin/main:ops/tgscene.err'), file=sys.stderr); break
    except Exception as e:
        print('scene error:', e, file=sys.stderr)
    return None
GH_RAW = 'https://raw.githubusercontent.com/sirkosergiy64-collab/accenter-site/main/'

def next_cat(log):
    last = next((e.get('cat') for e in reversed(log) if e['type'] == 'model' and e.get('cat')), None)
    i = CAT_ORDER.index(last) + 1 if last in CAT_ORDER else 0
    return [CAT_ORDER[(i + k) % len(CAT_ORDER)] for k in range(len(CAT_ORDER))]

def make_collage(items, N):
    """Квадрат 1400×1400: велике фото ліворуч, решта стовпчиком праворуч, номери 1–4."""
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    W, G, BG = 1400, 14, (243, 238, 230)
    im = Image.new('RGB', (W, W), BG); dr = ImageDraw.Draw(im)
    k = len(items) - 1
    big = (G, G, int(W * 0.6), W - G)
    rh = (W - G * (k + 1)) // k
    boxes = [big] + [(big[2] + G, G + i * (rh + G), W - G, G + i * (rh + G) + rh) for i in range(k)]
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34)
    except Exception:
        font = ImageFont.load_default()
    for n, (it, b) in enumerate(zip(items, boxes), 1):
        src = os.path.join(ROOT, it['photo'].replace(SITE + '/', ''))
        tile = ImageOps.fit(Image.open(src).convert('RGB'), (b[2] - b[0], b[3] - b[1]),
                            Image.LANCZOS, centering=(0.5, 0.5))
        im.paste(tile, b[:2])
        cx, cy, r = b[0] + 40, b[1] + 40, 26
        dr.ellipse((cx - r, cy - r, cx + r, cy + r), fill=BG)
        dr.text((cx, cy), str(n), fill=(60, 50, 40), font=font, anchor='mm')
    rel = f'assets/tg/collage-{N}.jpg'
    os.makedirs(os.path.join(ROOT, 'assets', 'tg'), exist_ok=True)
    im.save(os.path.join(ROOT, rel), quality=90)
    return rel

def push_file(rel):
    """Колаж має бути в GitHub до публікації (photo = raw.githubusercontent URL)."""
    import subprocess
    g = ['git', '-C', ROOT, '-c', 'user.name=Accenter', '-c', 'user.email=accenter@users.noreply.github.com']
    try:
        subprocess.run(g + ['add', rel], check=True, timeout=60)
        subprocess.run(g + ['commit', '-q', '-m', 'Telegram: композиція', '--', rel], check=True, timeout=60)
        subprocess.run(g + ['pull', '-q', '--rebase', 'origin', 'main'], check=True, timeout=120)
        subprocess.run(g + ['push', '-q', 'origin', 'main'], check=True, timeout=120)
    except Exception as e:
        print('push failed:', e, file=sys.stderr)

def pick_collage(D, log, N):
    used = [e.get('key') for e in log if e['type'] == 'collage']
    combos = sorted(COMBOS, key=lambda c: (used.count(c[0]), random.random()))
    for title, cats in combos:
        items, style = [], None
        for cat in cats:
            pool = [d for d in D if d['c'] == cat and (style is None or style in (d.get('s') or []))]
            sub = [d['a'] for d in pool]
            m = pick_model([d for d in D if d['a'] in set(sub)] or [d for d in D if d['c'] == cat], log + [{'key': i['key']} for i in items])
            if not m: break
            items.append(m)
            if style is None and m.get('styles'): style = m['styles'][0]
        if len(items) == len(cats):
            utm = 'utm_source=telegram&utm_medium=social&utm_campaign=collage'
            for i in items: i['link'] += '?' + utm
            sizes = []
            for i in items:
                d = next(x for x in D if x['a'] == i['key'])
                sizes.append(next((r[0] for r in d['p'] if 'см' in r[0]), ''))
            rel = gen_scene(items, title, N, sizes)
            scene = bool(rel)
            if not rel:  # запасний варіант — склейка фото
                rel = make_collage(items, N); push_file(rel)
            return {'type': 'collage', 'key': title, 'cat': '', 'title': title, 'style': style,
                    'items': [{'n': j + 1, 'name': i['name'], 'category': i['category'], 'price': i['price'],
                               'link': i['link'], 'key': i['key']} for j, i in enumerate(items)],
                    'collage_file': rel, 'photo': GH_RAW + rel, 'scene': scene,
                    'link': f'{SITE}/catalog/',
                    'how_to': ('scene=true: це згенерований інтер\'єр з наших моделей. Перевір collage_file через Read: фотореалістично, '
                               'наші моделі впізнавані, без тексту/логотипів/спотворень (криві ніжки, зайві предмети, дивна перспектива) — '
                               'якщо погано, видали файл, git rm і запусти скрипт ще раз (він замовить нову сцену). '
                               'scene=false: це запасна склейка фото — перевір кожну плитку за правилами фото; номери 1–4 дозволені; '
                               'погана плитка -> --bad <key товару> і запусти скрипт знову. Картинку скрипт уже запушив; '
                               'якщо Telegram не бере фото — sleep 30 і ще раз. Пост до 750 символів: заголовок <b>…</b> — ідея простору (title) '
                               'і стиль (style), щоразу по-новому; 1–2 речення, як речі грають разом; список товарів: '
                               '«<a href="link">name</a> — price» для кожного item (у сцені номерів нема; у склейці — по номерах) (ціни тільки звідси); рядок «ціни з доставкою до Львова»; контакт. '
                               '--record: type collage, key = title, cat порожній.')}
    return None

def price_txt(rows):
    lo = min(r[1] for r in rows); hi = max(r[2] or r[1] for r in rows)
    return f'${lo:,}'.replace(',', ' ') if lo == hi else f'від ${lo:,}'.replace(',', ' ')

def is_plain(path):
    """Фото на білому / однотонному фоні (Сергій 01.12: такі в канал не ставимо)."""
    try:
        from PIL import Image
        import statistics
        im = Image.open(path).convert('L'); w, h = im.size
        px = [im.getpixel((x, y)) for x in range(0, w, max(1, w // 30)) for y in (2, h - 3)] + \
             [im.getpixel((x, y)) for y in range(0, h, max(1, h // 30)) for x in (2, w - 3)]
        return sum(p > 225 for p in px) / len(px) >= 0.3 or statistics.pstdev(px) < 6
    except Exception:
        return True

MIN_SIDE = 700  # Сергій 03.12: «дуже погана якість фото» (було 400×400) — дрібні фото в канал не ставимо

def big_enough(path):
    try:
        from PIL import Image
        return min(Image.open(path).size) >= MIN_SIDE
    except Exception:
        return False

def scene_photo(a):
    """Перше фото моделі в інтер'єрі (галерея, потім головне), не менше MIN_SIDE px, або None."""
    import glob
    from PIL import Image
    files = sorted(glob.glob(os.path.join(ROOT, 'catalog', 'img', 'g', a, '*.jpg'))) + \
            [os.path.join(ROOT, 'catalog', 'img', a + '.jpg')]
    files = [f for f in files if os.path.exists(f) and big_enough(f)]
    for f in files:
        if not is_plain(f):
            return f'{SITE}/' + os.path.relpath(f, ROOT).replace(os.sep, '/')
    return None

def pick_model(D, log, cat=None):
    used = {e.get('key') for e in log[-300:]} | load_bad()
    recent_cats = [e.get('cat') for e in log[-3:]]
    pool = [d for d in D if d.get('p') and d['p'][0][1] and d['a'] not in used
            and (cat is None or d['c'] == cat)
            and os.path.exists(os.path.join(ROOT, 'catalog', 'img', d['a'] + '.jpg'))]
    pool = [d for d in pool if any('см' in r[0] for r in d['p'])] or pool
    fresh = [d for d in pool if d['c'] not in recent_cats] or pool
    # Актуальні моделі (Сергій 01.12): спершу новинки за останні 30 днів
    cutoff = (datetime.date.today() - datetime.timedelta(days=30)).isoformat()
    new = [d for d in fresh if (d.get('nw') or '') >= cutoff]
    random.shuffle(new); rest = fresh[:]; random.shuffle(rest)
    d, photo = None, None
    for cand in new + rest:
        photo = scene_photo(cand['a'])
        if photo:
            d = cand; break
    if d is None:
        return None  # немає якісного фото — пост цього типу не робимо
    return {
        'key': d['a'], 'cat': d['c'], 'name': d['n'], 'category': d['c'],
        'price': price_txt(d['p']),
        'sizes': [r[0] for r in d['p']][:4],
        'materials': d.get('mt') or d.get('m'), 'styles': d.get('s'), 'about': d.get('d'),
        'photo': photo,
        'link': f"{SITE}/catalog/m/{d['a']}/",
    }

def main():
    log = load_log()
    if len(sys.argv) > 2 and sys.argv[1] == '--bad':
        bad = load_bad() | set(sys.argv[2:])
        json.dump(sorted(bad), open(BAD, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('bad photos:', len(bad)); return
    if len(sys.argv) > 1 and sys.argv[1] == '--record':
        mid, typ = sys.argv[2], sys.argv[3]
        key = sys.argv[4] if len(sys.argv) > 4 else ''
        topic = sys.argv[5] if len(sys.argv) > 5 else ''
        cat = sys.argv[6] if len(sys.argv) > 6 else ''
        log.append({'n': len(log) + 1, 'type': typ, 'key': key, 'topic': topic, 'cat': cat,
                    'message_id': mid, 'date': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')})
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        json.dump(log, open(LOG, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('recorded', len(log)); return
    random.seed()
    N = len(log) + 1
    D = json.load(open(os.path.join(ROOT, 'catalog', 'data.json'), encoding='utf-8'))
    insp = [f'{SITE}/assets/insp/{i}.jpg' for i in range(1, 9)
            if big_enough(os.path.join(ROOT, 'assets', 'insp', f'{i}.jpg'))]
    used_topics = [e.get('topic') for e in log]
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    news_today = any(e['type'] == 'news' and e.get('date', '').startswith(today) for e in log)
    if not news_today and datetime.datetime.now(datetime.timezone.utc).hour >= 9:
        used_keys = [e.get('key') for e in log]
        topic = min(NEWS, key=lambda t: (used_keys.count(t), random.random()))
        out = {'type': 'news', 'topic': topic, 'link': f'{SITE}/catalog/',
               'photo': random.choice(insp), 'model_option': pick_model(D, log), 'key': topic, 'cat': ''}
    elif N % 10 == 0:
        topic = min(TECH, key=lambda t: (used_topics.count(t), random.random()))
        out = {'type': 'tech', 'topic': topic, 'link': f'{SITE}/dostavka/',
               'photo': random.choice(insp + [f'{SITE}/assets/posts/kontrol-pered-vidpravkoyu.jpg']),
               'key': '', 'cat': ''}
    elif N % 5 == 0:
        topic = min(TREND, key=lambda t: (used_topics.count(t), random.random()))
        m = pick_model(D, log)
        out = {'type': 'trend', 'topic': topic, 'link': f'{SITE}/catalog/',
               'photo': random.choice(insp), 'model_option': m, 'key': '', 'cat': ''}
    else:
        regs = ('model', 'category', 'designers', 'collage', 'problem', 'expert')
        # лічимо від першого поста нової черги (07.12), щоб вона йшла з початку
        regular = sum(1 for e in log[67:] if e['type'] in regs)  # нова черга з поста №68
        ROT = ['problem', 'model', 'collage', 'expert', 'category', 'problem', 'model', 'designers']
        kind = ROT[regular % len(ROT)]
        out = pick_collage(D, log, N) if kind == 'collage' else None
        if out:
            pass
        elif kind == 'problem':
            slugs = {p[0]: p[1] for p in seo_pages()}
            used_keys = [e.get('key') for e in log]
            m = None
            for prob, cat in sorted(PROBLEM, key=lambda t: (used_keys.count(t[0]), random.random())):
                m = pick_model(D, log, cat)
                if m: break
            out = {'type': 'problem', 'key': prob, 'topic': prob, 'cat': cat,
                   'link': f"{SITE}/catalog/{slugs.get(cat, '')}/".replace('//?', '/').replace('catalog//', 'catalog/'),
                   'photo': m['photo'], 'example': m,
                   'how_to': ('Почни з ситуації читача (topic), щоб він упізнав себе; 1–2 причини й просте рішення-порада; '
                              'наприкінці м\'який місток: приклад рішення — модель з example (назва, без ціни) і посилання на добірку. '
                              'Без «купуйте», без ціни. --record: type problem, key = topic, topic = заголовок, cat.')}
        elif kind == 'expert':
            used_keys = [e.get('key') for e in log]
            topic = min(EXPERT, key=lambda t: (used_keys.count(t), random.random()))
            out = {'type': 'expert', 'key': topic, 'topic': topic, 'cat': '',
                   'link': f'{SITE}/designers/' if 'дизайнер' in topic else f'{SITE}/dostavka/' if any(
                       w in topic for w in ('склад', 'ціна', 'Львова')) else f'{SITE}/catalog/',
                   'photo': random.choice(insp), 'model_option': pick_model(D, log),
                   'how_to': ('Пост від імені команди: як ми це робимо і чому, з практичною порадою. Факти про умови — тільки з '
                              'index.html, dostavka/index.html, designers/index.html; нічого не вигадувати (гарантій, термінів, кейсів з '
                              'клієнтами, яких не було). Без ціни моделі. --record: type expert, key = topic, topic = заголовок.')}
        elif kind in ('model', 'collage'):
            m = None
            for cat in next_cat(log):  # категорії строго по черзі
                m = pick_model(D, log, cat)
                if m: break
            out = {'type': 'model', **m}
        elif kind == 'category':
            pages = seo_pages()
            recent = [e.get('key') for e in log[-12:]]
            cands = [p for p in pages if p[1] not in recent] or pages
            random.shuffle(cands); m = None
            for cat, slug, h1 in cands:  # категорія, де є модель з якісним фото
                m = pick_model(D, log, cat)
                if m: break
            out = {'type': 'category', 'key': slug, 'cat': cat, 'title': h1,
                   'link': f'{SITE}/catalog/{slug}/', 'photo': m['photo'], 'example': m}
        else:
            out = {'type': 'designers', 'key': 'designers', 'cat': '', 'link': f'{SITE}/designers/',
                   'photo': random.choice(insp)}
    out['n'] = N
    out['stage'] = STAGE.get(out['type'], '')
    # приблизно кожен 3-й trend/news/problem/expert — підглянути ідею на одному з сайтів-натхнень
    if out['type'] in ('trend', 'news', 'problem', 'expert') and N % 3 == 0:
        site, about = INSPIRATION[(N // 3) % len(INSPIRATION)]
        out['inspiration'] = {'site': site, 'about': about,
            'how_to': ('Для ідеї загляни на цей сайт (WebSearch «site:' + site + '» + тема чи новинки): форма, матеріал, '
                       'предмет з характером, тенденція. Перекажи своїми словами як спостереження про тренд; товари звідти '
                       'не видавай за наші, не пиши про «копії», чужі ціни не наводь. Посилання на сайт — лише якщо береш з нього факт, без UTM.')}
        out['how_to'] = (out.get('how_to', '') + ' Натхнення: див. поле inspiration і виконай його how_to.').strip()
    out['format'] = FORMATS[N % len(FORMATS)]
    # UTM-мітка, щоб Google Analytics бачила переходи з Telegram
    utm = f"utm_source=telegram&utm_medium=social&utm_campaign={out['type']}"
    for k in ('link',):
        if out.get(k) and 'utm_source=' not in out[k]:
            out[k] += ('&' if '?' in out[k] else '?') + utm
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
