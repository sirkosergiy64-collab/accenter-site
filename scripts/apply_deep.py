"""apply_deep.py — переносить нові детальні описи (ops/deep/spec/АРТ.json, стандарт «Мілано») у картки:
catalog/specs.json (sp), catalog/fix.json і catalog/data.json (d, x, m). Новий список ставиться, лише якщо він
не коротший за старий. Ще раз чистить: ієрогліфи, «масив», умови продавця (доставка, гарантія, монтаж)."""
import json, glob, os, re
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CJK = re.compile(r'\s*[（(][^)）]*[㐀-鿿][^)）]*[)）]|[　-〿㐀-鿿＀-￯]+')
BADL = re.compile(r'^(тип|простір|приміщення|стиль|для кого|призначення|гарантія|доставка|встановлення|монтаж|збирання|оплата|ціна|сервіс|післяпродаж|обслуговування|мінімальне замовлення)', re.I)
BADV = re.compile(r'доставк|на поверх|гаранті|безкоштовн|монтаж включ|встановлення включ|післяпродаж|1688|淘宝', re.I)
MAS = re.compile(r'(?i)\bмасив\w*')
def cl(t): return MAS.sub('натуральне дерево', re.sub(r'\s{2,}', ' ', CJK.sub('', str(t or ''))).strip(' ;,'))
S = json.load(open('catalog/specs.json', encoding='utf-8')); F = json.load(open('catalog/fix.json', encoding='utf-8'))
D = json.load(open('catalog/data.json', encoding='utf-8')); DI = {d['a']: d for d in D}
try: AP = json.load(open('ops/deep/applied.json'))
except Exception: AP = {}
n = 0
for f in sorted(glob.glob('ops/deep/spec/*.json')):
    a = os.path.basename(f)[:-5]
    if a.startswith('_') or a not in DI: continue
    j = json.load(open(f, encoding='utf-8')); mt = os.path.getmtime(f)
    sp = [[cl(k), cl(v)] for k, v in (r for r in j.get('sp') or [] if isinstance(r, list) and len(r) == 2)]
    sp = [r for r in sp if r[0] and r[1] and not BADL.search(r[0]) and not BADV.search(r[1])]
    if len(sp) < max(6, len(S.get(a) or []) ): continue
    S[a] = sp; d = DI[a]; e = F.setdefault(a, {})
    for k in ('d', 'x'):
        v = cl(j.get(k))
        if v and 8 < len(v) <= (90 if k == 'd' else 220): d[k] = e[k] = v
    m = [cl(x) for x in (j.get('m') or []) if cl(x)][:4]
    if m: d['m'] = e['m'] = m
    d['xa'] = e['xa'] = 0; d['sp'] = sp; AP[a] = 1; n += 1
json.dump(S, open('catalog/specs.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
json.dump(F, open('catalog/fix.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
json.dump(D, open('catalog/data.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump(AP, open('ops/deep/applied.json', 'w'))
print('deep applied', n, 'total', len(AP))
