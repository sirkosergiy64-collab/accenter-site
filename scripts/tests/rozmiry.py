"""Розміри в ціні мають збігатися з розмірами в характеристиках.
Запуск: python3 scripts/tests/rozmiry.py [--list]
Падає, якщо розбіжностей стало більше, ніж LIMIT, або якщо зіпсовано вже виправлену картку,
або якщо на сторінці картки інші характеристики, ніж у catalog/data.json.
LIMIT лише зменшувати: частина рядків може бути хибною тривогою (ліжка, комплекти, світильники)."""
import collections, html, json, os, re, sys
R = os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."), 'catalog') + '/'
LIMIT = 192
FIXED = """SF-01010 SB-02002 SB-09006 CN-02009 CN-02012 CN-02017 CN-02020 CN-02022 CN-02023 CN-02025 CN-02055 CN-02056
CN-02069 CN-02086 CN-03006 CN-05001 CN-05004 CN-05008 CN-05010 CN-05011 CB-02006 CB-02009 CT-05006 CT-05021 CT-05035
DT-01009 DT-12019 LT-B7006 LT-G3020 LT-G3042 LT-H9001""".split()
D = json.load(open(R + 'data.json', encoding='utf-8'))
N=r'\d+(?:[.,]\d+)?'
f=lambda x: float(x.replace(',','.'))
SK=re.compile(r'овщин|опуск|аркас|ружин|аповн|трічк|Шкіра|шкіра|Вага|авантаж|апруг|абел|Дріт|ерез|ідвіс|паков|акув|отуж|роміжок|азор|атекс|іна$|руб|рофіл|Скло|ніжок|основи|чаші|нутрішн|плафон|абажур|егулюв|ерцал|Шухляд|шухляд|ідлогою|ідлоги|полиц|ниші|ящик|двер|Двер|ожк|ередині|ідлокіт|пинк|узголів|матрац')
SEAT=re.compile(r'сидін|сидж')
def cm(v,u): 
    if u is None: u='мм' if v>=600 else 'см'
    if u=='м' and v>=20: u='см' if v<600 else 'мм'
    if u=='см' and v>=1000: u='мм'
    return round(v*{'мм':.1,'см':1,'м':100}[u],1)
def norm(s):
    s=s.replace('\u00a0',' ').replace('×','x').replace('*','x').replace('х','x').replace('Х','x')
    s=re.sub(r'\bx\b','x',s)
    s=re.sub(r'(?<![а-яіїєґА-ЯІЇЄҐ])[ВШГДHLWDНØøФ]\s*(?=\d)','',s)
    s=re.sub(r'(\d) (\d{3})(?!\d)',r'\1\2',s)
    s=re.sub(r'(\d)\s*\(([^)\d]{0,40})\)',r'\1',s)
    return s
def units(s):
    """[(значення, одиниця)] з наслідуванням одиниці від наступного числа"""
    t=[(f(a),b or None,m) for m in re.finditer(r'('+N+r')\s*(мм|см|м)?(?![а-яіїєґ²³])',s) for a,b in [m.groups()]]
    out=[];u=None
    for v,b,m in reversed(t):
        if b: u=b
        out.append((v,b or u,m.start(),m.end()))
    return out[::-1]
def dims(s,force=False):
    """групи [v0,v1,v2] у см та діапазони"""
    s=norm(s); us=units(s); G=[];RR=[];i=0
    # групи через x
    while i<len(us):
        g=[us[i]]
        while i+1<len(us) and re.fullmatch(r'\s*(мм|см|м)?\s*x\s*',s[us[i][3]-(0):us[i+1][2]]):
            i+=1; g.append(us[i])
        G.append([cm(v,u) if (u or force or len(g)>1) else None for v,u,_,_ in g]); i+=1
    for a,b in zip(us,us[1:]):
        if re.fullmatch(r'\s*(?:мм|см|м)?\s*(?:–|—|-|до)\s*',s[a[3]:b[2]]) and (b[1] or force):
            x,y=cm(a[0],a[1] or b[1]),cm(b[0],b[1])
            if x<y: RR.append((x,y))
    return [ [x for x in g if x] for g in G if any(g)],RR
def label(l):
    l=re.sub(r'\([^)]*\)','',l.split(' · ')[0] if re.search(r'\d+\s*(см|мм|м)\b',l.split(' · ')[0]) else l); 
    g=[]
    for m in re.finditer(r'[ØøФ]?\s*'+N+r'(?:\s*(?:см|мм|м)?\s*x\s*[ØøФ]?\s*'+N+r')*(?:,\s*висота\s*'+N+r')?\s*(?:см|мм|м)(?![а-яіїєґ²³])',norm(l)):
        g+=dims(m.group(0).replace(', висота','x').replace('висота','x'))[0]
    return [x for x in g if max(x)>=10]
def close(x,S,RR,t): return any(abs(x-y)<=t for y in S) or any(a-1<=x<=b+1 for a,b in RR)
cnt=collections.Counter(); rows=[]
for d in D:
    P=[(p[0],label(p[0])) for p in d.get('p') or []]; P=[x for x in P if x[1]]
    if not P: cnt['у ціні немає розміру']+=1; continue
    bed=d['a'].startswith('LZ') or 'Ліжко' in d['n']
    A0=[];A1=[];A2=[];ALL=[];RR=[];src=[];mat=[]
    for k,v in d.get('sp') or []:
        if SK.search(k): 
            if not re.search('Спальн|спальн|матрац',k): continue
        size=re.search(r'озмір|овжин|ирин|либин|исот|іаметр|абарит|\([ШДГВDшдг]',k)
        g,r=dims(v,bool(size))
        if re.search(r'(см|мм|\bм\b)',k): g2,r2=dims(k)
        else: g2,r2=[],[]
        if not size and not any(len(x)>1 for x in g) and not re.search(r'аріант|омплект|одул|исто|Диван|Крісл|Стіл|Столик|Пуф|міс',k): continue
        g=[x for x in g if any(10<=y<=1500 for y in x)]
        if not g and not r: continue
        src.append((k,v)); 
        if SEAT.search(k): continue
        if re.search('спальн|Спальн|матрац',k+v): mat+= [y for x in g for y in x if y>=80]
        for x in g+g2:
            ALL+=x
            if len(x)>=3: A0.append(x[0]);A1.append(x[1]);A2.append(x[2])
            elif len(x)==2: A0.append(x[0]); A1.append(x[1])
            else:
                if re.search('исот',k): A2+=x
                elif re.search('либин',k): A1+=x
                elif re.search('овжин|ирин|іаметр|озмір|аріант|абарит',k): A0+=x
                else: A0+=x
        RR+=r
    if not ALL: cnt['у характеристиках немає габаритів']+=1; continue
    cnt['є що порівняти']+=1
    m0=[];m1=[];m2=[]
    for l,gs in P:
        for g in gs:
            if bed:
                S=mat or None
                if S:
                    if not close(g[0],S,RR,2): m0.append((l,g[0]))
                else:
                    if A0+A1 and not any(-2<=y-g[0]<=70 for y in A0+A1): m0.append((l,g[0]))
                continue
            if A0 and not close(g[0],ALL,RR,3 if g[0]<150 else 5): m0.append((l,g[0]))
            if len(g)>2 and A1 and not close(g[1],ALL,RR,3): m1.append((l,g[1]))
            h=g[2] if len(g)>2 else (g[1] if len(g)==2 else None)
            if h and (A2 if len(g)>2 else (A2 or A1)) and not close(h,ALL,RR,3): m2.append((l,h))
    if m0 or m1 or m2:
        rows.append(dict(a=d['a'],n=d['n'],c=d['c'],p=[x[0] for x in P],src=src,m0=m0,m1=m1,m2=m2,nP=len(P)))

bad = []
flag = {r['a'] for r in rows}
print('моделей', len(D), '| порівняно', cnt['є що порівняти'], '| розбіжностей', len(rows), 'з дозволених', LIMIT)
if '--list' in sys.argv:
    for r in rows: print(r['a'], r['n'], '|', '; '.join(r['p']), '|', '; '.join(k + ': ' + v for k, v in r['src']))
if len(rows) > LIMIT: bad.append(f'розбіжностей стало {len(rows)}, було {LIMIT}')
bad += [f'{a}: знову різні розміри в ціні й характеристиках' for a in FIXED if a in flag]
S = json.load(open(R + 'specs.json', encoding='utf-8'))
M = {d['a']: d for d in D}
for a in FIXED:
    if S[a] != M[a]['sp']: bad.append(f'{a}: specs.json і data.json різні')
    h = html.unescape(open(f'{R}m/{a}/index.html', encoding='utf-8').read())
    bad += [f'{a}: на сторінці нема «{k}: {v}»' for k, v in M[a]['sp'] if re.match('Розмір|Довж|Шир|Глиб|Вис|Діам|Варіант', k) and f'<tr><td>{k}</td><td>{v}</td></tr>' not in h]
print('\n'.join(bad) if bad else 'OK')
sys.exit(bool(bad))
