"""sitemaps.py — карта сайту для Google (22.12.2026).
Бере всі адреси з ops/sitemap_all.xml (його пишуть seo.py, seo_ru.py, seo_styles.py, products.py, reviews.py)
і будує sitemap.xml як індекс + 4 частини: сторінки й категорії, товари, стилі, російські сторінки.
lastmod чесний: дата міняється, лише коли змінився текст сторінки (назва, опис, видимий текст).
Відбитки текстів і дати — в ops/sitemap_state.json. Перший запуск бере дату останньої зміни файлу з git.
Запускається автоматично в кінці chatinject.py (після shell.py, тож відбиток рахується з готових сторінок); окремо: python3 scripts/sitemaps.py"""
import datetime, hashlib, json, os, re, subprocess

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SITE = 'https://accenter.agency'
ALL, STATE = 'ops/sitemap_all.xml', 'ops/sitemap_state.json'
TODAY = datetime.date.today().isoformat()
PARTS = [('sitemap-pages.xml', None), ('sitemap-products.xml', '/catalog/m/'), ('sitemap-styles.xml', '/stil/'), ('sitemap-ru.xml', '/ru/')]


def part_of(path):
    for name, pre in PARTS[1:]:
        if path.startswith(pre): return name
    return PARTS[0][0]


def text_hash(html):
    """Відбиток значущого вмісту: без шапки сайту, скриптів, стилів і службових коментарів."""
    s = re.sub(r'<!--SH-->.*?<!--/SH-->', ' ', html, flags=re.S)
    s = re.sub(r'<(script|style)\b.*?</\1>', ' ', s, flags=re.S)
    s = re.sub(r'<!--.*?-->', ' ', s, flags=re.S)
    keep = ' '.join(re.findall(r'<title>(.*?)</title>', s) + re.findall(r'<meta name="description" content="([^"]*)"', s))
    s = re.sub(r'<[^>]+>', ' ', s)
    s = re.sub(r'\s+', ' ', keep + ' ' + s).strip()
    return hashlib.sha1(s.encode('utf-8')).hexdigest()[:16]


def git_dates():
    """Дата останнього коміту для кожного файлу (для першого запуску)."""
    try:
        out = subprocess.run(['git', 'log', '--format=@%cs', '--name-only', '--', '*.html'],
                             capture_output=True, text=True, timeout=600).stdout
    except Exception:
        return {}
    res, d = {}, None
    for line in out.splitlines():
        if line.startswith('@'): d = line[1:]
        elif line and line not in res: res[line] = d
    return res


def build():
    locs = list(dict.fromkeys(re.findall(r'<loc>([^<]+)</loc>', open(ALL, encoding='utf-8').read())))
    st = json.load(open(STATE, encoding='utf-8')) if os.path.exists(STATE) else {}
    gd = None
    out = {name: [] for name, _ in PARTS}
    skipped = []
    for u in locs:
        path = u[len(SITE):] if u.startswith(SITE) else u
        f = path.lstrip('/') + ('index.html' if path.endswith('/') else '')
        if not os.path.exists(f):
            skipped.append(path); continue
        html = open(f, encoding='utf-8').read()
        if 'http-equiv="refresh"' in html or re.search(r'<meta name="robots" content="[^"]*noindex', html):
            skipped.append(path); continue   # переходи й закриті сторінки в карту не потрапляють
        h = text_hash(html)
        old = st.get(path)
        if old and old['h'] == h:
            d = old['d']
        elif old:
            d = TODAY
        else:
            if gd is None: gd = git_dates()
            d = gd.get(f) or TODAY
        st[path] = {'h': h, 'd': d}
        out[part_of(path)].append((u, d))
    for p in [p for p in st if p not in {(u[len(SITE):]) for u in locs}]:
        del st[p]
    head = '<?xml version="1.0" encoding="UTF-8"?>\n'
    idx = []
    for name, _ in PARTS:
        rows = out[name]
        open(name, 'w', encoding='utf-8').write(
            head + '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
            ''.join(f'  <url><loc>{u}</loc><lastmod>{d}</lastmod></url>\n' for u, d in rows) + '</urlset>\n')
        idx.append((name, max([d for _, d in rows] or [TODAY])))
    open('sitemap.xml', 'w', encoding='utf-8').write(
        head + '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
        ''.join(f'  <sitemap><loc>{SITE}/{n}</loc><lastmod>{d}</lastmod></sitemap>\n' for n, d in idx) + '</sitemapindex>\n')
    json.dump(st, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
    print('sitemaps:', {n: len(out[n]) for n, _ in PARTS}, '| пропущено:', len(skipped), skipped[:5])


build()
