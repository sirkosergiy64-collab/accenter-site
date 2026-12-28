"""seo_ru.py — російськомовні версії головних категорій (/ru/catalog/<slug>/) для пошуку в Google російською.

Закон про мову (ст. 27 ч. 6): українська версія основна й відкривається за замовчуванням, інші мови дозволені,
але не більші за обсягом і змістом, ніж українська. Тому російська сторінка — переклад української: ті самі моделі,
той самий порядок, ті самі ціни (функції цін — копія з seo.py), без додаткового тексту.
Обидві версії посилаються одна на одну через hreflang (uk-UA / ru-UA, x-default = українська).
Без автоматичного перенаправлення за мовою браузера.

Запуск: автоматично в кінці seo.py (або окремо: python3 scripts/seo_ru.py після seo.py). Потім, як завжди, shell.py."""
import ast, collections, glob, html, json, os, re, datetime
from urllib.parse import quote
import sys as _s0; _s0.path.insert(0, 'scripts')
from uah import uah, uah_n
SM = 'ops/sitemap_all.xml'  # робочий список усіх адрес; sitemap.xml і його частини будує scripts/sitemaps.py
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Спільні дані беремо прямо з seo.py (без його запуску), щоб російські сторінки не розходилися з українськими.
_SRC = ast.parse(open('scripts/seo.py', encoding='utf-8').read())
_L = {t.id: n.value for n in _SRC.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
_lit = lambda k: ast.literal_eval(_L[k])
SITE, PIN, TILES, SOC_UK = _lit('SITE'), _lit('PIN'), _lit('TILES'), _lit('SOC_HTML')
RET = _lit('RET')
SUBS = {'Світильники': ('svitylnyky', _lit('LSUB')), 'Крісла': ('krisla', _lit('KSUB')), 'Меблі для тераси': ('terasa', _lit('TSUB')),
        'Вогонь і гриль': ('vohon-i-hryl', _lit('FSUB')), 'Перголи й альтанки': ('perholy-altanky', _lit('PSUB')), "М'які меблі": ('miaki-mebli', _lit('MSUB'))}

D = json.load(open('catalog/data.json', encoding='utf-8'))
for _f in sorted(glob.glob('catalog/pending*.json')):
    D += json.load(open(_f, encoding='utf-8'))
STYLE = open('scripts/seo_style.css', encoding='utf-8').read()
GTAG = open('scripts/gtag.html', encoding='utf-8').read()
esc = lambda s: html.escape(str(s), quote=True)

# --- ціни: дослівно як у seo.py ---
fmt = lambda n: f'{n:,}'.replace(',', ' ')
def seamin(d):
    v = [x[0] for x in (d.get('ps') or []) if x and x[0] is not None]
    return min(v) if v else None
def duo(d):
    if d['p'][0][1] is None: return 'цена по запросу'
    rl = min(r[1] for r in d['p'] if r[1] is not None); sm = seamin(d)
    if sm is not None and sm < rl: return f'от ${fmt(sm)} <small class="sm">морем</small>'
    return f'от ${fmt(rl)}'
def low(items): return min(min([r[1] for r in d['p'] if r[1] is not None] + ([seamin(d)] if seamin(d) is not None else [])) for d in items if d['p'][0][1] is not None)
def top(items, key, n):
    return [k for k, _ in collections.Counter(x for d in items for x in d[key]).most_common(n)]

# --- сторінки: (категорія, підкатегорія, slug, H1, фраза для title, де стоїть) ---
PAGES = [
    ("М'які меблі", 'dyvany', 'miaki-mebli/dyvany', 'Современные диваны', 'Современные диваны: фото, доставка по Украине', 'в гостиную, спальню и кабинет'),
    ("М'які меблі", 'kutovi', 'miaki-mebli/kutovi', 'Угловые и модульные диваны', 'Угловые и модульные диваны: фото, доставка по Украине', 'в гостиную, спальню и кабинет'),
    ("М'які меблі", 'lizhka', 'miaki-mebli/lizhka', 'Двуспальные кровати', 'Двуспальные кровати: фото, доставка по Украине', 'в гостиную, спальню и кабинет'),
    ('Комоди', None, 'komody', 'Дизайнерские комоды', 'Дизайнерские комоды купить', 'в спальню или гостиную'),
    ('Журнальні столи', None, 'zhurnalni-stoly', 'Дизайнерские журнальные столики', 'Журнальные столики из мрамора и керамогранита', 'в гостиную'),
    ('Обідні столи', None, 'obidni-stoly', 'Дизайнерские обеденные столы', 'Обеденные столы из керамогранита и мрамора', 'для кухни и столовой'),
    ('Крісла', None, 'krisla', 'Дизайнерские кресла', 'Дизайнерские кресла: офисные и для отдыха', 'в кабинет, гостиную или спальню'),
    ('Меблі для тераси', None, 'terasa', 'Мебель для террасы и сада', 'Дизайнерская мебель для террасы, сада и бассейна', ''),
    ('Вогонь і гриль', None, 'vohon-i-hryl', 'Огонь и гриль', 'Грили, печи для пиццы, уличные кухни и очаги', ''),
    ('Перголи й альтанки', None, 'perholy-altanky', 'Перголы и беседки', 'Перголы и беседки для сада', 'на террасу, в сад или двор'),
    ('Світильники', None, 'svitylnyky', 'Дизайнерские светильники', 'Дизайнерские светильники: люстры, бра, настольные лампы', 'в гостиную, спальню и столовую'),
]
RU = {p[2] for p in PAGES}   # slug-и, що мають російську версію
CAT_RU = {"М'які меблі": 'Мягкая мебель', 'Комоди': 'Комоды', 'Журнальні столи': 'Журнальные столики', 'Обідні столи': 'Обеденные столы',
          'Крісла': 'Кресла', 'Меблі для тераси': 'Мебель для террасы', 'Вогонь і гриль': 'Огонь и гриль', 'Перголи й альтанки': 'Перголы и беседки', 'Світильники': 'Светильники'}
CDESC = {
    "М'які меблі": 'Диваны и кровати под заказ: натуральная кожа или ткань, каркасы из натурального дерева — ореха, дуба, ясеня.',
    'Комоди': 'Комоды из ореха (в том числе американского), ясеня и дуба, с мрамором и керамогранитом: качественная фурнитура, ящики с плавным закрыванием, плиты класса E0–E1.',
    'Журнальні столи': 'Журнальные столики из мрамора, травертина и керамогранита, из ореха и дуба: натуральные материалы, основания из нержавеющей стали, ручная обработка камня.',
    'Обідні столи': 'Обеденные столы со столешницами из керамогранита, мрамора и травертина, из ореха и ясеня — на основаниях из нержавеющей стали.',
    'Крісла': 'Кресла для кабинета, отдыха и столовой: натуральная кожа и ткань, каркасы из ореха и ясеня, алюминий и сталь.',
    'Меблі для тераси': 'Мебель для террасы, сада и бассейна: алюминий, тик, верёвочное плетение и ротанг, уличные ткани.',
    'Вогонь і гриль': 'Грили, печи для пиццы, уличные кухни и очаги из нержавеющей стали — на газе, угле или дровах.',
    'Перголи й альтанки': 'Перголы и беседки 3 × 3 и 3 × 4 м: алюминиевые с поворотными ламелями крыши и стальные со сплошной крышей. Приезжают комплектом для сборки.',
    'Світильники': 'Люстры, подвесные, настенные и настольные светильники и торшеры: латунь, стекло, алебастр, мрамор и ткань, много моделей с LED.',
}
SUB_RU = {'lyustry': 'Люстры и подвесы', 'torshery': 'Торшеры', 'bra': 'Бра', 'nastilni': 'Настольные лампы', 'nichnyky': 'Ночники',
          'ofisni': 'Офисные кресла', 'dlia-vidpochynku': 'Кресла для отдыха', 'obidni': 'Обеденные кресла',
          'terasa/dyvany': 'Диваны и комплекты', 'terasa/obidni': 'Обеденные группы', 'terasa/krisla': 'Кресла', 'shezlonhy': 'Шезлонги',
          'terasa/lizhka': 'Уличные кровати', 'hoidalky': 'Качели и подвесные кресла', 'parasoli': 'Зонты',
          'kukhni': 'Уличные кухни', 'hryli': 'Грили и барбекю', 'kamado': 'Камадо', 'pechi': 'Печи для пиццы', 'vohnyshcha': 'Очаги и камины', 'perholy': 'Перголы', 'altanky': 'Беседки',
          'miaki-mebli/dyvany': 'Диваны', 'kutovi': 'Угловые и модульные', 'miaki-mebli/lizhka': 'Кровати'}
TAG_RU = {'Тканина': 'ткань', 'Шкіра': 'кожа', 'Дерево': 'дерево', 'ДСП / МДФ': 'ДСП / МДФ', 'Мармур і камінь': 'мрамор и камень',
          'Керамограніт': 'керамогранит', 'Метал': 'металл', 'Скло': 'стекло', 'Італійський стиль': 'итальянский стиль',
          'Кремовий стиль': 'кремовый стиль', 'Мінімалізм': 'минимализм', 'Світла розкіш': 'светлая роскошь', 'Ретро і вінтаж': 'ретро и винтаж',
          'Ваби-сабі': 'ваби-саби', 'Скандинавський': 'скандинавский', 'Сучасний мінімалізм': 'современный минимализм', 'Класика': 'классика',
          'Модерн': 'модерн', 'Новий китайський': 'новый китайский', 'Смола': 'смола', 'Французький стиль': 'французский стиль'}
# Назва моделі = тип + назва-місто. Тип перекладаємо, назву лише пишемо російськими літерами.
TYPE_RU = sorted({
    'Аргентинський гриль': 'Аргентинский гриль', 'Вулична кухня': 'Уличная кухня', 'Вулична піч': 'Уличная печь', 'Газове вогнище': 'Газовый очаг',
    'Газовий гриль': 'Газовый гриль', 'Газовий стіл-вогнище': 'Газовый стол-очаг', 'Гриль газ + вугілля': 'Гриль газ + уголь',
    'Емальований гриль-камадо': 'Эмалированный гриль-камадо', 'Керамічний гриль-камадо': 'Керамический гриль-камадо', 'Коптильня-шафа': 'Коптильня-шкаф',
    'Кортенове вогнище-гриль': 'Очаг-гриль из кортеновской стали', 'Піч для піци': 'Печь для пиццы', 'Стіл-вогнище': 'Стол-очаг',
    'Стіл-гриль з кріслами': 'Стол-гриль с креслами', 'Чавунне вогнище': 'Чугунный очаг',
    'Вінтажні круглі журнальні столи': 'Винтажные круглые журнальные столики', 'Журнальний стіл + ТВ-тумба': 'Журнальный столик + ТВ-тумба',
    'Журнальний стіл': 'Журнальный столик', 'Журнальні столи нестандартної форми': 'Журнальные столики нестандартной формы',
    'Журнальні столи': 'Журнальные столики', 'Комплект журнальних столів': 'Комплект журнальных столиков',
    'Комод': 'Комод', 'Тумба': 'Тумба', 'Крісло для відпочинку': 'Кресло для отдыха', 'Крісло офісне': 'Кресло офисное', 'Крісло': 'Кресло',
    'Обідній стілець': 'Обеденный стул', 'Диван-ліжко': 'Диван-кровать', 'Диван': 'Диван', 'Кутовий диван': 'Угловой диван', 'Ліжко': 'Кровать',
    'Модульний диван': 'Модульный диван', 'Велика парасоля': 'Большой зонт', 'Вуличне ліжко': 'Уличная кровать', 'Гойдалка': 'Качели',
    'Колекція для тераси': 'Коллекция для террасы', 'Комплект для тераси': 'Комплект для террасы', 'Круглий диван': 'Круглый диван',
    'Лаунж-крісло': 'Лаунж-кресло', 'Ліжко для тераси': 'Кровать для террасы', 'Ліжко-гніздо': 'Кровать-гнездо',
    'Модульне ліжко-диван': 'Модульная кровать-диван', 'Обертове лаунж-крісло': 'Вращающееся лаунж-кресло', 'Обідня група': 'Обеденная группа',
    'Парасоля-квітка': 'Зонт-цветок', 'Парасоля-торшер': 'Зонт-торшер', 'Парасоля': 'Зонт', 'Підвісне крісло': 'Подвесное кресло',
    'Підвісне ліжко-гніздо': 'Подвесная кровать-гнездо', 'Садова гойдалка': 'Садовые качели', 'Садове крісло': 'Садовое кресло',
    'Шезлонг з поліетилену': 'Шезлонг из полиэтилена', 'Шезлонг': 'Шезлонг', 'Барний стіл': 'Барный стол', 'Обідній комплект': 'Обеденный комплект',
    'Обідній стіл': 'Обеденный стол', 'Прямокутний обідній стіл': 'Прямоугольный обеденный стол', 'Бра': 'Бра',
    'Кришталева люстра': 'Хрустальная люстра', 'Лампа': 'Лампа', 'Люстра': 'Люстра', 'Лінійний світильник': 'Линейный светильник',
    'Настільна лампа': 'Настольная лампа', 'Підвісний світильник': 'Подвесной светильник', 'Світильник': 'Светильник',
    'Стельовий світильник': 'Потолочный светильник', 'Торшер': 'Торшер', 'Пергола': 'Пергола', 'Альтанка': 'Беседка'}.items(), key=lambda kv: -len(kv[0]))
LAT = str.maketrans({'і': 'и', 'І': 'И', 'ї': 'йи', 'Ї': 'Йи', 'є': 'е', 'Є': 'Е', 'ґ': 'г', 'Ґ': 'Г', '’': '', "'": '', 'ʼ': ''})
def tr(t):   # українське написання назви → російське: Компʼєнь → Компьень, Еза → Эза, Уельва → Уэльва, Авіньйон → Авиньон
    t = re.sub(r"['’ʼ](?=[яюєїЯЮЄЇ])", 'ь', t)
    t = re.sub(r'(?<![А-Яа-яІіЇїЄєҐґʼ’\'])Е', 'Э', t)
    t = re.sub(r'(?<=[аоуеиіяюєїАОУЕИІЯЮЄЇ])е', 'э', t)
    t = t.replace('ьї', 'ьи').translate(LAT)
    t = re.sub(r'ьй(?=[аоуэеяю])', 'ь', t)
    return re.sub(r'(?<=[бвгджзклмнпрстфхцчшщБВГДЖЗКЛМНПРСТФХЦЧШЩ])й(?=[аоуэеяю])', 'ь', t)   # Кйоджа → Кьоджа, Пйяченца → Пьяченца
MISS = set()
def name_ru(n):
    for uk, ru in TYPE_RU:
        if n == uk or n.startswith(uk + ' '):
            return ru + tr(n[len(uk):])
    MISS.add(n); return tr(n)
def tags(items, key, n):
    out = []
    for t in top(items, key, n + 2):
        if t not in TAG_RU: MISS.add(t); continue
        r = TAG_RU[t]; out.append(r if r.isupper() or '/' in r else r.lower())
    return out[:n]

def uk_url(slug): return f'/catalog/{slug}/'
def ru_url(slug): return f'/ru/catalog/{slug}/'
def link(slug): return ru_url(slug) if slug in RU else uk_url(slug)
def hreflang(slug):
    return (f'<!--HL--><link rel="alternate" hreflang="uk-UA" href="{SITE}{uk_url(slug)}">'
            f'<link rel="alternate" hreflang="ru-UA" href="{SITE}{ru_url(slug)}">'
            f'<link rel="alternate" hreflang="x-default" href="{SITE}{uk_url(slug)}"><!--/HL-->')

def chips(cat, sub):
    if cat not in SUBS: return ''
    base, SUB = SUBS[cat]
    L = [x for x in json.load(open('catalog/data.json', encoding='utf-8')) if x['c'] == cat]   # як lchips() у seo.py
    a = [(base, 'Все', len(L), sub is None)] + [(f'{base}/{k}', SUB_RU.get(f'{base}/{k}', SUB_RU.get(k, n)), sum(1 for x in L if x.get('sc') == k), sub == k) for k, n, _ in SUB]
    return '<div class="chips">' + ''.join(f'<a href="{link(u)}"{" class=on" if on else ""}>{esc(n)}</a>' for u, n, c, on in a if c) + '</div>'

SOC = (SOC_UK.replace('Ми в мережі:', 'Мы в сети:').replace('Accenter у ', 'Accenter в '))

def page(cat, sub, slug, h1, kw, where):
    items = [d for d in D if d['c'] == cat and (sub is None or d.get('sc') == sub)]
    items.sort(key=lambda d: d['a'] not in PIN.get(cat, ()))
    if not items: return None
    mats, stys = tags(items, 'mt', 3), tags(items, 's', 3)
    lo = low(items)
    title = f'{kw} — цены от {uah(lo)} | Accenter'
    hw = f'{h1} {where}'.strip()   # «Огонь и гриль на террасу» звучить погано — там where порожній
    desc = (f'{hw}: цены от {uah(lo)}. Материалы: {", ".join(mats)}. '
            f'Стили: {", ".join(stys)}. Изготовление под заказ, доставка в Украину и Европу.')
    lead = (f'{hw} — цены от ${fmt(lo)}. Самые частые материалы: {", ".join(mats)}; '
            f'стили: {", ".join(stys)}. Изготавливаем под заказ. '
            f'Доставка с фабрик Китая в Украину и Европу.')
    cards = []
    for k, d in enumerate(items):
        nm = name_ru(d['n'])
        cards.append(
            f'<article class="c t"><a class="tl" href="/catalog/m/{esc(d["a"])}/"><img src="/catalog/img/{esc(d["a"])}.jpg?v={d.get("iv","")}" alt="{esc(nm)}" loading="{"eager" if k < 6 else "lazy"}" width="400" height="400">'
            f'<div class="ti"><span class="art">{esc(d["a"])}</span><h2>{esc(nm)}</h2><b class="tp">{duo(d)}</b></div></a></article>')
    ld = {
        '@context': 'https://schema.org', '@type': 'ItemList', 'name': h1, 'inLanguage': 'ru-UA',
        'itemListElement': [{'@type': 'ListItem', 'position': n + 1, 'item': {
            '@type': 'Product', 'name': name_ru(d['n']), 'sku': d['a'], 'image': f'{SITE}/catalog/img/{d["a"]}.jpg',
            'brand': {'@type': 'Brand', 'name': 'Accenter'},
            **({'offers': {'@type': 'Offer', 'priceCurrency': 'UAH', 'price': uah_n(min(r[1] for r in d['p'])),
                       'availability': 'https://schema.org/PreOrder', 'url': f'{SITE}/catalog/m/{d["a"]}/', 'hasMerchantReturnPolicy': RET}} if d['p'][0][1] is not None else {})}}
            for n, d in enumerate(items)]}
    crumbs = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'Accenter', 'item': SITE + '/'},
        {'@type': 'ListItem', 'position': 2, 'name': 'Каталог', 'item': SITE + '/catalog/'},
        {'@type': 'ListItem', 'position': 3, 'name': h1, 'item': f'{SITE}{ru_url(slug)}'}]}
    others = ''.join(f'<a href="{ru_url(s)}">{esc(h)}</a>' for c, sb, s, h, *_ in PAGES if s != slug)
    filt = f'/catalog/?cat={quote(cat)}{("&sc=" + sub) if sub else ""}'
    parent = f'<a href="{link(SUBS[cat][0])}">{esc(CAT_RU[cat])}</a> / ' if sub else ''
    out = f'''<!DOCTYPE html>
<html lang="ru">
<head>
{GTAG}<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{SITE}{ru_url(slug)}">
{hreflang(slug)}
<meta property="og:type" content="website">
<meta property="og:locale" content="ru_UA">
<meta property="og:title" content="{esc(h1)} — Accenter">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{SITE}/catalog/img/{esc(items[0]["a"])}.jpg">
<meta property="og:url" content="{SITE}{ru_url(slug)}">
<link rel="icon" href="/assets/logo.jpg">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Lora:wght@400;500&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<script type="application/ld+json">{json.dumps(crumbs, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>{STYLE}{TILES}li.dv span{{color:#9a7a3e;font-weight:600;font-size:13px}}.mgr-cta{{display:flex;flex-wrap:wrap;gap:10px;margin:16px 0 4px}}.mgr-cta a{{display:inline-flex;align-items:center;min-height:46px;padding:0 20px;border-radius:99px;font:600 15px Inter,sans-serif;text-decoration:none}}.mgr-cta .m1{{background:var(--gold);color:#1d1a16}}.mgr-cta .m2{{border:1px solid var(--gold);color:var(--gold)}}.lng{{margin:0 0 8px;font-size:13.5px}}.lng a{{color:#cfc6b8}}
</style>
</head>
<body>
<nav><div class="wrap"><a class="brand" href="/"><img src="/assets/logo.jpg" alt="">ACCENTER</a><a class="btn" href="{filt}">Фильтры и корзина</a></div></nav>
<header><div class="wrap">
 <p class="lng"><a href="{uk_url(slug)}" hreflang="uk" lang="uk">Українською</a></p>
 <p class="crumbs"><a href="/">Главная</a> / <a href="/catalog/">Каталог</a> / {parent}{esc(h1)}</p>
 <h1>{esc(h1)}</h1>
 <p class="cnt">{esc(CDESC.get(cat, ''))}<a class="cfl" hidden href="{filt}&f1=1"></a></p>
 {chips(cat, sub)}
</div></header>
<main class="wrap"><div class="grid g2">
{chr(10).join(cards)}
</div></main>
<section class="wrap about">
 <p class="lead">{esc(lead)}</p>
 <p class="note">Цены под ключ — с доставкой до Львова: железной дорогой 30–40 дней или морем 2–2,5 месяца (дешевле). Оплата в гривнах, безналично на счёт ФЛП.</p>
 <div class="mgr-cta"><a class="m2" href="tel:+380735058504">073 505 85 04</a></div>
</section>
<section class="wrap more"><h2>Другие категории</h2><div class="links">{others}</div></section>
<footer><div class="wrap"><span>Accenter · дизайнерская и авторская мебель · <a href="tel:+380735058504" style="color:inherit;text-decoration:none">073 505 85 04</a></span>{SOC}</div></footer>
<script src="/assets/fav.js?v=2" defer></script>
<script src="/assets/pager.js?v=1" defer></script>
</body>
</html>
'''
    os.makedirs(f'ru/catalog/{slug}', exist_ok=True)
    open(f'ru/catalog/{slug}/index.html', 'w', encoding='utf-8').write(out)
    return slug

def link_uk(slug):
    """hreflang на українській сторінці (ідемпотентно, одразу після canonical)."""
    f = f'catalog/{slug}/index.html'
    if not os.path.exists(f): return False
    s0 = s = open(f, encoding='utf-8').read()
    s = re.sub(r'\n?<!--HL-->.*?<!--/HL-->', '', s, flags=re.S)
    s = s.replace(f'<link rel="canonical" href="{SITE}{uk_url(slug)}">', f'<link rel="canonical" href="{SITE}{uk_url(slug)}">\n' + hreflang(slug), 1)
    if s != s0: open(f, 'w', encoding='utf-8').write(s)
    return '<!--HL-->' in s

done = [s for s in (page(*p) for p in PAGES) if s]
bad = [s for s in done if not link_uk(s)]
for s in done:   # одна сторона без пари — Google ігнорує обидві
    if s in bad: os.remove(f'ru/catalog/{s}/index.html')
done = [s for s in done if s not in bad]
# sitemap: додаємо російські адреси (seo.py переписує sitemap, тому запускаємо після нього)
sm = open(SM, encoding='utf-8').read()
sm = re.sub(r'  <url><loc>[^<]*/ru/[^<]*</loc>.*?</url>\n', '', sm)
TODAY = datetime.date.today().isoformat()
sm = sm.replace('</urlset>', ''.join(f'  <url><loc>{SITE}{ru_url(s)}</loc><lastmod>{TODAY}</lastmod><priority>0.7</priority></url>\n' for s in done) + '</urlset>')
open(SM, 'w', encoding='utf-8').write(sm)
print('ru pages:', done, '| без пари:', bad, '| не перекладено:', sorted(MISS)[:20])
