"""Генерує SEO-сторінки категорій (/catalog/<slug>/), sitemap.xml, robots.txt.
Запуск з кореня репозиторію: python3 scripts/seo.py"""
import json, os, re, html, collections, datetime
from urllib.parse import quote
import sys as _s0; _s0.path.insert(0, 'scripts')
from uah import uah, uah_n
SM = 'ops/sitemap_all.xml'  # робочий список усіх адрес; sitemap.xml і його частини будує scripts/sitemaps.py

SITE = 'https://accenter.agency'
D = json.load(open('catalog/data.json', encoding='utf-8'))
import glob as _g
for _f in sorted(_g.glob('catalog/pending*.json')):
    D += json.load(open(_f, encoding='utf-8'))
CATS = list(dict.fromkeys(d['c'] for d in D))
TODAY = datetime.date.today().isoformat()

PAGES = [  # категорія, slug, H1, ключова фраза для title, де стоїть
    ('Журнальні столи', 'zhurnalni-stoly', 'Дизайнерські журнальні столи', 'Журнальні столи з мармуру та керамограніту', 'у вітальню'),
    ('Буфети', 'bufety', 'Буфети й консолі', 'Дизайнерські буфети й консолі', 'у вітальню, їдальню чи передпокій'),
    ('Обідні столи', 'obidni-stoly', 'Дизайнерські обідні столи', 'Обідні столи з керамограніту та мармуру', 'для кухні та їдальні'),
    ('Приставні столики', 'prystavni-stolyky', 'Приставні столики', 'Дизайнерські приставні столики', 'біля дивана чи ліжка'),
    ('Комоди', 'komody', 'Дизайнерські комоди', 'Дизайнерські комоди купити', 'у спальню чи вітальню'),
    ('Туалетні столики', 'tualetni-stolyky', 'Туалетні столики', 'Дизайнерські туалетні столики', 'для спальні та гардеробної'),
    ('Шафи й вітрини', 'shafy-vitryny', 'Шафи й вітрини', 'Дизайнерські шафи та вітрини', 'для вітальні та їдальні'),
    ('ТВ-тумби', 'tv-tumby', 'Дизайнерські ТВ-тумби', 'Дизайнерські ТВ-тумби', 'у вітальню'),
    ('Крісла', 'krisla', 'Дизайнерські крісла', 'Дизайнерські крісла: офісні та для відпочинку', 'у кабінет, вітальню чи спальню'),
    ('Сантехніка', 'santekhnika', 'Дизайнерські ванни й умивальники', 'Окремостоячі ванни та умивальники з литого каменю і смоли', 'у ванну кімнату'),
    ('Меблі для тераси', 'terasa', 'Меблі для тераси й саду', 'Дизайнерські меблі для тераси, саду та басейну', 'на терасу, у сад чи біля басейну'),
    ('Вогонь і гриль', 'vohon-i-hryl', 'Вогонь і гриль', 'Грилі, печі для піци, вуличні кухні та вогнища', 'на терасу, у сад чи заміський будинок'),
    ('Перголи й альтанки', 'perholy-altanky', 'Перголи й альтанки', 'Перголи й альтанки для саду', 'на терасу, у сад чи двір'),
    ("М'які меблі", 'miaki-mebli', 'Дивани та ліжка', 'Сучасні дивани та ліжка під замовлення', 'у вітальню та спальню'),
    ('Картини', 'kartyny', 'Картини ручної роботи', 'Інтер’єрні картини ручної роботи під замовлення', 'у вітальню, спальню чи передпокій'),
    ('Арт-об’єкти', 'dekor', 'Декор і арт-об’єкти', 'Інтер’єрні скульптури й арт-світильники', 'у вітальню, хол чи передпокій'),
    ('Світильники', 'svitylnyky', 'Дизайнерські світильники', 'Дизайнерські світильники: люстри, бра, настільні лампи', 'у вітальню, спальню й їдальню'),
]
CDESC = {
    'Журнальні столи': 'Журнальні столи з мармуру, травертину й керамограніту, з горіха та дуба: натуральні матеріали, основи з нержавіючої сталі, ручна обробка каменю.',
    'Буфети': 'Буфети й консолі з горіха, ясена й дуба, фасади з мармуру та керамограніту, фурнітура з нержавіючої сталі й латуні, дверцята з доводчиками.',
    'Обідні столи': 'Обідні столи зі стільницями з керамограніту, мармуру й травертину, з горіха та ясена — на основах з нержавіючої сталі.',
    'Приставні столики': 'Приставні столики з мармуру, травертину й керамограніту, з горіха та латуні — акцент біля дивана, крісла чи ліжка.',
    'Комоди': 'Комоди з горіха (зокрема американського), ясена й дуба, з мармуром і керамогранітом: якісна фурнітура, шухляди з плавним закриванням, плити класу E0–E1.',
    'Туалетні столики': 'Туалетні столики з горіха й дуба, з натуральною шкірою та дзеркалами: шухляди з тихим закриванням, частина моделей з LED-підсвіткою.',
    'Шафи й вітрини': 'Шафи, вітрини з підсвіткою й гардеробні острови: горіх і ясен, скло, мармур, лаковані фасади, дверцята з доводчиками.',
    'ТВ-тумби': 'ТВ-тумби з керамограніту й мармуру, з натурального дерева: фурнітура з нержавіючої сталі, шухляди з плавним закриванням.',
    'Крісла': 'Крісла для кабінету, відпочинку та їдальні: натуральна шкіра й тканина, каркаси з горіха та ясена, алюміній і сталь.',
    'Сантехніка': 'Окремостоячі ванни та умивальники з травертину, натурального каменю й литої смоли — для ванної кімнати як у готелі.',
    'Меблі для тераси': 'Меблі для тераси, саду й басейну: алюміній, тик, мотузкове плетіння й ротанг, вуличні тканини.',
    'Вогонь і гриль': 'Грилі, печі для піци, вуличні кухні та вогнища з нержавіючої сталі — на газі, вугіллі чи дровах.',
    'Перголи й альтанки': 'Перголи й альтанки 3 × 3 і 3 × 4 м: алюмінієві з поворотними ламелями даху й сталеві з суцільним дахом. Приїжджають комплектом для складання.',
    "М'які меблі": 'Дивани й ліжка під замовлення: натуральна шкіра або тканина, каркаси з натурального дерева — горіха, дуба, ясена.',
    'Картини': 'Картини ручної роботи: художник пише кожну на полотні акрилом і фактурною пастою — це не друк.',
    'Арт-об’єкти': 'Інтер’єрні скульптури й арт-світильники зі смоли, скла та металу, частина з LED-підсвіткою.',
    'Світильники': 'Люстри, підвісні, настінні й настільні світильники та торшери: латунь, скло, алебастр, мармур і тканина, багато моделей з LED.',
}
esc = lambda s: html.escape(str(s), quote=True)
import sys as _sys; _sys.path.insert(0, 'scripts')
try:
    import seo_styles as _ss; _CMB = _ss.combos(_ss.load()); _IN = _ss.IN
except Exception: _CMB, _IN = [], {}
try:
    import seo_materials as _sm; _MD = _sm.load(); _MCMB = [(m, g) for m in _sm.MATS if len(_sm.items_of(_MD, m)) >= _sm.MIN_MAT for g in _ss.GROUPS if len(_sm.items_of(_MD, m, g)) >= _sm.MIN_COMBO]
except Exception: _MCMB = []
SOC_HTML = '<!--SOC--><div class="soc" style="flex-basis:100%;width:100%;display:flex;flex-wrap:wrap;align-items:center;justify-content:flex-start;gap:4px 18px;margin-top:8px"><span>Ми в мережі:</span><a href="https://www.instagram.com/accenter.agency/" target="_blank" rel="noopener" aria-label="Accenter у Instagram" style="display:inline-flex;align-items:center;gap:6px;padding:6px 0"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor" stroke="none"/></svg>Instagram</a><a href="https://www.facebook.com/accenter.agency" target="_blank" rel="noopener" aria-label="Accenter у Facebook" style="display:inline-flex;align-items:center;gap:6px;padding:6px 0"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none"><path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z"/></svg>Facebook</a><a href="https://www.threads.com/@accenter.agency" target="_blank" rel="noopener" aria-label="Accenter у Threads" style="display:inline-flex;align-items:center;gap:6px;padding:6px 0"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none"><circle cx="12" cy="12" r="4"/><path d="M16 8v5a3 3 0 0 0 6 0v-1a10 10 0 1 0-3.92 7.94"/></svg>Threads</a><a href="https://t.me/accentr_home" target="_blank" rel="noopener" aria-label="Accenter у Telegram" style="display:inline-flex;align-items:center;gap:6px;padding:6px 0"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none"><path d="M22 2L11 13"/><path d="M22 2l-7 20-4-9-9-4 20-7z"/></svg>Telegram</a><a href="https://www.pinterest.com/accenter_home/" target="_blank" rel="noopener" aria-label="Accenter у Pinterest" style="display:inline-flex;align-items:center;gap:6px;padding:6px 0"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none"><circle cx="12" cy="12" r="9.5"/><path d="M10.6 21.2l1.7-7.8"/><path d="M9.6 10.2c.3-1.9 1.7-3.2 3.6-3.2 2 0 3.4 1.4 3.4 3.3 0 2.5-1.5 4.4-3.6 4.4-1.1 0-1.8-.7-1.6-1.7"/></svg>Pinterest</a></div><!--/SOC-->'

def style_links(cat, sub):
    L = [(n, sl, g) for n, sl, g, k in _CMB if g[0][0] == cat and (sub is None or g[0][1] in (sub, None))]
    if not L: return ''
    return '<section class="wrap more"><h2>За стилем</h2><div class="links">' + ''.join(f'<a href="/stil/{sl}/{g[1]}/">{esc(g[2])} {esc(_IN.get(n, n))}</a>' for n, sl, g in L) + '<a href="/stil/">Усі стилі →</a></div></section>'
def mat_links(cat, sub):
    L = [(m, g) for m, g in _MCMB if g[0][0] == cat and (sub is None or g[0][1] in (sub, None))]
    if not L: return ''
    return '<section class="wrap more"><h2>За матеріалом</h2><div class="links">' + ''.join(f'<a href="/materialy/{m[1]}/{g[1]}/">{esc(g[2])} {esc(m[2])}</a>' for m, g in L) + '<a href="/materialy/">Усі матеріали →</a></div></section>'
fmt = lambda n: f'{n:,}'.replace(',', ' ')
# shippingDetails не додаємо: Google вимагає в ньому термін доставки (deliveryTime), а реального терміну поки немає (Сергій, 22.12)
def price(a, b): return 'за запитом' if a is None else f'${fmt(a)}' if a == b else f'від ${fmt(a)}'
def pl(n,a,b,c):
    m,h=n%10,n%100
    return f'{n} '+(a if m==1 and h!=11 else b if 2<=m<=4 and not 12<=h<=14 else c)
def seamin(d):
    v = [x[0] for x in (d.get('ps') or []) if x and x[0] is not None]
    return min(v) if v else None
def duo(d):
    if d['p'][0][1] is None: return 'ціна за запитом'
    rl = min(r[1] for r in d['p'] if r[1] is not None); sm = seamin(d)
    if sm is not None and sm < rl: return f'від ${fmt(sm)} <small class="sm">морем</small>'   # у плитках найнижча ціна (морем); у картці — обидва варіанти
    return f'від ${fmt(rl)}'
def low(items): return min(min([r[1] for r in d['p'] if r[1] is not None] + ([seamin(d)] if seamin(d) is not None else [])) for d in items if d['p'][0][1] is not None)
def top(items, key, n):
    return [k for k, _ in collections.Counter(x for d in items for x in d[key]).most_common(n)]

STYLE = open('scripts/seo_style.css', encoding='utf-8').read()
TILES = ('.grid.g2{grid-template-columns:repeat(2,1fr);gap:10px}@media(min-width:700px){.grid.g2{grid-template-columns:repeat(3,1fr);gap:14px}}'
         '@media(min-width:1050px){.grid.g2{grid-template-columns:repeat(4,1fr)}}'
         '.c.t img{height:auto;aspect-ratio:1;object-fit:cover}.c.t .tl{display:flex;flex-direction:column;height:100%;text-decoration:none;color:inherit}.c.t .ti{padding:9px 11px 12px;display:flex;flex-direction:column;gap:3px;flex:1}'
         '.c.t .art{font-size:11.5px}.c.t h2{font:500 15px/1.25 Lora,Georgia,serif;margin:0;color:#1d1a16}.c.t .tp{margin-top:auto;padding-top:4px;font:700 14.5px Inter,sans-serif;color:#1d1a16}.c.t .tp .tr{display:block;font-weight:500;font-size:12.5px;color:#6b6258;margin-top:2px}'
         '.c.t .hf{width:34px;height:34px;top:8px;right:8px}.c.t .hf svg{width:17px;height:17px}'
         '.chips{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 0}.chips::-webkit-scrollbar{display:none}.chips a{flex:none;display:inline-flex;align-items:center;gap:6px;min-height:38px;padding:0 15px;border-radius:99px;border:1px solid #5a5246;color:#e9e1d3;text-decoration:none;font:500 14px Inter,sans-serif}.chips a i{font-style:normal;color:#a99f8f;font-size:12.5px}.chips a.on{background:var(--gold);border-color:var(--gold);color:#1d1a16}.chips a.on i{color:#3b3328}'
         'p.cnt{margin:6px 0 0;color:#cfc6b8;font-size:14px}.about{margin-top:26px}.about .lead{color:#4a453e}.about .note{color:#6b6258;font-size:14px}')
LSUB = [('lyustry', 'Люстри та підвіси', 'Дизайнерські люстри та підвісні світильники'), ('torshery', 'Торшери', 'Дизайнерські торшери'),
        ('bra', 'Бра', 'Дизайнерські бра'), ('nastilni', 'Настільні лампи', 'Дизайнерські настільні лампи'), ('nichnyky', 'Нічники', 'Дизайнерські нічники')]
KSUB = [('ofisni', 'Офісні крісла', 'Дизайнерські офісні крісла'), ('dlia-vidpochynku', 'Крісла для відпочинку', 'Лаунж-крісла для відпочинку'),
        ('obidni', 'Обідні крісла', 'Обідні крісла та стільці')]
INTRO = {'santekhnika/kolorovi': 'Тут зібрані ванни, у яких головний колір: пильна троянда, м’ятний, персиковий, кремовий, оливковий, бірюзовий, лимонний, винний. Є матові зі штучного каменю, одного тону зовні й усередині або зі світлою чашею, і прозорі з кольорової смоли. Акрилових тут немає. До прозорої ванни можна взяти умивальник у тому самому кольорі, готові пари зібрані в розділі «Комплекти в колір».',
         'santekhnika/komplekty': 'Ванна й умивальник з однієї прозорої смоли та в одному кольорі. Ціна комплекту дорівнює сумі двох речей, тому кожну можна взяти й окремо.',
         'komody': 'У каталозі є сучасні, мінімалістичні та класичні комоди. Класичні моделі з вигнутими фасадами, різьбленням, ручним розписом, золоченням і перламутровою мушлею зібрані в добірці «Класичні комоди».',
         'komody/klasychni': 'Класичний комод пасує до спальні чи вітальні в класичному стилі або в неокласиці. Тут зібрані моделі з вигнутими фасадами, різьбленим карнизом, канелюрами, ручним розписом і сусальним золотом, а також комоди з фасадами з натуральної перламутрової мушлі. Кожен комод виготовляємо під замовлення.',
         'santekhnika/smola': 'Ванни й умивальники зі смоли — прозорі, зі світлом, що проходить крізь матеріал. Форми: овальні, круглі, у формі човна чи мушлі, з рельєфом води, а також умивальники-колони з прозорою чашею. Кольори: бурштиновий, винний, блакитний, синій, оливковий, димчастий та інші — відтінок підбираємо під ваш інтер\'єр. Смола — сучасний матеріал: легша за камінь, гладка й тепла на дотик.'}
PIN = {'Крісла': ('CS-15061',), 'Світильники': ('LT-C9016',), 'Сантехніка': ('VN-01002',), 'Меблі для тераси': ('TR-01003',), 'Вогонь і гриль': ('FG-01026',), 'Перголи й альтанки': ('PG-41001',), "М'які меблі": ('SF-01010', 'LZ-01019')}  # перша модель у категорії (і фото для соцмереж)
BSUB = [('kolorovi', 'Кольорові ванни', 'Кольорові ванни зі штучного каменю та прозорої смоли'), ('komplekty', 'Комплекти в колір', 'Комплекти: ванна й умивальник в одному кольорі'), ('vanny', 'Ванни', 'Окремостоячі ванни з литого каменю'), ('smola', 'Зі смоли', 'Прозорі ванни й умивальники зі смоли'), ('umyvalnyky', 'Накладні умивальники', 'Накладні умивальники'), ('pidlohovi', 'Підлогові умивальники', 'Підлогові умивальники-колони')]
TSUB = [('dyvany', 'Дивани й комплекти', 'Садові дивани та комплекти'), ('obidni', 'Обідні групи', 'Обідні групи для тераси'), ('krisla', 'Крісла', 'Садові крісла для відпочинку'), ('shezlonhy', 'Шезлонги', 'Шезлонги для басейну'), ('lizhka', 'Вуличні ліжка', 'Вуличні ліжка й дейбеди'), ('hoidalky', 'Гойдалки й підвісні крісла', 'Садові гойдалки та підвісні крісла'), ('parasoli', 'Парасолі', 'Садові парасолі')]
FSUB = [('kukhni', 'Вуличні кухні', 'Вуличні кухні та барбекю-острови'), ('hryli', 'Грилі й барбекю', 'Газові, вугільні й аргентинські грилі'), ('kamado', 'Камадо', 'Керамічні грилі камадо'), ('pechi', 'Печі для піци', 'Печі для піци на дровах і газі'), ('vohnyshcha', 'Вогнища й каміни', 'Чаші для вогню, вуличні каміни й обігрівачі')]
PSUB = [('perholy', 'Перголи', 'Алюмінієві перголи з поворотним дахом'), ('altanky', 'Альтанки', 'Альтанки для саду з алюмінію й сталі')]
MSUB = [('dyvany', 'Дивани', 'Сучасні дивани'), ('kutovi', 'Кутові та модульні', 'Кутові та модульні дивани'), ('lizhka', 'Ліжка', 'Двоспальні ліжка')]
KOMSUB = [('klasychni', 'Класичні', 'Класичні комоди')]
# підсторінки, які відбирають моделі за стилем (поле st), а не за підкатегорією sc
STSUB = {('Комоди', 'klasychni'): {'Класика', 'Неокласика'}, ('Сантехніка', 'kolorovi'): set()}
KOLIR = {'Червоний', 'Рожевий', 'Жовтий', 'Зелений', 'Синій', 'Теракотовий'}
MARMUR = {'VN-01019', 'VN-01020', 'VN-01021', 'VN-01029', 'VN-01030', 'VN-01032'}   # малюнок під мармур, не однотонні
BEZVAGY = {'VN-01044', 'VN-01045', 'VN-01046', 'VN-01047', 'VN-01048'}   # вага ще не підтверджена
def kolorova(d):   # кольорова ванна зі штучного каменю чи прозорої смоли: нові потрапляють сюди самі, за полем cl
    return (d['a'] not in MARMUR | BEZVAGY and d['n'].startswith('Ванна') and d.get('sc') in ('vanny', 'smola') and not re.search('акрил|травертин', ' '.join(d.get('m') or []).lower())
            and (d['sc'] == 'smola' or bool(KOLIR & set(d.get('cl') or []))))
def barvy(d):   # де біла й кольорова мають різну ціну, у кольорових показуємо ціну кольорової
    k = [i for i, r in enumerate(d['p']) if 'кольорова' in r[0]]
    return {**d, 'p': [d['p'][i] for i in k], 'ps': [d['ps'][i] for i in k]} if k and d.get('ps') else d
def insub(d, cat, sub):
    if sub is None: return True
    if (cat, sub) == ('Сантехніка', 'kolorovi'): return kolorova(d)
    if (cat, sub) in STSUB: return bool(STSUB[(cat, sub)] & set(d.get('st') or []))
    return d.get('sc') == sub
SUBS = {'Світильники': ('svitylnyky', LSUB), 'Крісла': ('krisla', KSUB), 'Сантехніка': ('santekhnika', BSUB), 'Меблі для тераси': ('terasa', TSUB), 'Вогонь і гриль': ('vohon-i-hryl', FSUB), 'Перголи й альтанки': ('perholy-altanky', PSUB), "М'які меблі": ('miaki-mebli', MSUB), 'Комоди': ('komody', KOMSUB)}   # категорія → (slug, підкатегорії)
def lchips(sub, cat='Світильники'):
    base, SUB = SUBS[cat]
    L = [x for x in json.load(open('catalog/data.json', encoding='utf-8')) if x['c'] == cat]
    a = [(base, 'Усі', len(L), sub is None)] + [(f'{base}/{k}', n, sum(1 for x in L if insub(x, cat, k)), sub == k) for k, n, _ in SUB]
    return '<div class="chips">' + ''.join(f'<a href="/catalog/{u}/"{" class=on" if on else ""}>{n}</a>' for u, n, c, on in a if c) + '</div>'
def pl(n):
    return 'модель' if n % 10 == 1 and n % 100 != 11 else ('моделі' if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else 'моделей')
GTAG = open('scripts/gtag.html', encoding='utf-8').read()

def page(cat, slug, h1, kw, where, sub=None):
    items = [d for d in D if d['c'] == cat and insub(d, cat, sub)]
    if sub == 'kolorovi': items = [barvy(d) for d in items]
    items.sort(key=lambda d: d['a'] not in PIN.get(cat, ()))  # закріплені моделі — першими
    if sub == 'kolorovi':
        items.sort(key=lambda d: d.get('nw', ''), reverse=True); items.sort(key=lambda d: d['sc'] == 'smola')   # матові однотонні, нижче прозора смола
    if not items: return None
    chips = lchips(sub, cat) if cat in SUBS else ''
    i = CATS.index(cat)
    mats = [m if m.isupper() or '/' in m else m.lower() for m in top(items, 'mt', 3)]
    if sub == 'kolorovi': mats = ['штучний камінь', 'прозора смола']
    stys = [s.lower() for s in top(items, 's', 3)]
    lo = low(items)
    title = f'{kw} — ціни від {uah(lo)} | Accenter'
    desc = (f'{h1} {where}: ціни від {uah(lo)}. Матеріали: {", ".join(mats)}. '
            f'Стилі: {", ".join(stys)}. Виготовлення під замовлення, доставка в Україну та Європу.')
    lead = (f'{h1} {where} — ціни від ${fmt(lo)}. Найчастіші матеріали: {", ".join(mats)}; '
            f'стилі: {", ".join(stys)}. Виготовляємо під замовлення. '
            f'Доставка з фабрик Китаю в Україну та Європу.')
    cards = []
    for k, d in enumerate(items):
        pr = duo(d)
        if sub == 'kolorovi' and d['sc'] == 'smola' and k and items[k - 1]['sc'] != 'smola':
            cards.append('</div><h2 class="gh" style="font:400 28px Lora,serif;margin:30px 0 14px">Прозора кольорова смола</h2><div class="grid g2">')
        cards.append(
            f'<article class="c t"><a class="tl" href="/catalog/m/{esc(d["a"])}/"><img src="/catalog/img/{esc(d["a"])}.jpg?v={d.get("iv","")}" alt="{esc(d["n"])}" loading="{"eager" if k < 6 else "lazy"}"{" fetchpriority=\"high\"" if k == 0 else ""} width="400" height="400">'
            f'<div class="ti"><span class="art">{esc(d["a"])}</span><h2>{esc(d["n"])}</h2><b class="tp">{pr}</b></div></a></article>')
    ld = {
        '@context': 'https://schema.org', '@type': 'ItemList', 'name': h1,
        'itemListElement': [{'@type': 'ListItem', 'position': n + 1, 'item': {
            '@type': 'Product', 'name': d['n'], 'description': (d.get('x') or d.get('d') or d['n'])[:300], 'sku': d['a'], 'image': f'{SITE}/catalog/img/{d["a"]}.jpg',
            'brand': {'@type': 'Brand', 'name': 'Accenter'},
            **({'offers': {'@type': 'Offer', 'priceCurrency': 'UAH', 'price': uah_n(low([d])),
                       'availability': 'https://schema.org/PreOrder', 'url': f'{SITE}/catalog/m/{d["a"]}/'}} if d['p'][0][1] is not None else {})}}
            for n, d in enumerate(items)]}
    crumbs = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'Accenter', 'item': SITE + '/'},
        {'@type': 'ListItem', 'position': 2, 'name': 'Каталог', 'item': SITE + '/catalog/'},
        {'@type': 'ListItem', 'position': 3, 'name': h1, 'item': f'{SITE}/catalog/{slug}/'}]}
    others = ''.join(f'<a href="/catalog/{s}/">{esc(h)}</a>' for c, s, h, *_ in PAGES if s != slug)
    out = f'''<!DOCTYPE html>
<html lang="uk">
<head>
{GTAG}<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{SITE}/catalog/{slug}/">
<meta property="og:type" content="website">
<meta property="og:title" content="{esc(h1)} — Accenter">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{SITE}/catalog/img/{esc(items[0]["a"])}.jpg">
<meta property="og:url" content="{SITE}/catalog/{slug}/">
<link rel="icon" href="/assets/logo.jpg">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Lora:wght@400;500&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<script type="application/ld+json">{json.dumps(crumbs, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>{STYLE}{TILES}li.dv span{{color:#9a7a3e;font-weight:600;font-size:13px}}.mgr-cta{{display:flex;flex-wrap:wrap;gap:10px;margin:16px 0 4px}}.mgr-cta a{{display:inline-flex;align-items:center;min-height:46px;padding:0 20px;border-radius:99px;font:600 15px Inter,sans-serif;text-decoration:none}}.mgr-cta .m1{{background:var(--gold);color:#1d1a16}}.mgr-cta .m2{{border:1px solid var(--gold);color:var(--gold)}}
</style>
</head>
<body>
<nav><div class="wrap"><a class="brand" href="/"><img src="/assets/logo.jpg" alt="">ACCENTER</a><a class="btn" href="/catalog/?cat={quote(cat)}{('&sc='+sub) if sub and (cat, sub) not in STSUB else ''}">Фільтри й кошик</a></div></nav>
<header><div class="wrap">
 <p class="crumbs"><a href="/">Головна</a> / <a href="/catalog/">Каталог</a> / {f'<a href="/catalog/{SUBS[cat][0]}/">{cat}</a> / ' if sub else ''}{esc(h1)}</p>
 <h1>{esc(h1)}</h1>
 <p class="cnt">{esc(SUBDESC.get(slug) or CDESC.get(cat,''))}<a class="cfl" hidden href="/catalog/?cat={quote(cat)}{('&sc='+sub) if sub and (cat, sub) not in STSUB else ''}&f1=1"></a></p>
 {chips}
</div></header>
<main class="wrap"><div class="grid g2">
{chr(10).join(cards)}
</div></main>
<section class="wrap about">
 <p class="lead">{esc(lead)}</p>
 {f'<p class="lead">{esc(INTRO[slug])}</p>' if slug in INTRO else ''}
 <p class="note">Ціни під ключ — з доставкою до Львова: залізницею 30–40 днів або морем 2–2,5 місяця (дешевше). Оплата в гривнях, безготівково на рахунок ФОП.</p>
 <div class="mgr-cta"><a class="m2" href="tel:+380735058504">073 505 85 04</a></div>
</section>
{style_links(cat, sub)}{mat_links(cat, sub)}<section class="wrap more"><h2>Інші категорії</h2><div class="links">{others}</div></section>
<footer><div class="wrap"><span>Accenter · дизайнерські та авторські меблі · <a href="tel:+380735058504" style="color:inherit;text-decoration:none">073 505 85 04</a></span>{SOC_HTML}</div></footer>
<script src="/assets/fav.js?v=2" defer></script>
<script src="/assets/pager.js?v=1" defer></script>
</body>
</html>
'''
    os.makedirs(f'catalog/{slug}', exist_ok=True)
    open(f'catalog/{slug}/index.html', 'w', encoding='utf-8').write(out)
    return slug

SUBDESC = {'santekhnika/kolorovi': 'Окремостоячі ванни в кольорі: матовий штучний камінь і прозора смола. Без акрилу.', 'santekhnika/komplekty': 'Ванна й умивальник з однієї прозорої смоли, колір у колір.'}
SUBKW = {'santekhnika/kolorovi': 'Кольорова ванна: жовта, рожева, зелена, винна', 'santekhnika/komplekty': 'Ванна й умивальник в одному кольорі', 'komody/klasychni': 'Класичні комоди в спальню та вітальню'}
SUBWHERE = {'santekhnika/kolorovi': 'у ванну кімнату', 'santekhnika/komplekty': 'у ванну кімнату', 'perholy-altanky/perholy': 'на терасу, у сад чи двір', 'perholy-altanky/altanky': 'на терасу чи подвір’я', 'komody/klasychni': 'у спальню, вітальню чи передпокій'}
slugs = [page(*p) for p in PAGES]
for _c, (_b, _SUB) in SUBS.items():   # підкатегорії
    for _k, _n, _h in _SUB:
        _s = page(_c, f'{_b}/{_k}', _h, SUBKW.get(f'{_b}/{_k}', f'{_h}: ціни, фото, доставка в Україну'), SUBWHERE.get(f'{_b}/{_k}', 'у вітальню, спальню й кабінет'), _k)
        if _s: slugs.append(_s)
import vitryna   # розділи-вітрини без товарів (килими): лише коли є фото
for _s in ('kylymy',):
    if vitryna.build(_s, globals()): slugs.append(_s)
urls = [('/', '1.0'), ('/catalog/', '0.9'), ('/designers/', '0.8'), ('/dostavka/', '0.8'), ('/perevirka/', '0.7'), ('/pro-nas/', '0.7'), ('/kontakty/', '0.7'), ('/fabryky/', '0.7'), ('/interier/', '0.7'), ('/stil/', '0.8'), ('/materialy/', '0.8'), ('/faq/', '0.6'), ('/vidguky/', '0.7'), ('/garantiya/', '0.6')] + [(f'/catalog/{s}/', '0.8') for s in slugs]
_keep = ''.join(re.findall(r'  <url><loc>[^<]*/(?:stil|materialy)/[^<]+</loc>.*?</url>\n', open(SM, encoding='utf-8').read())) if os.path.exists(SM) else ''  # сторінки стилів додає seo_styles.py: не губимо їх при перезапуску
open(SM, 'w', encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    ''.join(f'  <url><loc>{SITE}{u}</loc><lastmod>{TODAY}</lastmod><priority>{p}</priority></url>\n' for u, p in urls) + _keep + '</urlset>\n')
open('robots.txt', 'w').write(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')
print('pages:', slugs)
import seo_ru  # російські версії головних категорій (/ru/) і hreflang на українських — після запису сторінок і sitemap
import katalohy  # кнопка «Подивитись каталог» (Telegram) з scripts/katalohy.json
