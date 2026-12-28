"""Ціни й товарні дані для Google: оновлюємо в копії сайту перед самою публікацією, у репозиторій нічого не пишемо.
Навіщо: гривні в заголовку, описі й розмітці товару записувалися за курсом того дня, коли сторінку зібрали,
а на самій сторінці ціна рахується за сьогоднішнім курсом. Google бачив 85 690, людина 85 880.
Ціни в доларах (catalog/data.json) не змінюються; гривня = долар × курс із catalog/rates.json, округлення до 10, як на сайті.
Запуск: python3 scripts/google_fresh.py /tmp/site   (викликає pages-site.yml)
Якщо ціна на сторінці, у каталозі й у даних для Google розходиться, виходимо з помилкою і переліком моделей: публікація
зупиняється, на сайті лишається попередня версія, а про зупинку приходить сигнал (.github/scripts/publish_signal.sh)."""
import glob, html, json, math, os, re, sys

R = sys.argv[1]
D = {d['a']: d for d in json.load(open(f'{R}/catalog/data.json', encoding='utf-8'))}
RATE = json.load(open(f'{R}/catalog/rates.json', encoding='utf-8'))['USD']
N = lambda usd: int(math.floor(usd * RATE / 10 + 0.5) * 10)
T = lambda n: f'{n:,}'.replace(',', ' ')
rail = lambda d: min([r[1] for r in d['p'] if r[1] is not None], default=None)
sea = lambda d: min([s[0] for s in d.get('ps') or [] if s and s[0] is not None], default=None)
low = lambda d: min([v for v in (rail(d), sea(d)) if v is not None], default=None)
usd_on = lambda h: min([int(re.sub(r'\D', '', x)) for x in re.findall(r'<td class="tot[^"]*">[^<$]*\$([\d\s\u00a0\u202f]+)', h)], default=None)   # найнижча ціна, яку бачить людина
LD = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
stat, bad = {'моделі': 0, 'категорії': 0, 'стилі й матеріали': 0}, []
PR = re.compile(r'((?:[Цц]іна|[Цц]іни|[Цц]ены) (?:від|от) )(\d[\d ]*?)( грн)')


def text(h, new):
    """«ціна від 85 690 грн» у заголовку й описах."""
    return PR.sub(lambda m: m[1] + T(new) + m[3], h)


def same(h, new):
    v = {int(re.sub(r'\D', '', m[2])) for m in PR.finditer(h)}
    return v == {new}


def write(f, h):
    open(f, 'w', encoding='utf-8').write(h)


for f in glob.glob(f'{R}/catalog/m/*/index.html'):
    d = D.get(f.split('/')[-2])
    if not d: continue
    h = open(f, encoding='utf-8').read(); usd, seen = low(d), usd_on(h)
    if usd != seen: bad.append(f"{d['a']}: на сторінці {'$' + str(seen) if seen else 'без ціни'}, у каталозі {'$' + str(usd) if usd else 'без ціни'}"); continue
    if usd is None: continue
    by_sea, done = sea(d) is not None and (rail(d) is None or usd < rail(d)), []
    h = text(h, N(usd))
    if by_sea: h = h.replace(f'Ціна від {T(N(usd))} грн з доставкою до Львова', f'Ціна від {T(N(usd))} грн морем, з доставкою до Львова')
    pics = list(dict.fromkeys(html.unescape(u) for u in re.findall(r'<img src="([^"]+)" alt="[^"]*фото \d+"', h)))[:8]

    def ld(x):
        j = json.loads(x[2])
        if j.get('@type') != 'Product': return x[0]
        done.append(1); j['offers']['price'] = N(usd); j['offers'].pop('hasMerchantReturnPolicy', None)   # умови повернення є в оферті, коротке поле їх спотворює
        main = j['image'] if isinstance(j['image'], str) else j['image'][0]
        j['image'] = [main] + [u if u.startswith('http') else 'https://accenter.agency' + u for u in pics if d['a'] + '.jpg' not in u]
        if d.get('m'): j['material'] = ', '.join(d['m'])
        return x[1] + json.dumps(j, ensure_ascii=False).replace('</', '<\\/') + x[3]
    h = LD.sub(ld, h)
    if not done or not same(h, N(usd)): bad.append(f"{d['a']}: нема ціни в заголовку чи даних для Google"); continue
    write(f, h); stat['моделі'] += 1

for f in glob.glob(f'{R}/catalog/**/index.html', recursive=True) + glob.glob(f'{R}/ru/catalog/**/index.html', recursive=True) + glob.glob(f'{R}/stil/**/index.html', recursive=True) + glob.glob(f'{R}/materialy/**/index.html', recursive=True):
    if '/catalog/m/' in f: continue
    h = open(f, encoding='utf-8').read(); cat = '/catalog/' in f
    if not PR.search(h): continue
    on = [D[a] for a in set(re.findall(r'/catalog/m/([A-Z0-9-]+)/', h)) if a in D]
    v = [x for x in map(low if cat else rail, on) if x is not None]
    if not v: bad.append(f"{f[len(R):]}: ціна в заголовку є, а моделей нема"); continue
    new = text(h, N(min(v)))
    if cat:                                                      # та сама модель має однакову ціну і тут, і на своїй сторінці
        def lst(x):
            j = json.loads(x[2])
            for i in j.get('itemListElement', []):
                p = i.get('item')
                if isinstance(p, dict) and p.get('offers'): p['offers'].pop('hasMerchantReturnPolicy', None)
                if isinstance(p, dict) and p.get('offers') and p.get('sku') in D and low(D[p['sku']]): p['offers']['price'] = N(low(D[p['sku']]))
            return x[1] + json.dumps(j, ensure_ascii=False).replace('</', '<\\/') + x[3]
        new = LD.sub(lst, new)
    if new != h: write(f, new)
    stat['категорії' if cat else 'стилі й матеріали'] += 1
print('Google: курс', RATE, json.dumps(stat, ensure_ascii=False))
if not stat['моделі']: bad.append('не знайдено жодної сторінки моделі')
if bad:
    print(f'::error::Ціни розходяться ({len(bad)}), публікацію зупинено: ' + '; '.join(bad[:15]) + (' …' if len(bad) > 15 else ''))
    sys.exit(1)
