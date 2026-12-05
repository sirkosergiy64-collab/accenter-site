"""Унікальні назви моделей: одна назва (напр. «Анкона») — лише в одній картці на весь каталог.
Дублікати отримують нову назву з catalog/namepool.txt; рішення фіксуються в catalog/fix.json (поле n),
тож назви стабільні між збірками. Порівняння з урахуванням схожих написань (Ізео/Ісео, Агрідженто/Агріджента)."""
import json, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(f'{R}/catalog/data.json', encoding='utf-8'))
F = json.load(open(f'{R}/catalog/fix.json', encoding='utf-8'))
POOL = [w for ln in open(f'{R}/catalog/namepool.txt', encoding='utf-8') if not ln.startswith('#') for w in ln.split()]
def model(n):
    if '«' in n:  # назва-титул у лапках (картини, скульптури) — порівнюємо цілком
        q = re.search(r'«([^»]+)»', n)
        return ('«' + q.group(1)) if q else ''
    m = re.findall(r"[А-ЯІЇЄҐA-Z][^\s]*", n)
    return ' '.join(m[1:]) if len(m) > 1 else ''
def key(m):
    if ' ' in m.strip() or m.startswith('«'): return 'q:' + m.lower()
    k = m.lower().replace("'", '').replace('ʼ', '').replace('’', '').replace('-', '').replace(' ', '')
    k = k.replace('з', 'с').replace('ь', '').replace('ї', 'і').replace('й', 'і').replace('кья', 'шія').replace('ья', 'ія').replace('є', 'е')
    return re.sub(r'[аоеуиія]$', '', k)
used, ren = set(), 0
pool = iter([w for w in dict.fromkeys(POOL)])
# спершу ті, що вже мають зафіксовану назву, далі решта в порядку каталогу
order = sorted(range(len(D)), key=lambda i: (0 if 'n' in (F.get(D[i]['a']) or {}) else 1, i))
for i in order:
    d = D[i]; m = model(d['n'])
    if not m: continue
    k = key(m)
    if k not in used:
        used.add(k); continue
    for w in pool:
        if key(w) not in used: break
    else:
        raise SystemExit('пул назв вичерпано — додайте назви в catalog/namepool.txt')
    used.add(key(w))
    old = d['n']; i0 = old.rfind(m); new = old[:i0] + ('«' if m.startswith('«') else '') + w + old[i0 + len(m):]
    d['n'] = new
    for f in ('x', 'd'):
        if isinstance(d.get(f), str): d[f] = d[f].replace(old, new).replace(m, w)
    e = F.get(d['a']) or {}; e['n'] = new; F[d['a']] = e; ren += 1
json.dump(D, open(f'{R}/catalog/data.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump(F, open(f'{R}/catalog/fix.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('перейменовано', ren)
