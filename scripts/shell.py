"""shell.py — спільна шапка на всіх публічних сторінках: бургер-меню з категоріями й розділами, логотип, контакти.
Шапка закріплена вгорі при скролі. Стару навігацію-смугу прибирає, «← На головну» прибирає,
посилання Telegram на номер замінює на @accentrua. Ідемпотентно: блок між <!--SH--> і <!--/SH--> замінюється."""
import glob, os, re
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PH = '+380735058504'
TG = 'https://t.me/accentrua'
VB = 'viber://chat?number=%2B380735058504'
I_PH = '<svg viewBox="0 0 24 24"><path d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1z"/></svg>'
I_TG = '<svg viewBox="0 0 24 24"><path d="M2.5 11.3 20.6 4.3c.8-.3 1.6.4 1.3 1.3l-3 14.2c-.2.9-1.2 1.3-2 .7l-4.6-3.4-2.3 2.2c-.3.3-.8.1-.8-.3l.2-3.6 8.2-7.4-10.1 6.3-4.3-1.4c-.9-.3-.9-1.5-.7-1.6z"/></svg>'
I_VB = '<svg viewBox="0 0 24 24"><path d="M4 5h16a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H9l-4 3v-3H4a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1z"/></svg>'
GROUPS = [
    ('Корпусні меблі', [('Буфети', 'bufety'), ('Комоди', 'komody'), ('Консолі', 'konsoli'), ('ТВ-тумби', 'tv-tumby'),
                        ('Шафи й вітрини', 'shafy-vitryny'), ('Туалетні столики', 'tualetni-stolyky')]),
    ('Столи', [('Журнальні столи', 'zhurnalni-stoly'), ('Приставні столики', 'prystavni-stolyky'), ('Обідні столи', 'obidni-stoly')]),
    ('М’які меблі', [('Дивани', 'miaki-mebli/dyvany'), ('Ліжка', 'miaki-mebli/lizhka'), ('Крісла', 'krisla')]),
    ('Світло', [('Світильники', 'svitylnyky')]),
    ('Декор і мистецтво', [('Картини', 'kartyny'), ('Декор і арт-об’єкти', 'dekor')]),
    ('Ванна й тераса', [('Ванни й умивальники', 'santekhnika'), ('Меблі для тераси', 'terasa')]),
]
def menu():
    g = ''.join(f'<details><summary>{t}</summary>' + ''.join(f'<a href="/catalog/{s}/">{n}</a>' for n, s in L) + '</details>' for t, L in GROUPS)
    return ('<a href="/">Головна</a><a class="gold" href="/catalog/">Увесь каталог</a>' + g +
            '<a href="/catalog/?studio">✨ Інтер’єр зі ШІ</a><a href="/catalog/?fav">🛍 Кошик</a><div class="sep"></div>'
            '<a href="/pro-nas/">Про нас і як ми працюємо</a><a href="/fabryky/">Чому напряму з фабрик</a><a href="/perevirka/">Перевірка фабрик</a><a href="/dostavka/">Доставка й оплата</a>'
            '<a href="/faq/">Питання й відповіді</a><a href="/designers/">Дизайнерам і агенціям</a><a href="https://t.me/accentr_home">Telegram-канал з новинками</a>'
            '<div class="sep"></div><div class="ct">'
            f'<a href="tel:{PH}">📞 073 505 85 04</a><a href="{TG}">Telegram · @accentrua</a><a href="{VB}">Viber · 073 505 85 04</a></div>'
            '<p class="axn">Якщо Viber не відкривається з Instagram, відкрийте сайт у браузері (⋯ → «Відкрити в браузері») або напишіть у Telegram.</p>')
HEADER = ('<!--SH--><header class="axh" id="axh"><div class="axw">'
          '<button class="axb" type="button" aria-label="Меню" aria-controls="axd" aria-expanded="false" onclick="axO(1)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button>'
          '<a class="axl" href="/" aria-label="Accenter — на головну"><img src="/assets/logo.jpg" alt=""><span>ACCENTER</span></a>'
          f'<div class="axc" role="navigation" aria-label="Контакти"><a class="tel" href="tel:{PH}" aria-label="Подзвонити"><i>{I_PH}</i><b>073 505 85 04</b></a>'
          f'<a href="{TG}" style="background:#2AABEE" aria-label="Telegram">{I_TG}</a><a href="{VB}" style="background:#7360F2" aria-label="Viber">{I_VB}</a>'
          '<a class="axk" href="/catalog/?fav" aria-label="Кошик"><svg viewBox="0 0 24 24" aria-hidden="true"><path fill-rule="evenodd" d="M8 8V7a4 4 0 0 1 8 0v1h2.6a1 1 0 0 1 1 .9l1 11a1 1 0 0 1-1 1.1H4.4a1 1 0 0 1-1-1.1l1-11a1 1 0 0 1 1-.9zm2 0h4V7a2 2 0 0 0-4 0z"/></svg><span id="axkn" hidden>0</span></a></div>'
          '</div></header>'
          '<div class="axd" id="axd" role="dialog" aria-label="Меню"><div class="bg" onclick="axO(0)"></div><div class="axp">'
          '<div class="hd"><b>ACCENTER</b><button class="x" type="button" aria-label="Закрити" onclick="axO(0)">×</button></div>'
          + menu() +
          '</div></div><script>function axO(o){var d=document.getElementById("axd");d.classList.toggle("on",!!o);'
          'document.querySelector(".axb").setAttribute("aria-expanded",o?"true":"false");document.documentElement.style.overflow=o?"hidden":""}'
          'document.addEventListener("keydown",function(e){if(e.key==="Escape")axO(0)});'
          'function axK(){var n=0;try{n=(JSON.parse(localStorage.getItem("accFav")||"[]")||[]).length}catch(_){}var b=document.getElementById("axkn");if(b){b.textContent=n;b.hidden=!n}}'
          'axK();addEventListener("storage",axK);addEventListener("pageshow",axK);document.addEventListener("click",function(){setTimeout(axK,60)},true)</script><!--/SH-->')
CSS = '<link rel="stylesheet" href="/assets/shell.css?v=3">'
SKIP = ('ops/', 'p/', 'panel/', 'i/', 'social/', 'viz/', 'node_modules/', 'assets/')
OLDNAV = re.compile(r'<nav><div class="wrap">\s*<a class="brand".*?</div></nav>\n?', re.S)
n = 0
for f in glob.glob('**/*.html', recursive=True):
    if f.startswith(SKIP): continue
    s0 = s = open(f, encoding='utf-8').read()
    if '<body' not in s: continue
    s = re.sub(r'\n?<!--SH-->.*?<!--/SH-->', '', s, flags=re.S)
    s = re.sub(r'<link rel="stylesheet" href="/assets/shell.css\?v=[12]">\n', '', s)
    s = OLDNAV.sub('', s, count=1)
    s = re.sub(r'<a class="chan" href="/">← На головну</a><br>', '', s)
    s = re.sub(r'<a[^>]*href="/"[^>]*>←\s*На головну</a>', '', s)
    s = s.replace('https://t.me/+380735058504', TG)
    if CSS not in s: s = s.replace('</head>', CSS + '\n</head>', 1)
    m = re.search(r'<body[^>]*>', s); s = s[:m.end()] + '\n' + HEADER + s[m.end():]
    if s != s0: open(f, 'w', encoding='utf-8').write(s); n += 1
print('shell', n)
