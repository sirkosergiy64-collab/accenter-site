"""SEO-сторінки за стилями: /stil/ , /stil/<стиль>/ , /stil/<стиль>/<категорія>/  (06.12.2026)
Під запити на кшталт «диван в стилі ваби-сабі», «журнальний стіл мінімалізм», «люстра ар-деко».
Додає адреси в sitemap.xml. Запускати після seo.py."""
import json, os, html, datetime, sys
from urllib.parse import quote
sys.path.insert(0, 'scripts')
from styles import STYLES

SITE = 'https://accenter.agency'
TODAY = datetime.date.today().isoformat()
esc = lambda s: html.escape(str(s), quote=True)
fmt = lambda n: f'{n:,}'.replace(',', ' ')
# як звучить «в стилі …» українською
IN = {'Сучасний': 'в сучасному стилі', 'Мінімалізм': 'в стилі мінімалізм', 'Скандинавський': 'в скандинавському стилі',
      'Джапанді': 'в стилі джапанді', 'Ваби-сабі': 'в стилі ваби-сабі', 'Мід-сенчурі': 'в стилі мід-сенчурі',
      'Ар-деко': 'в стилі ар-деко', 'Глем': 'в стилі глем', 'Неокласика': 'в стилі неокласика', 'Класика': 'в класичному стилі',
      'Лофт': 'в стилі лофт', 'Бохо': 'в стилі бохо', 'Східний': 'у східному стилі'}
# категорія (або підкатегорія) → (slug, як називається в заголовку)
GROUPS = [(("М'які меблі", 'dyvany'), 'dyvany', 'Дивани'), (("М'які меблі", 'kutovi'), 'kutovi-dyvany', 'Кутові дивани'),
          (("М'які меблі", 'lizhka'), 'lizhka', 'Ліжка'), (('Крісла', 'dlia-vidpochynku'), 'krisla', 'Крісла'),
          (('Журнальні столи', None), 'zhurnalni-stoly', 'Журнальні столи'), (('Обідні столи', None), 'obidni-stoly', 'Обідні столи'),
          (('Приставні столики', None), 'prystavni-stolyky', 'Приставні столики'),
          (('Буфети', None), 'bufety', 'Буфети й консолі'), (('Комоди', None), 'komody', 'Комоди'), (('ТВ-тумби', None), 'tv-tumby', 'ТВ-тумби'),
          (('Туалетні столики', None), 'tualetni-stolyky', 'Туалетні столики'), (('Шафи й вітрини', None), 'shafy-vitryny', 'Шафи й вітрини'),
          (('Світильники', 'lyustry'), 'lyustry', 'Люстри'), (('Світильники', 'torshery'), 'torshery', 'Торшери'),
          (('Світильники', None), 'svitylnyky', 'Світильники'), (('Картини', None), 'kartyny', 'Картини'),
          (('Меблі для тераси', None), 'terasa', 'Меблі для тераси'), (('Сантехніка', 'vanny'), 'vanny', 'Ванни')]
MIN_STYLE, MIN_COMBO = 8, 6


SOC_HTML = '<!--SOC--><div class="soc" style="flex-basis:100%;width:100%;display:flex;flex-wrap:wrap;align-items:center;justify-content:flex-start;gap:4px 18px;margin-top:8px"><span>Ми в мережі:</span><a href="https://www.instagram.com/accenter.agency/" target="_blank" rel="noopener" aria-label="Accenter у Instagram" style="display:inline-flex;align-items:center;gap:6px;padding:6px 0"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor" stroke="none"/></svg>Instagram</a><a href="https://www.facebook.com/accenter.agency" target="_blank" rel="noopener" aria-label="Accenter у Facebook" style="display:inline-flex;align-items:center;gap:6px;padding:6px 0"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none"><path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z"/></svg>Facebook</a><a href="https://www.threads.com/@accenter.agency" target="_blank" rel="noopener" aria-label="Accenter у Threads" style="display:inline-flex;align-items:center;gap:6px;padding:6px 0"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none"><circle cx="12" cy="12" r="4"/><path d="M16 8v5a3 3 0 0 0 6 0v-1a10 10 0 1 0-3.92 7.94"/></svg>Threads</a><a href="https://t.me/accentr_home" target="_blank" rel="noopener" aria-label="Accenter у Telegram" style="display:inline-flex;align-items:center;gap:6px;padding:6px 0"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none"><path d="M22 2L11 13"/><path d="M22 2l-7 20-4-9-9-4 20-7z"/></svg>Telegram</a><a href="https://www.pinterest.com/accenter_home/" target="_blank" rel="noopener" aria-label="Accenter у Pinterest" style="display:inline-flex;align-items:center;gap:6px;padding:6px 0"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none"><circle cx="12" cy="12" r="9.5"/><path d="M10.6 21.2l1.7-7.8"/><path d="M9.6 10.2c.3-1.9 1.7-3.2 3.6-3.2 2 0 3.4 1.4 3.4 3.3 0 2.5-1.5 4.4-3.6 4.4-1.1 0-1.8-.7-1.6-1.7"/></svg>Pinterest</a></div><!--/SOC-->'

def load():
    D = json.load(open('catalog/data.json', encoding='utf-8'))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from price_guard import strip   # ACC-01: аномальну ціну на сторінки стилів не виводимо
    strip(D, 'catalog/data.json → seo_styles.py')
    try: H = set(json.load(open('catalog/hidden.json', encoding='utf-8')))
    except Exception: H = set()
    return [d for d in D if d['a'] not in H and d['p'] and d['p'][0][1] is not None]


def items_of(D, sname, grp=None):
    out = [d for d in D if sname in (d.get('st') or [])]
    if grp:
        (c, sc), *_ = grp
        out = [d for d in out if d['c'] == c and (sc is None or d.get('sc') == sc)]
    return out


def combos(D):
    """[(стиль, slug стилю, група, кількість)] — сторінки, які варто мати."""
    res = []
    for n, sl, *_ in STYLES:
        if len(items_of(D, n)) < MIN_STYLE: continue
        for g in GROUPS:
            k = len(items_of(D, n, g))
            if k >= MIN_COMBO: res.append((n, sl, g, k))
    return res


def lo(items): return min(min(r[1] for r in d['p'] if r[1] is not None) for d in items)


def card(d, k):
    p = [r[1] for r in d['p'] if r[1] is not None]
    pr = f'від ${fmt(min(p))}' if len(set(p)) > 1 else f'${fmt(p[0])}'
    return (f'<article class="c t"><a class="tl" href="/catalog/m/{esc(d["a"])}/"><img src="/catalog/img/{esc(d["a"])}.jpg?v={d.get("iv","")}" alt="{esc(d["n"])}" loading="{"eager" if k < 6 else "lazy"}" width="400" height="400">'
            f'<div class="ti"><span class="art">{esc(d["a"])}</span><h2>{esc(d["n"])}</h2><b class="tp">{pr}</b></div></a></article>')


def page(path, title, desc, h1, crumbs, lead, items, extra, filt):
    STYLE = open('scripts/seo_style.css', encoding='utf-8').read()
    GTAG = open('scripts/gtag.html', encoding='utf-8').read()
    TILES = ('.grid.g2{grid-template-columns:repeat(2,1fr);gap:10px}@media(min-width:700px){.grid.g2{grid-template-columns:repeat(3,1fr);gap:14px}}'
             '.slinks{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 0}.slinks a{display:inline-flex;align-items:center;min-height:40px;padding:0 14px;border-radius:99px;border:1px solid #d8cdb9;text-decoration:none;color:inherit;font:500 14px Inter,sans-serif}'
             '.slinks a b{font-weight:400;color:#8f877b;margin-left:6px}.about h2{font:500 22px Lora,serif;margin:22px 0 8px}')
    ld = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': h1, 'numberOfItems': len(items),
          'itemListElement': [{'@type': 'ListItem', 'position': n + 1, 'url': f'{SITE}/catalog/m/{d["a"]}/', 'name': d['n']} for n, d in enumerate(items[:60])]}
    bc = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': SITE + u} for i, (n, u) in enumerate(crumbs)]}
    crumb_html = ' / '.join(f'<a href="{u}">{esc(n)}</a>' for n, u in crumbs[:-1]) + f' / {esc(crumbs[-1][0])}'
    out = f'''<!DOCTYPE html>
<html lang="uk">
<head>
{GTAG}<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{SITE}{path}">
<meta property="og:type" content="website">
<meta property="og:title" content="{esc(h1)} — Accenter">
<meta property="og:description" content="{esc(desc)}">
{f'<meta property="og:image" content="{SITE}/catalog/img/{esc(items[0]["a"])}.jpg">' if items else ''}
<meta property="og:url" content="{SITE}{path}">
<link rel="icon" href="/assets/logo.jpg">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Lora:wght@400;500&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<script type="application/ld+json">{json.dumps(bc, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>{STYLE}{TILES}</style>
</head>
<body>
<nav><div class="wrap"><a class="brand" href="/"><img src="/assets/logo.jpg" alt="">ACCENTER</a><a class="btn" href="/catalog/?{filt}">Фільтри й кошик</a></div></nav>
<header><div class="wrap">
 <p class="crumbs">{crumb_html}</p>
 <h1>{esc(h1)}</h1>
 <p class="cnt"></p>
</div></header>
<main class="wrap"><div class="grid g2">
{chr(10).join(card(d, k) for k, d in enumerate(items))}
</div></main>
<section class="wrap about">
 <p class="lead">{esc(lead)}</p>
 {extra}
 <p class="note">Виготовлення під замовлення: змінимо розмір, колір чи оздоблення. Ціни під ключ — з доставкою до Львова: залізницею 30–40 днів або морем 2–2,5 місяця.</p>
</section>
<footer><div class="wrap"><span>Accenter · дизайнерські меблі · 073 505 85 04</span>
<span><a href="https://t.me/accentrua">Telegram</a> · <a href="viber://chat?number=%2B380735058504">Viber</a></span>{SOC_HTML}</div></footer>
<script src="/assets/fav.js?v=2" defer></script>
</body>
</html>
'''
    os.makedirs('.' + path, exist_ok=True)
    open('.' + path + 'index.html', 'w', encoding='utf-8').write(out)


def build():
    import shutil; shutil.rmtree('stil', ignore_errors=True)
    D = load(); C = combos(D); urls = []
    live = [(n, sl, al, tip, intro) for n, sl, al, tip, intro in STYLES if len(items_of(D, n)) >= MIN_STYLE]
    # індекс стилів
    links = ''.join(f'<a href="/stil/{sl}/">{esc(n)}<b>{len(items_of(D, n))}</b></a>' for n, sl, *_ in live)
    defs = ''.join(f'<h2>{esc(n)}</h2><p>{esc(intro)}</p>' for n, sl, al, tip, intro in live)
    page('/stil/', 'Меблі за стилем інтер’єру: мінімалізм, ваби-сабі, мід-сенчурі, глем | Accenter',
         'Дизайнерські меблі за стилем інтер’єру: ' + ', '.join(n.lower() for n, *_ in live) + '. Доставка в Україну.',
         'Меблі за стилем інтер’єру', [('Головна', '/'), ('Каталог', '/catalog/'), ('Стилі', '/stil/')],
         'Оберіть стиль — покажемо меблі, світло й декор, які в нього вписуються. Назви стилів — як у дизайнерів інтер’єру.',
         [], f'<div class="slinks">{links}</div>{defs}', '')
    urls.append('/stil/')
    for n, sl, al, tip, intro in live:
        it = items_of(D, n); its = sorted(it, key=lambda d: (d['c'], d['a']))
        cl = [c for c in C if c[1] == sl]
        sub = ''.join(f'<a href="/stil/{sl}/{g[1]}/">{esc(g[2])}<b>{k}</b></a>' for _, _, g, k in cl)
        oth = ''.join(f'<a href="/stil/{s2}/">{esc(n2)}</a>' for n2, s2, *_ in live if s2 != sl)
        syn = ', '.join(a for a in al if a.lower() != n.lower())
        page(f'/stil/{sl}/', f'Меблі {IN[n]} — купити, ціни від ${fmt(lo(it))} | Accenter',
             f'Меблі {IN[n]} ({syn}): дивани, столи, світильники й декор. {len(it)} моделей, ціни від ${fmt(lo(it))}, доставка в Україну.',
             f'Меблі {IN[n]}', [('Головна', '/'), ('Стилі', '/stil/'), (n, f'/stil/{sl}/')],
             f'{intro} Також шукають як: {syn}.', its,
             (f'<h2>За типом меблів</h2><div class="slinks">{sub}</div>' if sub else '') + f'<h2>Інші стилі</h2><div class="slinks">{oth}</div>',
             's=' + quote(n))
        urls.append(f'/stil/{sl}/')
    for n, sl, g, k in C:
        (c, sc), gs, gn = g
        it = items_of(D, n, g)
        al = next(a for nn, s2, a, *_ in STYLES if nn == n)
        sib = ''.join(f'<a href="/stil/{sl}/{g2[1]}/">{esc(g2[2])}<b>{k2}</b></a>' for n2, s2, g2, k2 in C if s2 == sl and g2[1] != gs)
        same = ''.join(f'<a href="/stil/{s2}/{gs}/">{esc(gn)} {esc(IN[n2])}</a>' for n2, s2, g2, k2 in C if g2[1] == gs and s2 != sl)
        page(f'/stil/{sl}/{gs}/', f'{gn} {IN[n]} — купити, ціни від ${fmt(lo(it))} | Accenter',
             f'{gn} {IN[n]} ({", ".join(al[:3])}): {len(it)} моделей, ціни від ${fmt(lo(it))}. Виготовлення під замовлення, доставка в Україну та Європу.',
             f'{gn} {IN[n]}', [('Головна', '/'), ('Стилі', '/stil/'), (n, f'/stil/{sl}/'), (gn, f'/stil/{sl}/{gs}/')],
             f'{gn} {IN[n]} — {len(it)} моделей з фабрик, що виготовляють меблі для дизайнерських проєктів. '
             + next(intro for nn, *_, intro in STYLES if nn == n), it,
             (f'<h2>Ще {IN[n]}</h2><div class="slinks">{sib}</div>' if sib else '') + (f'<h2>{esc(gn)} в інших стилях</h2><div class="slinks">{same}</div>' if same else ''),
             f'cat={quote(c)}' + (f'&sc={sc}' if sc else '') + '&s=' + quote(n))
        urls.append(f'/stil/{sl}/{gs}/')
    # sitemap
    sm = open('sitemap.xml', encoding='utf-8').read()
    add = ''.join(f'  <url><loc>{SITE}{u}</loc><lastmod>{TODAY}</lastmod><priority>{"0.8" if u.count("/") <= 3 else "0.7"}</priority></url>\n' for u in urls if f'{SITE}{u}<' not in sm)
    open('sitemap.xml', 'w', encoding='utf-8').write(sm.replace('</urlset>', add + '</urlset>'))
    return urls


if __name__ == '__main__':
    u = build(); print('stil pages:', len(u))
