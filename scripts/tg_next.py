"""Наступний пост для Telegram-каналу @accentr_home.

python3 scripts/tg_next.py            -> JSON з типом поста й матеріалами
python3 scripts/tg_next.py --record ID TYPE [KEY] [TOPIC]
python3 scripts/tg_next.py --bad KEY [KEY…]
                                     -> фото моделі з ієрогліфами/логотипами: більше не пропонувати
                                     -> дописати опублікований пост у ops/tg-log.json

Правила черги (номер поста N = кількість записів у журналі + 1):
  N % 10 == 0 -> tech   (доставка, упаковка, перевірка якості, оплата…)
  N % 5  == 0 -> trend  (тренди, виставки, матеріали, зручність, технології)
  інакше       -> model / category / designers по колу (model, category, model, designers)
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
    'Оплата: долари, гривні (зокрема на рахунок ФОП чи ТОВ), криптовалюта або готівка в офісі у Львові; курс фіксуємо перед оплатою',
    'Скільки триває доставка: залізницею 30–40 днів або морем 2–3 місяці дешевше плюс термін виготовлення, який називаємо в розрахунку',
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
        regular = sum(1 for e in log if e['type'] in ('model', 'category', 'designers'))
        kind = ['model', 'category', 'model', 'designers'][regular % 4]
        if kind == 'model':
            out = {'type': 'model', **pick_model(D, log)}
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
    out['format'] = FORMATS[N % len(FORMATS)]
    # UTM-мітка, щоб Google Analytics бачила переходи з Telegram
    utm = f"utm_source=telegram&utm_medium=social&utm_campaign={out['type']}"
    for k in ('link',):
        if out.get(k) and 'utm_source=' not in out[k]:
            out[k] += ('&' if '?' in out[k] else '?') + utm
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
