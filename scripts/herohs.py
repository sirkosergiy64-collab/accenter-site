"""Точки на головному фото: номер у точці + дані для віконця (назва, артикул, ціна від)."""
import json, re
D = {d['a']: d for d in json.load(open('catalog/data.json', encoding='utf-8'))}
p = 'index.html'; s = open(p, encoding='utf-8').read()
arts = re.findall(r'<a class="hsp[^"]*"[^>]*href="/catalog/m/([A-Z0-9-]+)/"', s)
def lowp(d):
    pr = [r[1] for r in d.get('p', []) if r[1]]
    sv = [x[0] for x in (d.get('ps') or []) if x and x[0]]
    if not pr: return None, 0
    return (min(sv), 1) if sv and min(sv) < min(pr) else (min(pr), 0)
out = {}
for a in arts:
    d = D.get(a)
    if not d: continue
    v, sea = lowp(d)
    out[a] = {'n': d['n'], 'p': v, 's': sea}
k = [0]
def num(m):
    k[0] += 1
    return f'<a class="hsp{m.group(1)}" data-a="{m.group(3)}"{m.group(2)}href="/catalog/m/{m.group(3)}/"><i>{k[0]}</i>'
s = re.sub(r'<a class="hsp([^"]*)"(?: data-a="[^"]*")?( style="[^"]*" )href="/catalog/m/([A-Z0-9-]+)/"><i>\d*</i>', num, s)
blob = '<script id="hsd" type="application/json">' + json.dumps(out, ensure_ascii=False) + '</script>'
s = re.sub(r'<script id="hsd" type="application/json">.*?</script>', '', s)
s = s.replace('<span class="hxc">', blob + '<span class="hxc">', 1)
open(p, 'w', encoding='utf-8').write(s)
print('hotspots', len(out))
