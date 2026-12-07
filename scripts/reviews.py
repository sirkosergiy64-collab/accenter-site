"""reviews.py — сторінка /vidguky/ з відео-відгуків (ops/reviews.json). Постери копіює з ops/rev у /vidguky/img/.
Відео — з R2 rev/out/. Кожен відгук веде на картку моделі в каталозі."""
import json, os, shutil, html, re
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SITE = 'https://accenter.agency'; R2V = 'https://pub-f0b7a707678b4368b5401dcab3609e1b.r2.dev/rev/out/'
esc = lambda s: html.escape(str(s), quote=True)
RV = json.load(open('ops/reviews.json', encoding='utf-8'))
D = {x['a']: x for x in json.load(open('catalog/data.json', encoding='utf-8'))}
os.makedirs('vidguky/img', exist_ok=True)
fmt = lambda v: f'{v:,.0f}'.replace(',', ' ')
def price(d):
    p = [r[1] for r in d.get('p', []) if r[1] is not None]
    return (f'від ${fmt(min(p))}' if len(set(p)) > 1 else f'${fmt(p[0])}') if p else 'ціна за запитом'
blocks, ld = [], []
for r in RV:
    its = ''
    for it in r['items']:
        if os.path.exists(f'ops/rev/{it["v"]}.jpg'): shutil.copy(f'ops/rev/{it["v"]}.jpg', f'vidguky/img/{it["v"]}.jpg')
        d = D.get(it.get('a'))
        if not d:
            its += (f'<article class="rv"><video controls playsinline preload="none" poster="/vidguky/img/{esc(it["v"])}.jpg"><source src="{R2V}{esc(it["v"])}.mp4" type="video/mp4"></video>'
                    f'<div class="rvb"><h3>{esc(it.get("n", ""))}</h3><p>{esc(it.get("t", ""))}</p>'
                    + (f'<details class="tq"><summary>Текст відгуку</summary><p>«{esc(it["q"])}»</p></details>' if it.get('q') else '') +
                    '<a class="mc" href="https://t.me/accentrua" target="_blank" rel="noopener"><span><b>Хочете таку модель?</b><i>Напишіть — підберемо й розрахуємо з доставкою →</i></span></a></div></article>')
            ld.append({'@context': 'https://schema.org', '@type': 'VideoObject', 'name': it.get('n', ''), 'description': it.get('t') or r['text'],
                       'thumbnailUrl': f'{SITE}/vidguky/img/{it["v"]}.jpg', 'contentUrl': f'{R2V}{it["v"]}.mp4', 'uploadDate': r['date']})
            continue
        its += (f'<article class="rv"><video controls playsinline preload="none" poster="/vidguky/img/{esc(it["v"])}.jpg"><source src="{R2V}{esc(it["v"])}.mp4" type="video/mp4"></video>'
                f'<div class="rvb"><h3>{esc(d["n"])}</h3><p>{esc(it.get("t", ""))}</p>'
                + (f'<details class="tq"><summary>Текст відгуку</summary><p>«{esc(it["q"])}»</p></details>' if it.get('q') else '') +
                f'<a class="mc" href="/catalog/m/{esc(d["a"])}/"><img src="/catalog/img/{esc(d["a"])}.jpg?v={d.get("iv","")}" alt="{esc(d["n"])}" loading="lazy" width="80" height="80">'
                f'<span><small>{esc(d["a"])}</small><b>Ця модель у каталозі</b><i>{price(d)} з доставкою · розрахунок і замовлення →</i></span></a></div></article>')
        ld.append({'@context': 'https://schema.org', '@type': 'VideoObject', 'name': f'{d["n"]} — відео в інтер’єрі', 'description': it.get('t') or r['text'],
                   'thumbnailUrl': f'{SITE}/vidguky/img/{it["v"]}.jpg', 'contentUrl': f'{R2V}{it["v"]}.mp4', 'uploadDate': r['date']})
    blocks.append(f'<section class="rg"><p class="lbl">{esc(r["who"])} · {esc(r["date_h"])}</p><h2>{esc(r["title"])}</h2><p class="txt">{esc(r["text"])}</p><div class="rl">{its}</div></section>')
STYLE = open('scripts/seo_style.css', encoding='utf-8').read(); GTAG = open('scripts/gtag.html', encoding='utf-8').read()
CSS = ('.rg{margin:28px 0 40px}.rg h2{font:500 28px/1.2 Lora,serif;margin:0 0 8px}.lbl{display:inline-block;margin:0 0 10px;padding:4px 12px;border-radius:99px;background:#efe4cf;color:#7a5c25;font:600 12px Inter,sans-serif}'
       '.txt{max-width:46em;color:#4a453e;margin:0 0 18px}.rl{display:grid;gap:18px;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr))}'
       '.rv{background:#fff;border:1px solid var(--line);border-radius:16px;overflow:hidden;display:flex;flex-direction:column}.rv video{width:100%;aspect-ratio:9/16;max-height:72vh;object-fit:cover;background:#111;display:block}'
       '.rvb{padding:14px 16px 16px;display:flex;flex-direction:column;gap:8px;flex:1}.rvb h3{font:500 19px Lora,serif;margin:0}.rvb p{margin:0;font-size:14px;color:#5a544b;flex:1}'
       '.mc{display:flex;gap:12px;align-items:center;text-decoration:none;padding:10px;border-radius:12px;background:#f3ede3}.mc img{width:64px;height:64px;border-radius:10px;object-fit:cover}'
       '.tq summary{cursor:pointer;color:#7a5c25;font:600 13px Inter,sans-serif}.tq p{font-style:italic;margin:6px 0 0}.mc span{display:flex;flex-direction:column}.mc small{color:#8f877b;font-size:12px}.mc b{font-size:15px}.mc i{font-style:normal;color:#7a5c25;font-size:13px;font-weight:600}')
title = 'Відгуки та відео з реальних інтер’єрів | Accenter'
desc = 'Відео наших меблів і світильників після доставки з Китаю й монтажу: реальні інтер’єри, не рендер. Кожна модель є в каталозі з ціною під ключ.'
bc = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'Головна', 'item': SITE + '/'}, {'@type': 'ListItem', 'position': 2, 'name': 'Відгуки', 'item': SITE + '/vidguky/'}]}
og = f'{SITE}/vidguky/img/{RV[0]["items"][0]["v"]}.jpg' if RV and RV[0]['items'] else ''
out = f'''<!DOCTYPE html>
<html lang="uk">
<head>
{GTAG}<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{SITE}/vidguky/">
<meta property="og:type" content="website"><meta property="og:title" content="Відгуки — Accenter"><meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{og}"><meta property="og:url" content="{SITE}/vidguky/">
<link rel="icon" href="/assets/logo.jpg">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Lora:wght@400;500&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<script type="application/ld+json">{json.dumps(bc, ensure_ascii=False)}</script>
{''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)}
<style>{STYLE}{CSS}</style>
</head>
<body>
<nav><div class="wrap"><a class="brand" href="/"><img src="/assets/logo.jpg" alt="">ACCENTER</a><a class="btn" href="/catalog/">Каталог</a></div></nav>
<header><div class="wrap">
 <p class="crumbs"><a href="/">Головна</a> / Відгуки</p>
 <h1>Відгуки й відео з реальних інтер’єрів</h1>
 <p class="lead">Показуємо меблі й світло після доставки з Китаю та монтажу — без рендерів і студійних фото. Кожна модель з відео є в каталозі: там ціна під ключ, розміри й розрахунок.</p>
</div></header>
<main class="wrap">
{chr(10).join(blocks)}
</main>
<footer><div class="wrap"><span>Accenter · дизайнерські меблі · 073 505 85 04</span>
<span><a href="https://t.me/accentrua">Telegram</a> · <a href="viber://chat?number=%2B380735058504">Viber</a></span></div></footer>
</body>
</html>
'''
open('vidguky/index.html', 'w', encoding='utf-8').write(out)
sm = open('sitemap.xml', encoding='utf-8').read()
if '/vidguky/' not in sm:
    sm = sm.replace('</urlset>', f'<url><loc>{SITE}/vidguky/</loc><changefreq>weekly</changefreq><priority>0.7</priority></url>\n</urlset>'); open('sitemap.xml', 'w', encoding='utf-8').write(sm)
print('vidguky', sum(len(r['items']) for r in RV))
