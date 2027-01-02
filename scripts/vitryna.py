"""Вітрина розділу без товарних карток: фото зразків, орієнтовна ціна за м² і кнопка каталогу.
Тексти, ціни й адреси каталогів (catalogs: [назва, адреса]; порожня адреса = каталог не показуємо): catalog/vitryna/<slug>.json. Фото: catalog/img/vitryna/<slug>/01.jpg, 02.jpg … (порядок = порядок на сторінці).
Підготувати фото: python3 scripts/vitryna.py foto kylymy <тека з оригіналами>. Сторінку збирає scripts/seo.py; без фото сторінка не з'являється.
Розмітки Product для Google тут навмисно нема: конкретний килим не продається."""
import glob, hashlib, html, json, os, sys
esc = lambda s: html.escape(str(s), quote=True)
SITE = 'https://accenter.agency'
CSS = '''#curs{display:none!important}.vm{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:20px 0 14px;padding:0;list-style:none}.vm li{background:#fff;border:1px solid var(--line,#e5dfd4);border-radius:14px;padding:14px 16px}.vm span{display:block;font-size:14px;line-height:1.35;color:#6b6358}.vm b{display:block;margin-top:4px;font:500 21px/1.25 Lora,serif;color:#1d1a16}.vm b small{white-space:nowrap;font:400 14px Inter,sans-serif;color:#6b6358}
.vh{font:400 26px/1.25 Lora,serif;margin:26px 0 14px}.vn{max-width:760px;margin:0 0 8px;color:#4c463d;font-size:15px;line-height:1.6}
.vg{display:block;columns:3;column-gap:14px}.vg.vk{display:flex;gap:14px;columns:auto}.vk>div{flex:1 1 0;min-width:0}.vg button{position:relative;display:block;width:100%;margin:0 0 14px;padding:0;border:0;border-radius:14px;overflow:hidden;break-inside:avoid;background:#efebe4;cursor:zoom-in;-webkit-appearance:none;appearance:none}.vg img{display:block;width:100%;height:auto}.vg i{position:absolute;left:10px;bottom:8px;padding:2px 8px;border-radius:99px;background:rgba(247,245,241,.92);font:500 13px Inter,sans-serif;color:#4c463d}
.vc{margin:28px 0 8px;padding:22px;border-radius:18px;background:#fff;border:1px solid var(--line,#e5dfd4)}.vc h2{font:400 24px/1.25 Lora,serif;margin:0 0 8px}.vb{display:flex;align-items:center;justify-content:center;max-width:420px;min-height:52px;padding:0 24px;border-radius:99px;background:#1d1a16;color:#F0E9DC!important;font:600 16px Inter,sans-serif;text-decoration:none;text-align:center}.vb+.vb{margin-top:10px}.vl{width:100%;border:1px solid #1d1a16;background:none;color:#1d1a16!important;cursor:pointer}.vc small{display:block;margin-top:8px;color:#6b6358;font-size:13px}
.vv{display:grid;grid-template-columns:250px 1fr;gap:26px;align-items:center;margin:30px 0 8px}.vv video{display:block;width:100%;height:auto;aspect-ratio:9/16;border-radius:16px;background:#1d1a16;object-fit:cover}.vv .vh{margin-top:0}
.vd{position:fixed;inset:0;width:100vw;height:100dvh;max-width:none;max-height:none;margin:0;padding:0;border:0;background:rgba(20,17,13,.94)}.vd img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;padding:56px 12px;box-sizing:border-box}.vd button{position:absolute;z-index:1;width:48px;height:48px;border:0;border-radius:50%;background:rgba(240,233,220,.16);color:#F0E9DC;font:400 26px/1 Inter,sans-serif;cursor:pointer}.vd .x{top:10px;right:10px}.vd .l{left:10px;bottom:14px}.vd .r{right:10px;bottom:14px}.vd p{position:absolute;left:0;right:0;bottom:28px;margin:0;text-align:center;color:#F0E9DC;font:500 15px Inter,sans-serif;pointer-events:none}
@media(max-width:640px){.vm{grid-template-columns:1fr;gap:8px}.vm li{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:2px 10px;padding:12px 14px}.vm b{margin:0;white-space:nowrap}.vg{columns:2;column-gap:10px}.vg.vk{gap:10px;columns:auto}.vg i{left:6px;bottom:6px;font-size:12px}.vg button{margin-bottom:10px}#zayavka{margin-left:20px;margin-right:20px}.vm b{font-size:18px}.vb{max-width:none}.vv{grid-template-columns:1fr;gap:14px}.vv video{max-width:240px;margin:0 auto}}'''
JS = '''(function(){var b=[].slice.call(document.querySelectorAll('.vg button')),d=document.querySelector('.vd'),i=0,g=document.querySelector('.vg'),k=0;
function L(){var n=innerWidth<=640?2:3,c=[],h=[];if(n===k||!g)return;k=n;g.textContent='';g.classList.add('vk');for(var j=0;j<n;j++){c[j]=g.appendChild(document.createElement('div'));h[j]=0}b.forEach(function(x){var m=x.querySelector('img'),j=h.indexOf(Math.min.apply(null,h));c[j].appendChild(x);h[j]+=m.getAttribute('height')/m.getAttribute('width')+.06})}
L();addEventListener('resize',L);if(!d||!d.showModal)return;var m=d.querySelector('img'),p=d.querySelector('p');
function s(n){i=(n+b.length)%b.length;m.src=b[i].dataset.f;m.alt=b[i].querySelector('img').alt;p.textContent=(b[i].dataset.c||'№ '+(i+1))+' · '+(i+1)+' з '+b.length}
b.forEach(function(x,n){x.addEventListener('click',function(){s(n);d.showModal()})});
document.querySelectorAll('.vl').forEach(function(x){x.addEventListener('click',function(e){var z=document.getElementById('zayavka'),o=z&&z.querySelector('.alo');if(!z)return;e.preventDefault();z.scrollIntoView({block:'center'});if(o&&!z.classList.contains('on'))o.click()})});
d.querySelector('.x').onclick=function(){d.close()};d.querySelector('.l').onclick=function(){s(i-1)};d.querySelector('.r').onclick=function(){s(i+1)};
d.addEventListener('click',function(e){if(e.target===d||e.target===m)d.close()});d.addEventListener('keydown',function(e){if(e.key==='ArrowLeft')s(i-1);if(e.key==='ArrowRight')s(i+1)});
var x0=null;d.addEventListener('touchstart',function(e){x0=e.touches.length===1?e.touches[0].clientX:null},{passive:true});d.addEventListener('touchend',function(e){if(x0===null)return;var q=e.changedTouches[0].clientX-x0;if(Math.abs(q)>50){e.preventDefault();s(i+(q<0?1:-1))}x0=null});})();'''


def photos(slug): return sorted(glob.glob(f'catalog/img/vitryna/{slug}/[0-9][0-9].jpg'))


def vh(p):   # новий кадр під старим номером: адреса змінюється, кеш не показує попередній
    return hashlib.md5(open(p, 'rb').read()).hexdigest()[:6]


def wh(p):
    from PIL import Image
    w, h = Image.open(f'{p[:-4]}-480.webp').size
    return f'width="{w}" height="{h}"'


def build(slug, S):
    """S: словник спільних частин сторінки категорії (GTAG, STYLE, SOC_HTML, PAGES) із seo.py."""
    f = f'catalog/vitryna/{slug}.json'; ph = photos(slug)
    if not os.path.exists(f) or not ph: return None
    v = json.load(open(f, encoding='utf-8')); h1 = v['h1']; u = f'{SITE}/catalog/{slug}/'
    g = lambda n: f'{n:,}'.replace(',', ' ')
    low = min(p for _, p in v['materials'] if p) if v['show_price'] else None
    names = [m.lower() for m, _ in v['materials']]; mats = ', '.join(names[:-1]) + ' або ' + names[-1]
    title = f'{h1} ручної роботи' + (f': {names[0]} близько {g(low)} грн за м²' if low else ' з Китаю') + ' | Accenter'
    desc = f'{h1} ручної роботи: {mats}. ' + (f'{v["materials"][0][0]} близько {g(low)} грн за м², без доставки. ' if low else '') + 'Фото зразків і повний каталог, доставка в Україну.'
    crumbs = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': n, 'name': t, 'item': SITE + p} for n, t, p in ((1, 'Accenter', '/'), (2, 'Каталог', '/catalog/'), (3, h1, f'/catalog/{slug}/'))]}
    li = ''.join(f'<li><span>{esc(m)}</span>' + ((f'<b>близько {g(p)} грн <small>за м²</small></b>' if p else '<b>за запитом</b>') if v['show_price'] else '') + '</li>' for m, p in v['materials'])
    cap = v.get('captions', {})   # підпис замість номера, наприклад «Килим № 4 зблизька»
    dc = lambda n: f' data-c="{nm(n)}"' if str(n) in cap or str(n) in mk else ''
    al = lambda n: esc(cap.get(str(n), f'Дизайнерський килим, зразок {n}'))
    mk = v.get('marks', {})   # позначка походження кадру: «Живе фото» або «Візуалізація»
    nm = lambda n: esc(cap.get(str(n), f'№ {n}') + (f' · {mk[str(n)]}' if str(n) in mk else ''))
    gal = '\n'.join(f'<button type="button" data-f="/{p}?v={vh(p)}"{dc(n)} aria-label="Збільшити зразок {n}"><img src="/{p[:-4]}-480.webp?v={vh(p)}" alt="{al(n)}" {wh(p)} loading="{"eager" if n < 5 else "lazy"}"{" fetchpriority=" + chr(34) + "high" + chr(34) if n == 1 else ""}><i>{nm(n)}</i></button>' for n, p in enumerate(ph, 1))
    cats = [(n, a) for n, a in v['catalogs'] if a]
    btn = ''.join(f'<a class="vb" href="{esc(a)}" target="_blank" rel="noopener">{esc(n if len(cats) > 1 else "Скачати весь каталог")}</a>' for n, a in cats) + '<button type="button" class="vb vl">Залишити заявку</button><small>PDF відкриється в нашому Telegram-каналі.</small>'
    w = v.get('video')   # без звуку; preload=none: поки людина не натисне, телефон качає лише обкладинку
    vid = f'<section class="vv"><video src="{esc(w["src"])}" poster="{esc(w["poster"])}" controls muted playsinline preload="none" width="480" height="854" aria-label="{esc(w["title"])}"></video><div><h2 class="vh">{esc(w["title"])}</h2><p class="vn">{esc(w["text"])}</p></div></section>' if w else ''
    others = ''.join(f'<a href="/catalog/{s}/">{esc(h)}</a>' for c, s, h, *_ in S['PAGES'] if s != slug)
    out = f'''<!DOCTYPE html>
<html lang="uk">
<head>
{S['GTAG']}<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{u}">
<meta property="og:type" content="website">
<meta property="og:title" content="{esc(h1)} — Accenter">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{SITE}/assets/cat/{slug}.jpg?v=2">
<meta property="og:url" content="{u}">
<link rel="icon" href="/assets/logo.jpg">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Lora:wght@400;500&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<script type="application/ld+json">{json.dumps(crumbs, ensure_ascii=False)}</script>
<style>{S['STYLE']}{CSS}</style>
</head>
<body>
<nav><div class="wrap"><a class="brand" href="/"><img src="/assets/logo.jpg" alt="">ACCENTER</a><a class="btn" href="/catalog/">Каталог</a></div></nav>
<header><div class="wrap">
 <p class="crumbs"><a href="/">Головна</a> / <a href="/catalog/">Каталог</a> / {esc(h1)}</p>
 <h1>{esc(h1)}</h1>
 <p class="cnt">{esc(v['intro'])}</p>
</div></header>
<main class="wrap">
<ul class="vm">{li}</ul>
<p class="vn">{'Це середня ціна за матеріалом. Доставку до Львова рахуємо окремо.' if v['show_price'] else 'Ціну рахуємо за розміром і матеріалом.'}</p>
<h2 class="vh">Зразки килимів</h2>
{f'<p class="vn">{esc(v["marks_text"])}</p>' if v.get('marks_text') else ''}
<div class="vg">
{gal}
</div>
<section class="vc"><h2>Сподобався стиль? Решта в каталозі</h2><p class="vn">{esc(v['catalog_text'])}</p>{btn}</section>
{vid}
<h2 class="vh">Розміри й терміни</h2>
<p class="vn">{esc(v['sizes'])}</p>
<p class="vn">{esc(v['terms'])}</p>
<dialog class="vd" aria-label="Зразок килима"><button class="x" type="button" aria-label="Закрити">&times;</button><img alt=""><button class="l" type="button" aria-label="Попередній зразок">&#8249;</button><button class="r" type="button" aria-label="Наступний зразок">&#8250;</button><p></p></dialog>
</main>
<section class="wrap more"><h2>Інші категорії</h2><div class="links">{others}</div></section>
<footer><div class="wrap"><span>Accenter · дизайнерські та авторські меблі · <a href="tel:+380735058504" style="color:inherit;text-decoration:none">073 505 85 04</a></span>{S['SOC_HTML']}</div></footer>
<script>{JS}</script>
</body>
</html>
'''
    os.makedirs(f'catalog/{slug}', exist_ok=True); open(f'catalog/{slug}/index.html', 'w', encoding='utf-8').write(out)
    return slug


def foto(slug, src):
    """Оригінали → 01.jpg … (до 1400 px) і 01-480.webp. Дрібніші за 700 px відкидаємо: правило про погані фото."""
    from PIL import Image, ImageOps
    o = f'catalog/img/vitryna/{slug}'; os.makedirs(o, exist_ok=True)
    for f in glob.glob(o + '/*'): os.remove(f)
    n = 0
    for f in sorted(glob.glob(src + '/*')):
        im = ImageOps.exif_transpose(Image.open(f)).convert('RGB')
        if max(im.size) < 700: print('замале, пропущено:', os.path.basename(f), im.size); continue
        n += 1; im.thumbnail((1400, 1400), Image.LANCZOS); im.save(f'{o}/{n:02}.jpg', quality=84, optimize=True)
        im.thumbnail((480, 480), Image.LANCZOS); im.save(f'{o}/{n:02}-480.webp', quality=74, method=6)
    print('фото:', n)


if __name__ == '__main__' and sys.argv[1:2] == ['foto']: foto(sys.argv[2], sys.argv[3])
