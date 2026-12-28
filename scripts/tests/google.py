"""Ціна для Google така сама, як на сторінці: заголовок, розмітка моделі, розмітка категорії. На копії, після google_fresh.py."""
import glob, json, math, os, re, shutil, subprocess, sys, tempfile
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
T = tempfile.mkdtemp(); shutil.copytree('catalog', T + '/catalog', ignore=shutil.ignore_patterns('img'))
for d in ('ru', 'stil', 'materialy'):
    if os.path.isdir(d): shutil.copytree(d, f'{T}/{d}')
r = json.load(open(T + '/catalog/rates.json')); bad = []
for rate in (r['USD'], round(r['USD'] * 1.04, 2)):               # сьогоднішній курс і стрибок на 4%
    r['USD'] = rate; json.dump(r, open(T + '/catalog/rates.json', 'w')); print(subprocess.run([sys.executable, 'scripts/google_fresh.py', T], capture_output=True, text=True, check=True).stdout.strip())
    P = {}
    for d in json.load(open('catalog/data.json')):
        v = [x[1] for x in d['p'] if x[1] is not None] + [x[0] for x in d.get('ps') or [] if x and x[0] is not None]
        f = f"{T}/catalog/m/{d['a']}/index.html"
        if not v or not os.path.exists(f): continue
        n = P[d['a']] = int(math.floor(min(v) * rate / 10 + .5) * 10); h = open(f).read()
        ld = [j for j in map(json.loads, re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S)) if j.get('@type') == 'Product'][0]
        t = re.search(r'<title>.*?від ([\d ]+) грн', h)
        if ld['offers']['price'] != n or not t or int(t[1].replace(' ', '')) != n or not ld['image']: bad.append((d['a'], n, ld['offers']['price'], t and t[1]))
    k = 0
    for f in ('catalog/komody', 'catalog/svitylnyky', 'ru/catalog/komody'):
        for a, p in re.findall(r'"sku": "([^"]+)".{0,900}?"price": (\d+)', open(f'{T}/{f}/index.html').read()):
            k += 1
            if P.get(a) and P[a] != int(p): bad.append((f, a, P[a], p))
    left = [f for f in glob.glob(T + '/**/index.html', recursive=True) + glob.glob('*/index.html') + ['index.html'] if 'MerchantReturn' in open(f).read()]
    print(('ПОМИЛКА ' if left else 'OK   ') + 'у даних для Google нема поля про повернення', left[:5]); bad += left
    print(('ПОМИЛКА ' if bad else 'OK   ') + f'курс {rate}: {len(P)} моделей і {k} рядків категорій з тією самою ціною', bad[:5])
# розбіжність зупиняє публікацію й називає модель; стара ціна далі не проходить мовчки
def broken(name, art, a, b):
    f = f'{T}/catalog/m/{art}/index.html'; h = open(f).read(); assert a in h, (name, a); open(f, 'w').write(h.replace(a, b))
    q = subprocess.run([sys.executable, 'scripts/google_fresh.py', T], capture_output=True, text=True); open(f, 'w').write(h)
    good = q.returncode == 1 and art in q.stdout and '::error::' in q.stdout
    print(('OK   ' if good else 'ПОМИЛКА ') + name, '' if good else q.stdout[-300:] + q.stderr[-300:]); return [] if good else [name]
bad += broken('на сторінці інша ціна, ніж у каталозі: публікацію зупинено', 'SB-02008', '$1 900', '$1 950')
bad += broken('зникла розмітка товару: публікацію зупинено', 'SB-02008', '"@type": "Product"', '"@type": "Thing"')
q = subprocess.run([sys.executable, 'scripts/google_fresh.py', T], capture_output=True, text=True); print(('OK   ' if not q.returncode else 'ПОМИЛКА ') + 'без розбіжностей публікація йде далі'); bad += [1] * q.returncode
sys.exit(bool(bad))
