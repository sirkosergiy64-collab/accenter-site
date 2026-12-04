"""Точки на головному фото: номер у точці + дані для віконця (назва, артикул, ціна від)."""
import json, re
D = {d['a']: d for d in json.load(open('catalog/data.json', encoding='utf-8'))}
p = 'index.html'; s = open(p, encoding='utf-8').read()
arts = re.findall(r'<a class="hsp[^"]*"[^>]*href="/catalog/m/([A-Z0-9-]+)/"', s)
out = {}
for a in arts:
    d = D.get(a)
    if not d: continue
    pr = [r[1] for r in d.get('p', []) if r[1]]
    out[a] = {'n': d['n'], 'p': min(pr) if pr else None}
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
