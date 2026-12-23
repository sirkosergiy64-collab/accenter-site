"""Каталог за матеріалами: /materialy/ , /materialy/<матеріал>/ , /materialy/<матеріал>/<категорія>/  (23.12.2026)
Як у дизайнерів: букле, велюр, травертин, мармур, латунь, горіх, дуб, ротанг, натуральна шкіра.
Матеріал беремо лише з поля «Матеріали» картки (d['m']); імітації («під латунь», «керамограніт під мармур», екошкіра) не рахуємо.
Сторінки будує той самий шаблон, що й стилі (seo_styles.page). Запускати після seo_styles.py."""
import re, shutil, sys
from urllib.parse import quote
sys.path.insert(0, 'scripts')
from seo_styles import load, page, lo, GROUPS, SM, SITE, TODAY, esc
from uah import uah

# назва, slug, «з чого» (родовий для заголовка), що шукаємо, що відкидаємо (імітації), короткий опис
MATS = [
    ('Букле', 'bukle', 'з букле', r'букле', r'≈',
     'Букле — тканина з петельною пряжею, м’яка й фактурна. Добре тримає форму на округлих диванах і кріслах.'),
    ('Велюр і оксамит', 'veliur', 'з велюру й оксамиту', r'велюр|оксамит', r'еко',
     'Велюр і оксамит — тканини з коротким ворсом: глибокий колір і м’який блиск, особливо у вечірньому світлі.'),
    ('Травертин', 'travertyn', 'з травертину', r'травертин', r'під |імітац|малюнк|рисунк|шпон|декоратив|штучн|типу|текстур|подібн|або керамограніт',
     'Травертин — натуральний камінь з порами й теплим відтінком. Тут лише справжній травертин, без керамограніту «під травертин».'),
    ('Мармур', 'marmur', 'з мармуру', r'мармур', r'під |імітац|рисунк|штучн|плівк|мармуроподіб|мікрокристал|за описом|або|типу|тип\)|малюнк|мармуров|текстур',
     'Мармур — натуральний камінь із живим малюнком прожилок: кожна стільниця трохи інша. Імітації сюди не потрапляють.'),
    ('Латунь', 'latun', 'з латуні', r'латун', r'під |кольор|колір|≈|гальван|або',
     'Латунь — сплав міді, який з роками темнішає й набуває патини. Без металу «під латунь».'),
    ('Горіх', 'horikh', 'з горіха', r'горіх', r'під |колір|кольор|тон|рисунк|рельєф|декоратив|узор|малюнк|текстур',
     'Горіх, зокрема американський чорний: натуральне дерево або шпон з темною теплою текстурою.'),
    ('Дуб', 'dub', 'з дуба', r'\bдуб(?!лен)', r'під |колір|кольор|тон',
     'Дуб — щільне натуральне дерево з виразними волокнами: білий, червоний, копчений.'),
    ('Ротанг', 'rotanh', 'з ротангу', r'ротанг|ратан', r'імітац|паперов',
     'Ротанг ручного плетіння: натуральний для інтер’єру й поліетиленовий для тераси, який не боїться дощу й сонця.'),
    ('Натуральна шкіра', 'shkira', 'з натуральної шкіри',
     r'натуральн\w*\s+(\w+\s+)?шкір|шкір\w*\s+наппа|наппа|сідельн\w*\s+шкір|ялович\w*\s+шкір', r'імітац|штучн|еко',
     'Натуральна шкіра: наппа, сідельна, яловича. Екошкіру й мікрофібру сюди не беремо.'),
]
MIN_MAT, MIN_COMBO = 8, 6


def has(d, inc, exc):
    return any(re.search(inc, x, re.I) and not re.search(exc, x, re.I) for x in (d.get('m') or []))


def items_of(D, mat, grp=None):
    _, _, _, inc, exc, _ = mat
    out = [d for d in D if has(d, inc, exc)]
    if grp:
        (c, sc), *_ = grp
        out = [d for d in out if d['c'] == c and (sc is None or d.get('sc') == sc)]
    return sorted(out, key=lambda d: (d['c'], d['a']))


def build():
    shutil.rmtree('materialy', ignore_errors=True)
    D = load(); urls = []
    live = [m for m in MATS if len(items_of(D, m)) >= MIN_MAT]
    combos = [(m, g, len(items_of(D, m, g))) for m in live for g in GROUPS if len(items_of(D, m, g)) >= MIN_COMBO]
    links = ''.join(f'<a href="/materialy/{m[1]}/">{esc(m[0])}<b>{len(items_of(D, m))}</b></a>' for m in live)
    defs = ''.join(f'<h2>{esc(m[0])}</h2><p>{esc(m[5])}</p>' for m in live)
    page('/materialy/', 'Меблі за матеріалом: букле, травертин, мармур, латунь, горіх | Accenter',
         'Дизайнерські меблі за матеріалом: ' + ', '.join(m[0].lower() for m in live) + '. Виготовлення під замовлення, доставка в Україну.',
         'Меблі за матеріалом', [('Головна', '/'), ('Каталог', '/catalog/'), ('Матеріали', '/materialy/')],
         'Оберіть матеріал — покажемо моделі, у яких він справжній, а не імітація.',
         [], f'<div class="slinks">{links}</div>{defs}', '')
    urls.append('/materialy/')
    for m in live:
        n, sl, z, *_, intro = m
        it = items_of(D, m)
        sub = ''.join(f'<a href="/materialy/{sl}/{g[1]}/">{esc(g[2])}<b>{k}</b></a>' for m2, g, k in combos if m2 is m)
        oth = ''.join(f'<a href="/materialy/{m2[1]}/">{esc(m2[0])}</a>' for m2 in live if m2 is not m)
        page(f'/materialy/{sl}/', f'Меблі {z} — купити, ціни від {uah(lo(it))} | Accenter',
             f'Дизайнерські меблі {z}: {len(it)} моделей, ціни від {uah(lo(it))}. Виготовлення під замовлення, доставка в Україну та Європу.',
             f'Меблі {z}', [('Головна', '/'), ('Матеріали', '/materialy/'), (n, f'/materialy/{sl}/')],
             intro, it,
             (f'<h2>За типом меблів</h2><div class="slinks">{sub}</div>' if sub else '') + f'<h2>Інші матеріали</h2><div class="slinks">{oth}</div>',
             '')
        urls.append(f'/materialy/{sl}/')
    for m, g, k in combos:
        n, sl, z, *_, intro = m
        (c, sc), gs, gn = g
        it = items_of(D, m, g)
        sib = ''.join(f'<a href="/materialy/{sl}/{g2[1]}/">{esc(g2[2])}<b>{k2}</b></a>' for m2, g2, k2 in combos if m2 is m and g2[1] != gs)
        same = ''.join(f'<a href="/materialy/{m2[1]}/{gs}/">{esc(gn)} {esc(m2[2])}</a>' for m2, g2, k2 in combos if g2[1] == gs and m2 is not m)
        page(f'/materialy/{sl}/{gs}/', f'{gn} {z} — купити, ціни від {uah(lo(it))} | Accenter',
             f'{gn} {z}: {len(it)} моделей, ціни від {uah(lo(it))}. Виготовлення під замовлення, доставка в Україну та Європу.',
             f'{gn} {z}', [('Головна', '/'), ('Матеріали', '/materialy/'), (n, f'/materialy/{sl}/'), (gn, f'/materialy/{sl}/{gs}/')],
             f'{gn} {z} — {len(it)} моделей. {intro}', it,
             (f'<h2>Ще {z}</h2><div class="slinks">{sib}</div>' if sib else '') + (f'<h2>{esc(gn)} з інших матеріалів</h2><div class="slinks">{same}</div>' if same else ''),
             f'cat={quote(c)}' + (f'&sc={sc}' if sc else ''))
        urls.append(f'/materialy/{sl}/{gs}/')
    sm = open(SM, encoding='utf-8').read()
    sm = re.sub(r'\s*<url><loc>[^<]*/materialy/[^<]*</loc>.*?</url>', '', sm)
    add = ''.join(f'  <url><loc>{SITE}{u}</loc><lastmod>{TODAY}</lastmod><priority>0.7</priority></url>\n' for u in urls)
    open(SM, 'w', encoding='utf-8').write(sm.replace('</urlset>', add + '</urlset>'))
    return urls, live, combos


if __name__ == '__main__':
    u, live, combos = build()
    print('materialy pages:', len(u))
    D = load()
    for m in live: print(' ', m[0], len(items_of(D, m)))
    for m, g, k in combos: print('   ', m[0], '×', g[2], k)
