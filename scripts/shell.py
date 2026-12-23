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
    ('Корпусні меблі', [('Буфети й консолі', 'bufety'), ('Комоди', 'komody'), ('ТВ-тумби', 'tv-tumby'),
                        ('Шафи й вітрини', 'shafy-vitryny'), ('Туалетні столики', 'tualetni-stolyky')]),
    ('Столи', [('Журнальні столи', 'zhurnalni-stoly'), ('Приставні столики', 'prystavni-stolyky'), ('Обідні столи', 'obidni-stoly')]),
    ('М’які меблі', [('Дивани', 'miaki-mebli/dyvany'), ('Ліжка', 'miaki-mebli/lizhka'), ('Крісла', 'krisla')]),
    ('Світло', [('Світильники', 'svitylnyky')]),
    ('Декор і мистецтво', [('Картини', 'kartyny'), ('Декор і арт-об’єкти', 'dekor')]),
    ('Ванна й тераса', [('Ванни й умивальники', 'santekhnika'), ('Меблі для тераси', 'terasa'), ('Вогонь і гриль', 'vohon-i-hryl')]),
]
def menu():
    g = ''.join(f'<details><summary>{t}</summary>' + ''.join(f'<a href="/catalog/{s}/">{n}</a>' for n, s in L) + '</details>' for t, L in GROUPS)
    return ('<a href="/">Головна</a><a class="gold" href="/catalog/">Увесь каталог</a>' + g +
            '<a href="/materialy/">Меблі за матеріалом</a><a href="/interier/">Інтер’єр зі ШІ</a><a href="/vidguky/">Відгуки й відео</a><a href="/catalog/?fav">Кошик</a><div class="sep"></div>'
            '<a href="/pro-nas/">Про нас і як ми працюємо</a><a href="/fabryky/">Чому напряму з фабрик</a><a href="/perevirka/">Перевірка фабрик</a><a href="/dostavka/">Доставка й оплата</a><a href="/garantiya/">Гарантія, обмін і повернення</a>'
            '<a href="/faq/">Питання й відповіді</a><a href="/designers/">Дизайнерам і агенціям</a><a href="https://t.me/accentr_home">Telegram-канал з новинками</a><a href="/privacy/">Політика конфіденційності</a><a href="/oferta/">Публічна оферта</a>'
            '<div class="sep"></div><div class="ct">'
            f'<a href="tel:{PH}">073 505 85 04</a><a href="{TG}">Telegram · @accentrua</a><a href="{VB}">Viber · 073 505 85 04</a></div>'
            '<p class="axn">Якщо Viber не відкривається з Instagram, відкрийте сайт у браузері (⋯ → «Відкрити в браузері») або напишіть у Telegram.</p>')
HEADER = ('<!--SH--><header class="axh" id="axh"><div class="axw">'
          '<button class="axb" type="button" aria-label="Меню" aria-controls="axd" aria-expanded="false" onclick="axO(1)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button>'
          '<a class="axl" href="/" aria-label="Accenter — на головну"><svg class="axmk" viewBox="0 0 40 40" aria-hidden="true"><defs><linearGradient id="axg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#EEE8DC" stop-opacity=".12"/><stop offset="1" stop-color="#EEE8DC" stop-opacity=".7"/></linearGradient></defs><circle cx="20" cy="3" r="1.7" fill="#C9A063"/><path d="M20 6 35.5 35h-31z" fill="url(#axg)"/><rect x="11.5" y="24.5" width="17" height="7.5" rx=".7" fill="#C9A063"/><path d="M17.2 26v4.5M20 26v4.5M22.8 26v4.5" stroke="#1d1a16" stroke-width=".9"/><path d="M12.8 32v2.8M27.2 32v2.8" stroke="#C9A063" stroke-width="1.1"/></svg><span>ACCENTER</span></a>'
          '<div class="axc" role="navigation" aria-label="Контакти">'
          f'<a class="axt" href="tel:{PH}">073 505 85 04</a>'
          '<button class="axi axm" type="button" aria-label="Зв’язатися з нами" aria-expanded="false" onclick="axM(event)"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M12 4c4.7 0 8.5 3.1 8.5 7s-3.8 7-8.5 7c-1 0-2-.1-2.9-.4L4.5 20l1.2-3.6C4.3 15 3.5 13.1 3.5 11c0-3.9 3.8-7 8.5-7z"/></svg></button>'
          '<a class="axi axk" href="/catalog/?fav" aria-label="Кошик"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" aria-hidden="true"><path d="M5.5 8.5h13l-1 11.5h-11zM9 8.5V7a3 3 0 0 1 6 0v1.5"/></svg><span id="axkn" hidden>0</span></a>'
          '<div class="axq" id="axq" hidden><b>Зв’язатися з нами</b>'
          f'<a href="tel:{PH}"><i>{I_PH}</i>Подзвонити · 073 505 85 04</a><a href="{TG}"><i>{I_TG}</i>Telegram · @accentrua</a><a href="{VB}"><i>{I_VB}</i>Viber</a>'
          '<small>Якщо Viber не відкривається з Instagram — відкрийте сайт у браузері або напишіть у Telegram.</small></div></div>'
          '</div></header>'
          '<div class="axd" id="axd" role="dialog" aria-label="Меню"><div class="bg" onclick="axO(0)"></div><div class="axp">'
          '<div class="hd"><b>'+'<svg class="axmk" viewBox="0 0 40 40" aria-hidden="true"><defs><linearGradient id="axg2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#EEE8DC" stop-opacity=".12"/><stop offset="1" stop-color="#EEE8DC" stop-opacity=".7"/></linearGradient></defs><circle cx="20" cy="3" r="1.7" fill="#C9A063"/><path d="M20 6 35.5 35h-31z" fill="url(#axg2)"/><rect x="11.5" y="24.5" width="17" height="7.5" rx=".7" fill="#C9A063"/><path d="M17.2 26v4.5M20 26v4.5M22.8 26v4.5" stroke="#1d1a16" stroke-width=".9"/><path d="M12.8 32v2.8M27.2 32v2.8" stroke="#C9A063" stroke-width="1.1"/></svg>'+'ACCENTER</b><button class="x" type="button" aria-label="Закрити" onclick="axO(0)">×</button></div>'
          + menu() +
          '</div></div><script>function axO(o){var d=document.getElementById("axd");d.classList.toggle("on",!!o);'
          'document.querySelector(".axb").setAttribute("aria-expanded",o?"true":"false");document.documentElement.style.overflow=o?"hidden":""}'
          'function axM(e){e.stopPropagation();var q=document.getElementById("axq"),o=q.hidden;q.hidden=!o;document.querySelector(".axm").setAttribute("aria-expanded",o)}'
          'document.addEventListener("click",function(e){var q=document.getElementById("axq");if(q&&!q.hidden&&!q.contains(e.target))q.hidden=true});'
          'document.addEventListener("keydown",function(e){if(e.key==="Escape"){axO(0);var q=document.getElementById("axq");if(q)q.hidden=true}});'
          'function axK(){var n=0;try{n=(JSON.parse(localStorage.getItem("accFav")||"[]")||[]).length}catch(_){}var b=document.getElementById("axkn");if(b){b.textContent=n;b.hidden=!n}}'
          'axK();addEventListener("storage",axK);addEventListener("pageshow",axK);document.addEventListener("click",function(){setTimeout(axK,60)},true)</script><script src="/assets/cur.js?v=3" defer></script><script src="/assets/team.js?v=3" defer></script><script src="/assets/cart.js?v=1" defer></script><script src="/assets/lead.js?v=1" defer></script><!--/SH-->')
# Шапка для російських сторінок (/ru/, їх робить seo_ru.py): ті самі пункти російською; категорії з російською версією ведуть на /ru/.
GROUPS_RU = [
    ('Корпусная мебель', [('Буфеты и консоли', 'bufety'), ('Комоды', 'komody'), ('ТВ-тумбы', 'tv-tumby'),
                          ('Шкафы и витрины', 'shafy-vitryny'), ('Туалетные столики', 'tualetni-stolyky')]),
    ('Столы', [('Журнальные столики', 'zhurnalni-stoly'), ('Приставные столики', 'prystavni-stolyky'), ('Обеденные столы', 'obidni-stoly')]),
    ('Мягкая мебель', [('Диваны', 'miaki-mebli/dyvany'), ('Кровати', 'miaki-mebli/lizhka'), ('Кресла', 'krisla')]),
    ('Свет', [('Светильники', 'svitylnyky')]),
    ('Декор и искусство', [('Картины', 'kartyny'), ('Декор и арт-объекты', 'dekor')]),
    ('Ванная и терраса', [('Ванны и умывальники', 'santekhnika'), ('Мебель для террасы', 'terasa'), ('Огонь и гриль', 'vohon-i-hryl')]),
]
def menu_ru():
    u = lambda s: f'/ru/catalog/{s}/' if os.path.exists(f'ru/catalog/{s}/index.html') else f'/catalog/{s}/'
    g = ''.join(f'<details><summary>{t}</summary>' + ''.join(f'<a href="{u(s)}">{n}</a>' for n, s in L) + '</details>' for t, L in GROUPS_RU)
    return ('<a href="/">Главная</a><a class="gold" href="/catalog/">Весь каталог</a>' + g +
            '<a href="/interier/">Интерьер с ИИ</a><a href="/vidguky/">Отзывы и видео</a><a href="/catalog/?fav">Корзина</a><div class="sep"></div>'
            '<a href="/pro-nas/">О нас и как мы работаем</a><a href="/fabryky/">Почему напрямую с фабрик</a><a href="/perevirka/">Проверка фабрик</a><a href="/dostavka/">Доставка и оплата</a><a href="/garantiya/">Гарантия, обмен и возврат</a>'
            '<a href="/faq/">Вопросы и ответы</a><a href="/designers/">Дизайнерам и агентствам</a><a href="https://t.me/accentr_home">Telegram-канал с новинками</a><a href="/privacy/">Политика конфиденциальности</a><a href="/oferta/">Публичная оферта</a>'
            '<div class="sep"></div><div class="ct">'
            f'<a href="tel:{PH}">073 505 85 04</a><a href="{TG}">Telegram · @accentrua</a><a href="{VB}">Viber · 073 505 85 04</a></div>'
            '<p class="axn">Если Viber не открывается из Instagram, откройте сайт в браузере (⋯ → «Открыть в браузере») или напишите в Telegram.</p>')
HEADER_RU = HEADER.replace(menu(), menu_ru())
for _uk, _ru in [('Accenter — на головну', 'Accenter — на главную'), ('aria-label="Контакти"', 'aria-label="Контакты"'),
                 ('Зв’язатися з нами', 'Связаться с нами'), ('aria-label="Кошик"', 'aria-label="Корзина"'), ('Подзвонити · ', 'Позвонить · '),
                 ('Якщо Viber не відкривається з Instagram — відкрийте сайт у браузері або напишіть у Telegram.',
                  'Если Viber не открывается из Instagram — откройте сайт в браузере или напишите в Telegram.'),
                 ('aria-label="Закрити"', 'aria-label="Закрыть"')]:
    assert _uk in HEADER_RU, _uk
    HEADER_RU = HEADER_RU.replace(_uk, _ru)
CSS = '<link rel="stylesheet" href="/assets/shell.css?v=6">'
# Застосунок (PWA): маніфест, іконка для iPhone, реєстрація service worker (assets/app.js).
PWA = '<!--PWA--><link rel="manifest" href="/manifest.webmanifest"><link rel="apple-touch-icon" href="/assets/app/apple-touch-icon.png"><meta name="apple-mobile-web-app-title" content="Accenter"><script src="/assets/app.js?v=1" defer></script><!--/PWA-->'
SKIP = ('ops/', 'p/', 'panel/', 'i/', 'social/', 'viz/', 'node_modules/', 'assets/')
OLDNAV = re.compile(r'<nav><div class="wrap">\s*<a class="brand".*?</div></nav>\n?', re.S)
n = 0
for f in glob.glob('**/*.html', recursive=True):
    if f.startswith(SKIP): continue
    s0 = s = open(f, encoding='utf-8').read()
    if '<body' not in s: continue
    s = re.sub(r'\n?<!--SH-->.*?<!--/SH-->', '', s, flags=re.S)
    s = re.sub(r'<link rel="stylesheet" href="/assets/shell.css\?v=[1-4]">\n', '', s)
    s = OLDNAV.sub('', s, count=1)
    s = re.sub(r'<a class="chan" href="/">← На головну</a><br>', '', s)
    s = re.sub(r'<a[^>]*href="/"[^>]*>←\s*На головну</a>', '', s)
    s = s.replace('https://t.me/+380735058504', TG)
    if CSS not in s: s = s.replace('</head>', CSS + '\n</head>', 1)
    s = re.sub(r'<!--PWA-->.*?<!--/PWA-->\n?', '', s, flags=re.S); s = s.replace('</head>', PWA + '\n</head>', 1)
    PRE = '<meta name="theme-color" content="#1d1a16"><style id="pre">html{background:#f7f5f1}@view-transition{navigation:auto}::view-transition-old(root),::view-transition-new(root){animation-duration:.18s}</style>'
    s = re.sub(r'<meta name="theme-color" content="#1d1a16"><style id="pre">.*?</style>', '', s, flags=re.S)
    if '<head>' in s: s = s.replace('<head>', '<head>' + PRE, 1)
    m = re.search(r'<body[^>]*>', s); s = s[:m.end()] + '\n' + (HEADER_RU if f.startswith('ru/') else HEADER) + s[m.end():]
    if s != s0: open(f, 'w', encoding='utf-8').write(s); n += 1
print('shell', n)
