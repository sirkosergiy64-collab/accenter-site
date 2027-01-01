"""Окрема сторінка для кожної моделі: /catalog/m/<АРТИКУЛ>/ (SEO + посилання для клієнта).
Запуск після seo.py: python3 scripts/products.py"""
import json, os, re, html, shutil
from urllib.parse import quote
import sys as _s0; _s0.path.insert(0, 'scripts')
from uah import uah, uah_n
SM = 'ops/sitemap_all.xml'  # робочий список усіх адрес; sitemap.xml і його частини будує scripts/sitemaps.py

SITE = 'https://accenter.agency'
D = json.load(open('catalog/data.json', encoding='utf-8'))
import glob as _g
for _f in sorted(_g.glob('catalog/pending*.json')):
    D += json.load(open(_f, encoding='utf-8'))
NOP = lambda d: d['p'][0][1] is None
SOC_HTML = '<!--SOC--><div class="soc" style="flex-basis:100%;width:100%;display:flex;flex-wrap:wrap;align-items:center;justify-content:flex-start;gap:4px 18px;margin-top:8px"><span>Ми в мережі:</span><a href="https://www.instagram.com/accenter.agency/" target="_blank" rel="noopener" aria-label="Accenter у Instagram" style="display:inline-flex;align-items:center;gap:6px;padding:6px 0"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor" stroke="none"/></svg>Instagram</a><a href="https://www.facebook.com/accenter.agency" target="_blank" rel="noopener" aria-label="Accenter у Facebook" style="display:inline-flex;align-items:center;gap:6px;padding:6px 0"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none"><path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z"/></svg>Facebook</a><a href="https://www.threads.com/@accenter.agency" target="_blank" rel="noopener" aria-label="Accenter у Threads" style="display:inline-flex;align-items:center;gap:6px;padding:6px 0"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none"><circle cx="12" cy="12" r="4"/><path d="M16 8v5a3 3 0 0 0 6 0v-1a10 10 0 1 0-3.92 7.94"/></svg>Threads</a><a href="https://t.me/accentr_home" target="_blank" rel="noopener" aria-label="Accenter у Telegram" style="display:inline-flex;align-items:center;gap:6px;padding:6px 0"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none"><path d="M22 2L11 13"/><path d="M22 2l-7 20-4-9-9-4 20-7z"/></svg>Telegram</a><a href="https://www.pinterest.com/accenter_home/" target="_blank" rel="noopener" aria-label="Accenter у Pinterest" style="display:inline-flex;align-items:center;gap:6px;padding:6px 0"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="flex:none"><circle cx="12" cy="12" r="9.5"/><path d="M10.6 21.2l1.7-7.8"/><path d="M9.6 10.2c.3-1.9 1.7-3.2 3.6-3.2 2 0 3.4 1.4 3.4 3.3 0 2.5-1.5 4.4-3.6 4.4-1.1 0-1.8-.7-1.6-1.7"/></svg>Pinterest</a></div><!--/SOC-->'

def SEAMIN(d):
    v = [x[0] for x in (d.get('ps') or []) if x and x[0] is not None]
    return min(v) if v else None
def duo(d):
    if NOP(d): return '<b>ціна за запитом</b>'
    rl = min(r[1] for r in d['p'] if r[1] is not None); sm = SEAMIN(d)
    if sm is not None and sm < rl: return f'<b>від ${fmt(sm)}</b> <small class="sm">морем</small>'   # найнижча ціна (морем); у картці — обидва варіанти
    return f'<b>від ${fmt(rl)}</b>'
MINP = lambda d: 10**9 if NOP(d) else min(r[1] for r in d['p'])
STYLE = open('scripts/seo_style.css', encoding='utf-8').read()
GTAG = open('scripts/gtag.html', encoding='utf-8').read()
SLUG = {'Консолі': 'konsoli', 'Журнальні столи': 'zhurnalni-stoly', 'Буфети': 'bufety', 'Обідні столи': 'obidni-stoly',
        'Приставні столики': 'prystavni-stolyky', 'Комоди': 'komody', 'Туалетні столики': 'tualetni-stolyky',
        'Шафи й вітрини': 'shafy-vitryny', 'ТВ-тумби': 'tv-tumby', 'Світильники': 'svitylnyky', 'Крісла': 'krisla', 'Сантехніка': 'santekhnika', 'Меблі для тераси': 'terasa', 'Вогонь і гриль': 'vohon-i-hryl', 'Перголи й альтанки': 'perholy-altanky', "М'які меблі": 'miaki-mebli', 'Картини': 'kartyny', 'Арт-об’єкти': 'dekor', 'Килими': 'kylymy'}
# Та сама модель розрахунку, що й у калькуляторі каталогу
SHIP_LO, SHIP_HI, PAD = 300, 450, 10
DEF = {'Консолі': [120, 35, 80], 'Журнальні столи': [100, 60, 45], 'Буфети': [160, 45, 85], 'Комоди': [100, 45, 100],
       'ТВ-тумби': [180, 40, 50], 'Обідні столи': [160, 90, 76], 'Приставні столики': [50, 50, 55],
       'Туалетні столики': [100, 45, 140], 'Шафи й вітрини': [100, 45, 200], 'Інше': [100, 50, 80], 'Світильники': [50, 50, 50], 'Крісла': [80, 80, 100], 'Сантехніка': [170, 80, 60], 'Вогонь і гриль': [120, 70, 110], 'Перголи й альтанки': [400, 300, 250], 'Меблі для тераси': [200, 90, 80], "М'які меблі": [240, 100, 80], 'Картини': [80, 5, 100], 'Арт-об’єкти': [50, 50, 170], 'Килими': [200, 1, 300]}
esc = lambda s: html.escape(str(s), quote=True)
fmt = lambda n: f'{round(n):,}'.replace(',', ' ')

# shippingDetails не додаємо: Google вимагає в ньому термін доставки (deliveryTime), а реального терміну поки немає (Сергій, 22.12)
def dims(label, cat):
    df = DEF.get(cat, [100, 50, 80])
    n = [float(x.replace(',', '.')) for x in re.findall(r'\d+(?:[.,]\d+)?', label)]
    n = [x for x in n if 15 <= x <= 400]
    if 'Ø' in label and n: return [n[0], n[0], n[1] if len(n) > 1 else df[2]]
    if len(n) >= 3: return n[:3]
    if len(n) == 2: return [n[0], n[1], df[2]]
    if len(n) == 1: return [n[0], min(df[1], n[0]), df[2]]
    return df

def ship(lab, cat):
    x = dims(lab, cat)
    v = (x[0] + PAD) * (x[1] + PAD) * (x[2] + PAD) / 1e6
    return v, v * (SHIP_LO + SHIP_HI) / 2

def price(a, b): return 'за запитом' if a is None else f'${fmt(a)}' if a == b else f'від ${fmt(a)}'

CSS = STYLE + '''
.dlv{display:flex;flex-wrap:wrap;gap:6px 16px;margin:4px 0 10px;font:14px/1.35 Inter,sans-serif;color:#5d5446}.dlv span:before{content:'';display:inline-block;width:8px;height:8px;border-radius:50%;background:#C9A063;margin-right:7px;vertical-align:middle}
.sm{color:#8a7f6e;font:500 12px Inter,sans-serif}
.pp{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:32px;align-items:start;padding:28px 0 8px}
@media(max-width:820px){.pp{grid-template-columns:minmax(0,1fr);gap:18px}}
.ph img{width:100%;aspect-ratio:1;object-fit:cover;border-radius:16px;display:block;background:var(--line)}
.gal{position:relative}.gs{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;gap:8px;border-radius:16px;scrollbar-width:none}.gs::-webkit-scrollbar{display:none}
.gs img{flex:0 0 100%;width:100%;height:auto;aspect-ratio:1;object-fit:cover;scroll-snap-align:center;border-radius:16px}
.gn{position:absolute;right:12px;bottom:12px;background:rgba(20,18,15,.7);color:#fff;font:600 12px Inter,sans-serif;padding:4px 9px;border-radius:99px}
.gt{display:flex;gap:6px;overflow-x:auto;margin-top:8px;scrollbar-width:none}.gt img{flex:0 0 62px;width:62px;height:62px;aspect-ratio:1;border-radius:8px;cursor:pointer;opacity:.65;border:2px solid transparent}.gt img.on{opacity:1;border-color:#C9A063}@media(hover:hover) and (min-width:821px){.gt{flex-wrap:wrap;overflow:visible}.gt img{flex:0 0 76px;width:76px;height:76px;object-fit:cover;transition:opacity .15s}.gt img:hover{opacity:1}}
.gb{position:absolute;top:50%;transform:translateY(-50%);width:38px;height:38px;border-radius:50%;border:0;background:rgba(255,255,255,.85);font-size:20px;cursor:pointer}.gb.l{left:10px}.gb.r{right:10px}@media(max-width:820px){.gb{width:34px;height:34px;font-size:18px}}.gs img,.rg img{cursor:zoom-in}
.pi .art{font-size:13px}.pi h1{font:400 clamp(30px,4vw,44px)/1.1 Lora,serif;margin:4px 0 6px;color:var(--ink)}
.pi .ds{color:#6f685e;margin:0 0 16px}.more .grid{display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:10px!important}@media(min-width:700px){.more .grid{grid-template-columns:repeat(3,minmax(0,1fr))!important;gap:14px!important}}@media(min-width:1050px){.more .grid{grid-template-columns:repeat(4,minmax(0,1fr))!important}}.more .c{display:flex!important;flex-direction:column;padding:0!important;overflow:hidden;border-radius:14px}.more .c>a{display:block}.more .c img{width:100%!important;height:auto!important;aspect-ratio:1/1;object-fit:cover;display:block;margin:0!important;border-radius:0!important;float:none!important}.more .c>div{padding:8px 10px 10px}.more .c .art{font-size:11.5px}.more .c h2{font-size:15.5px!important;line-height:1.2;margin:2px 0 4px!important}.more .c .ds{display:none}.more .c p{margin:0;font-size:14px}
table.t{width:100%;border-collapse:collapse;font-size:15px;margin:0 0 6px}
.t th{text-align:left;font-size:12px;color:#8a8278;font-weight:600;padding:0 0 6px}
.t td{padding:10px 0;border-top:1px solid var(--line);vertical-align:top}.t td+td,.t th+th{text-align:right;white-space:nowrap;padding-left:12px}
.t small{display:block;color:#8a8278;font-size:12px}
.tot{font-weight:700}.tot.sea{font-weight:500;color:#6b6258}.t th small{font-weight:400;color:#8a8175}
.sn{font-size:12.5px;color:#8a8278;margin:6px 0 18px}
.real{margin:34px 0 0}.real h2{font:400 26px Lora,serif;margin:0 0 6px}.real p{color:#6b6357;margin:0 0 14px;font-size:14px}.rg{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:10px}.rg img{width:100%;height:260px;object-fit:cover;border-radius:12px;display:block}
.kv{margin:0 0 14px}.kv b{display:block;font-size:12px;color:#94723e;text-transform:uppercase;letter-spacing:.06em;margin-bottom:4px}
.kv ul{margin:0;padding-left:18px;color:#4a453e;font-size:14.5px}
.cta{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0 6px}
.cta a{display:inline-flex;align-items:center;justify-content:center;min-height:46px;padding:0 20px;border-radius:99px;font-weight:600;font-size:15px;text-decoration:none}
.cta .p{background:var(--gold);color:#1d1a16}.cta .o{border:1px solid var(--gold);color:#94723e}
.cta button.o{background:none;min-height:46px;padding:0 20px;border-radius:99px;font:600 15px Inter,sans-serif;cursor:pointer}.vbn{font-size:13px;color:#6f685e;margin:4px 0 10px}
.cta button.o{display:inline-flex;align-items:center;min-height:46px;padding:0 20px;border-radius:99px;font:600 15px Inter,sans-serif;background:transparent;cursor:pointer}.cta .mfav.on{background:#f1e8d8}
.mfn{margin:4px 0 0;font-size:14px}.mfn a{color:#94723e;font-weight:600}
.spec{display:none}.pdfc{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:0 0 8px;font-size:13px;color:#6f685e}.pdfc[hidden]{display:none}.pdfc button{border:1px solid var(--gold);background:#fff;color:#7a5c25;border-radius:99px;padding:8px 14px;font:600 13.5px Inter,sans-serif;cursor:pointer}
@media print{@page{size:A4;margin:12mm}body.pr>*:not(main){display:none!important}body.pr main>*:not(.spec){display:none!important}body.pr .spec{display:block!important;color:#1d1a16;font:12.5px/1.45 Inter,Arial,sans-serif}body.pr{background:#fff!important}
.spec .sh{display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid #C9A063;padding-bottom:8px;margin-bottom:12px}.spec .sh img{height:34px;width:34px;border-radius:6px;vertical-align:middle;margin-right:8px}.spec .sh b{font:600 18px Lora,Georgia,serif;letter-spacing:.08em}.spec .sh span{font-size:11px;color:#6f685e;text-align:right}
.spec .sn{font:400 24px/1.15 Lora,Georgia,serif;margin:0 0 2px}.spec .sa{color:#94723e;font-weight:600;font-size:12px}.spec .sx{margin:6px 0 10px}
.spec .sg{display:grid;grid-template-columns:2fr 1fr;gap:6px;margin:0 0 12px;max-width:76%}.spec .sg img{width:100%;aspect-ratio:1;object-fit:cover;border-radius:6px;display:block}.spec .sg img:first-child{grid-row:span 2}.spec .sg.s1{grid-template-columns:1fr;max-width:60%}.spec .sg.s2{grid-template-columns:1fr 1fr}.spec .sg.s1 img:first-child,.spec .sg.s2 img:first-child{grid-row:auto}
.spec table{width:100%;border-collapse:collapse;margin:0 0 10px}.spec td,.spec th{border-top:1px solid #e5ddd0;padding:5px 0;text-align:left;vertical-align:top;font-size:12px}.spec td+td,.spec th+th{text-align:right;padding-left:10px}.spec h3{font:600 11px Inter,sans-serif;text-transform:uppercase;letter-spacing:.06em;color:#94723e;margin:12px 0 4px}
.spec .sf{margin-top:14px;padding-top:8px;border-top:1px solid #e5ddd0;font-size:11px;color:#6f685e}body.pr.np .spec .spr{display:none}.spec,.spec *{-webkit-print-color-adjust:exact;print-color-adjust:exact}.spec .sg,.spec tr{break-inside:avoid}}
.trust{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:14px 0 0;padding:0;list-style:none;font-size:13.5px;color:#4a453e}
.trust li{background:#fff;border:1px solid var(--line);border-radius:12px;padding:10px 12px}
'''

DECOR = None
# Декор рекомендуємо тільки там, де він пасує за стилем, кольором і матеріалами меблів
DEC_TAGS = {'wood': ('дерев',), 'gold': ('золот', 'латун', 'бронз'), 'white': ('біл',), 'stone': ('камінь',)}
FUR_TAGS = {'wood': ('горіх', 'дерев', 'коричнев', 'натурал', 'тик', 'дуб'),
            'white': ('біл', 'кремов', 'бежев', 'світл', 'молочн'),
            'black': ('чорн', 'графіт'),
            'gold': ('золот', 'латун', 'бронз'),
            'stone': ('травертин', 'мармур', 'камін', 'керамограніт')}
# які «тони» декору пасують до тону меблів
AFF = {'wood': {'wood': 3, 'gold': 2}, 'white': {'white': 3, 'gold': 1, 'stone': 1},
       'black': {'gold': 3, 'wood': 1}, 'gold': {'gold': 3, 'white': 1}, 'stone': {'stone': 3, 'white': 2, 'wood': 1}}
# стилі меблів, до яких пасує наш декор (зараз увесь декор — ретро/вінтаж), і які тони декору там доречні
STY_OK = {'Ретро і вінтаж': None, 'Французький стиль': None,
          'Ваби-сабі': {'wood', 'white', 'stone'}, 'Кремовий стиль': {'white', 'stone', 'wood'},
          'Новий китайський': {'wood', 'stone'}}

def _tags(text, table):
    t = text.lower()
    return {k for k, ws in table.items() if any(w in t for w in ws)}

def _ftext(x):
    return ' '.join([x.get('n', ''), x.get('d', '')] + x.get('mt', []) + x.get('m', []) + x.get('o', []))

def decor_pick(d, decor):
    hit = [st for st in d.get('s', []) if st in STY_OK]
    if not hit: return []
    allowed = None if any(STY_OK[st] is None for st in hit) else set().union(*(STY_OK[st] for st in hit))
    ftone = _tags(_ftext(d), FUR_TAGS)
    dstyle = set(d.get('s', []))
    scored = []
    for x in decor:
        dt = _tags(x.get('d', '') + ' ' + ' '.join(x.get('mt', [])), DEC_TAGS)
        if allowed is not None and not (dt & allowed): continue
        sc = sum(AFF.get(f, {}).get(t, 0) for f in ftone for t in dt)
        sc += 2 * len(dstyle & set(x.get('s', [])))
        if set(m.lower() for m in d.get('m', [])) & set(m.lower() for m in x.get('m', [])): sc += 1
        if ftone and sc < 3: continue
        scored.append((-sc, NOP(x), hash(d['a'] + x['a']) % 97, x))
    scored.sort(key=lambda t: t[:3])
    return [t[3] for t in scored[:4]]

def decor_block(d):
    global DECOR
    if d['c'] == 'Декор': return ''
    if DECOR is None:
        DECOR = [x for x in json.load(open('catalog/data.json', encoding='utf-8')) if x['c'] == 'Декор']
    if not DECOR: return ''
    pool = decor_pick(d, DECOR)
    if len(pool) < 2: return ''
    cards = ''.join(f'<article class="c"><a href="/catalog/m/{esc(r["a"])}/"><img src="/catalog/img/{esc(r["a"])}.jpg?v={r.get("iv","")}" alt="{esc(r["n"])}" loading="lazy" width="400" height="400"></a>'
                    f'<div><h2><a href="/catalog/m/{esc(r["a"])}/" style="text-decoration:none">{esc(r["n"])}</a></h2>'
                    f'<p class="ds">{esc(r.get("d", ""))}</p><p>{duo(r)}</p></div></article>' for r in pool)
    return f'<section class="more"><h2>Декор у тон до цієї моделі</h2><p style="color:#6b6357;margin:-4px 0 14px">Підібрали за стилем, кольором і матеріалами. Декор їде в тому ж контейнері, що й меблі. <a href="/catalog/dekor/">Увесь декор →</a></p><div class="grid">{cards}</div></section>'

FJS = '<script src="/assets/fav.js?v=2" defer></script>'
GJS = '''<script>(()=>{const s=document.querySelector('.gs');if(!s)return;const t=[...document.querySelectorAll('.gt img')],n=document.querySelector('.gn'),N=s.children.length;
const go=i=>s.scrollTo({left:s.clientWidth*i+8*i,behavior:'smooth'});const cur=()=>Math.round(s.scrollLeft/(s.clientWidth+8));
s.addEventListener('scroll',()=>{const i=cur();n.textContent=(i+1)+' / '+N;t.forEach((x,j)=>x.classList.toggle('on',j===i))},{passive:true});
t.forEach((x,j)=>{x.onclick=()=>go(j);x.addEventListener('mouseenter',()=>{if(matchMedia('(hover:hover)').matches)s.scrollTo({left:s.clientWidth*j+8*j,behavior:'auto'})})});document.querySelector('.gb.l').onclick=()=>go(Math.max(0,cur()-1));document.querySelector('.gb.r').onclick=()=>go(Math.min(N-1,cur()+1));})()</script>'''

LBJS = '''<div class="lb" id="lb" hidden role="dialog" aria-modal="true" aria-label="Перегляд фото"><button class="lbx" aria-label="Закрити">×</button><button class="lbp" aria-label="Попереднє фото">‹</button><div class="lbt"><img alt=""></div><button class="lbn" aria-label="Наступне фото">›</button><span class="lbc"></span></div>
<style>.lb{position:fixed;inset:0;z-index:100;background:rgba(12,11,10,.96);display:flex;align-items:center;justify-content:center;touch-action:pan-y pinch-zoom}.lb[hidden]{display:none}.lbt{width:100%;height:100%;display:flex;align-items:center;justify-content:center;overflow:hidden}.lbt img{max-width:100%;max-height:100%;object-fit:contain;transition:transform .25s ease;user-select:none;-webkit-user-drag:none}.lb button{position:absolute;border:0;background:rgba(255,255,255,.14);color:#fff;border-radius:50%;width:46px;height:46px;font-size:26px;line-height:1;cursor:pointer;z-index:2}.lbx{top:max(12px,env(safe-area-inset-top));right:12px}.lbp{left:10px;top:50%;transform:translateY(-50%)}.lbn{right:10px;top:50%;transform:translateY(-50%)}.lbc{position:absolute;bottom:max(16px,env(safe-area-inset-bottom));left:50%;transform:translateX(-50%);color:#fff;font:600 14px Inter,sans-serif;background:rgba(0,0,0,.45);padding:5px 12px;border-radius:99px}@media(max-width:820px){.lbp,.lbn{width:40px;height:40px;font-size:22px;background:rgba(255,255,255,.1)}}</style>
<script>(()=>{const lb=document.getElementById('lb');if(!lb)return;const im=lb.querySelector('img'),c=lb.querySelector('.lbc');let L=[],i=0,open=false;
const set=k=>{i=(k+L.length)%L.length;im.style.transform='';im.src=L[i];c.textContent=(i+1)+' / '+L.length;[1,-1].forEach(d=>{const p=new Image();p.src=L[(i+d+L.length)%L.length]})};
const show=(list,k)=>{L=list;set(k);lb.hidden=false;document.body.style.overflow='hidden';if(!open){history.pushState({lb:1},'');open=true}};
const hide=()=>{lb.hidden=true;document.body.style.overflow='';};
lb.querySelector('.lbx').onclick=()=>{if(open){open=false;history.back()}hide()};
lb.querySelector('.lbp').onclick=e=>{e.stopPropagation();set(i-1)};lb.querySelector('.lbn').onclick=e=>{e.stopPropagation();set(i+1)};
lb.querySelector('.lbt').onclick=e=>{if(e.target===e.currentTarget)lb.querySelector('.lbx').click()};
addEventListener('popstate',()=>{if(!lb.hidden){open=false;hide()}});
addEventListener('keydown',e=>{if(lb.hidden)return;if(e.key==='ArrowLeft')set(i-1);else if(e.key==='ArrowRight')set(i+1);else if(e.key==='Escape')lb.querySelector('.lbx').click()});
let x0=null,y0=0;lb.addEventListener('touchstart',e=>{if(e.touches.length===1){x0=e.touches[0].clientX;y0=e.touches[0].clientY}else x0=null},{passive:true});
lb.addEventListener('touchmove',e=>{if(x0===null||e.touches.length!==1)return;const dx=e.touches[0].clientX-x0;if(Math.abs(dx)>Math.abs(e.touches[0].clientY-y0))im.style.transform='translateX('+dx+'px)'},{passive:true});
lb.addEventListener('touchend',e=>{if(x0===null)return;const t=e.changedTouches[0],dx=t.clientX-x0,dy=t.clientY-y0;x0=null;if(Math.abs(dx)>50&&Math.abs(dx)>Math.abs(dy))set(i+(dx<0?1:-1));else if(dy>110&&Math.abs(dy)>Math.abs(dx))lb.querySelector('.lbx').click();else im.style.transform=''});
const G=[...document.querySelectorAll('.gs img')],GL=G.map(x=>x.src);G.forEach((x,k)=>x.addEventListener('click',()=>show(GL,k)));
const R=[...document.querySelectorAll('.rg a.lbr')],RL=R.map(x=>x.href);R.forEach((x,k)=>x.addEventListener('click',e=>{e.preventDefault();show(RL,k)}));})()</script>'''

R2B = 'https://pub-f0b7a707678b4368b5401dcab3609e1b.r2.dev/g/'
def gsrc(d, i):
    if d.get('gr') and d.get('gi') and isinstance(d['gi'][i - 1], str):   # «L6» — фото з репо (напр. перекладені фото опису) серед фото з R2
        return f'/catalog/img/g/{d["a"]}/{d["gi"][i - 1][1:]}.jpg?v={d.get("iv","")}'
    return f'{R2B}{d["a"]}/{(d.get("gi") or [])[i - 1] if d.get("gi") else i}.webp' if d.get('gr') else f'/catalog/img/g/{d["a"]}/{i}.jpg?v={d.get("iv","")}'

def gallery(d):
    a, n, k = d['a'], d['n'], d.get('g')
    if not k:
        return f'<img src="/catalog/img/{a}.jpg?v={d.get("iv","")}" alt="{esc(n)}" width="400" height="400">'
    srcs = [gsrc(d, i) for i in range(1, k + 1)]
    big = ''.join(f'<img src="{s}" alt="{esc(n)} — фото {i}" width="800" height="800"{" fetchpriority=\"high\"" if i == 1 else " loading=\"lazy\""}>' for i, s in enumerate(srcs, 1))
    th = ''.join(f'<img src="{s}" alt="" loading="lazy"{" class=\"on\"" if i == 1 else ""}>' for i, s in enumerate(srcs, 1))
    return f'<div class="gal"><div class="gs">{big}</div><span class="gn">1 / {k}</span><button class="gb l" aria-label="Попереднє фото">‹</button><button class="gb r" aria-label="Наступне фото">›</button></div><div class="gt">{th}</div>{GJS}'

try: BP = json.load(open('ops/bp.json', encoding='utf-8'))
except Exception: BP = {}
def buyer(d):
    k = BP.get(d['a'])
    if not k: return ''
    im = ''.join(f'<a href="/catalog/img/b/{esc(d["a"])}/{i}.jpg" target="_blank" rel="noopener"><img src="/catalog/img/b/{esc(d["a"])}/{i}.jpg" alt="{esc(d["n"])} — фото покупця {i}" loading="lazy"></a>' for i in range(1, k + 1))
    return ('<section class="bpx"><h3>Фото покупців</h3><p>Реальні фото від покупців фабрики — без обробки, як модель виглядає вживу.</p>'
            f'<div class="bpg">{im}</div></section><style>.bpx{{margin:18px 0 0}}.bpx h3{{font:500 20px Lora,serif;margin:0 0 2px}}.bpx p{{margin:0 0 10px;font-size:14px;color:#8f877b}}'
            '.bpg{display:flex;gap:8px;overflow-x:auto;scrollbar-width:none}.bpg::-webkit-scrollbar{display:none}.bpg img{height:180px;width:auto;border-radius:10px;display:block}</style>')

try: RV = json.load(open('ops/reviews.json', encoding='utf-8'))
except Exception: RV = []
R2V = 'https://pub-f0b7a707678b4368b5401dcab3609e1b.r2.dev/rev/out/'
def review_block(d):
    hits = [(r, it) for r in RV for it in r.get('items', []) if it.get('a') == d['a']]
    if not hits: return ''
    h = ''
    for r, it in hits:
        h += (f'<figure class="rvf"><video controls playsinline preload="none" poster="/vidguky/img/{esc(it["v"])}.jpg"><source src="{R2V}{esc(it["v"])}.mp4" type="video/mp4"></video>'
              f'<figcaption><b>{esc(r["title"])}</b><span class="rvl">{esc(r["who"])}</span>{esc(it.get("t") or r["text"])}</figcaption></figure>')
    return ('<section class="rvx" id="vidguk"><h2>Відгук: ця модель уже в інтер’єрі</h2>'
            '<p class="rvs">Реальне відео після доставки й монтажу — не рендер і не фото з фабрики. <a href="/vidguky/">Усі відгуки →</a></p>'
            f'{h}</section><style>.rvx{{margin:26px 0 0}}.rvx h2{{font:500 24px Lora,serif;margin:0 0 4px}}.rvs{{margin:0 0 12px;color:#8f877b;font-size:14px}}'
            '.rvf{margin:0 0 14px;display:grid;gap:14px;align-items:start}@media(min-width:760px){.rvf{grid-template-columns:minmax(0,340px) 1fr}}'
            '.rvf video{width:100%;max-height:70vh;border-radius:14px;background:#111;display:block}.rvf figcaption{font-size:15px;line-height:1.6;color:#4a453e}'
            '.rvf b{display:block;font:500 19px Lora,serif;color:#1b1a18;margin:0 0 4px}.rvl{display:inline-block;margin:0 0 8px;padding:3px 10px;border-radius:99px;background:#efe4cf;color:#7a5c25;font-size:12px;font-weight:600}</style>')

def fk(a):  # справжня фабрика (поле fb з приватних даних); невідома — без групування
    return FB.get(a) or ('_' + a)
FB = {x['a']: x['fb'] for x in json.load(open('catalog/data.json', encoding='utf-8')) if x.get('fb')}

FABC = None
def fab_block(d):
    global FABC
    if FABC is None:
        FABC = {}
        for x in json.load(open('catalog/data.json', encoding='utf-8')): k = fk(x['a']); FABC[k] = FABC.get(k, 0) + 1
    n = FABC.get(fk(d['a']), 0)
    if n < 2: return ''
    return f'<p style="margin:22px 0 0"><a href="/catalog/?f={fk(d["a"])}" style="display:inline-block;padding:12px 18px;border-radius:14px;background:#efe4cf;color:#7a5c25;font:600 15px Inter,sans-serif;text-decoration:none">Усі моделі цієї фабрики ({n}) →</a></p>'

def real_block(d):
    k = d.get('rp')
    if not k: return ''
    imgs = ''.join(f'<a class="lbr" href="/assets/real/{d["a"]}/{i}.jpg"><img src="/assets/real/{d["a"]}/{i}.jpg" alt="Реальне фото {esc(d["n"])} від покупця фабрики" loading="lazy"></a>' for i in range(1, k + 1))
    return f'<section class="real" id="real"><h2>Реальні фото від покупців фабрики</h2><p>Фото цієї моделі, які зробили покупці фабрики після доставки. Не рендер і не студійна зйомка.</p><div class="rg">{imgs}</div></section>'

def video_block(d):
    k = d.get('vd')
    if not k: return ''
    vids = ''.join(f'<video controls playsinline preload="none" poster="/assets/video/{d["a"]}/{i}.jpg"><source src="/assets/video/{d["a"]}/{i}.mp4" type="video/mp4"></video>' for i in range(1, k + 1))
    return f'<section class="vid" id="video"><h2>Відео</h2><p>Реальне відео моделі: з фабрики або від покупців. Не рендер.</p><div class="vg">{vids}</div></section>'

PDFJS = """<script>(()=>{const b=document.querySelector('.mpdf'),c=document.querySelector('.pdfc');if(!b||!c)return;b.onclick=()=>{c.hidden=!c.hidden};
const go=np=>{const sp=document.querySelector('.spec'),t=document.querySelector('table.t');sp.querySelector('.spr').innerHTML='<h3>Ціни</h3>'+(t?t.outerHTML:'')+'<p style="font-size:11px;color:#6f685e;margin:0">'+((document.querySelector('.sn')||{}).textContent||'')+'</p>';
sp.querySelectorAll('img[data-src]').forEach(x=>{x.src=x.dataset.src;x.removeAttribute('data-src')});const all=[...sp.querySelectorAll('img')];
Promise.race([Promise.all(all.map(x=>x.complete?0:new Promise(r=>{x.onload=x.onerror=r}))),new Promise(r=>setTimeout(r,5000))]).then(()=>{const T=document.title;document.title=sp.dataset.t;document.body.classList.add('pr');document.body.classList.toggle('np',np);
const off=()=>{document.body.classList.remove('pr','np');document.title=T;removeEventListener('afterprint',off)};addEventListener('afterprint',off);window.print()});c.hidden=true};
c.querySelector('.wp').onclick=()=>go(false);c.querySelector('.np').onclick=()=>go(true)})()</script>"""

# Аванс за категорією, % (решта товарів — 50)
ADV = {'Перголи й альтанки': 70}
# Вкладки «Доставка · Оплата · Повернення» на картці (07.12.2026, за зразком ProHouse)
INFO_TABS = ('<section class="itb" aria-label="Доставка, оплата, повернення">'
 '<input type="radio" name="itb" id="it1" checked><input type="radio" name="itb" id="it2"><input type="radio" name="itb" id="it3">'
 '<div class="itn"><label for="it1">Доставка</label><label for="it2">Оплата</label><label for="it3">Повернення</label></div>'
 '<div class="itp p1"><p>Ціна на картці — під ключ: виготовлення, доставка з Китаю до Львова й упаковка.</p>'
 '<ul><li><b>Залізницею</b> — 30–40 днів у дорозі.</li><li><b>Морем</b> — 2–2,5 місяця, дешевше.</li>'
 '<li>По Україні — Нова пошта або інший перевізник, за його тарифом. Підйом на поверх замовляється в перевізника окремо.</li>'
 '<li>Обробка замовлення — зазвичай до 3 тижнів: виготовлення на фабриці, доставка на наш склад у Гуанчжоу, перевірка й пакування. Після цього меблі їдуть до Львова.</li></ul>'
 '<a href="/dostavka/">Усе про доставку →</a></div>'
 '<div class="itp p2"><ul><li><b>50% передоплата</b> — запускає виготовлення.</li><li><b>Решта 50%</b> — коли меблі прибули до Львова, перед відправкою у ваше місто.</li>'
 '<li>Оплата в гривнях, безготівково на рахунок ФОП.</li>'
 '<li>Курс фіксуємо перед кожною оплатою, точну суму — в рахунку.</li></ul>'
 '<p class="itw"><b>Чому передоплата?</b> Виріб роблять саме під вас, а від замовлення до доставки минає кілька місяців — за цей час плани можуть змінитися. Жодна фабрика не почне виробляти диван без авансу — і ми так само: передоплата — взаємна гарантія, що виробництво запуститься, а замовлення дочекається свого власника.</p>'
 '<a href="/faq/#peredoplata">Детальніше →</a></div>'
 '<div class="itp p3"><p>Перед відправкою з Китаю перевіряємо виріб і надсилаємо вам фото й відео саме вашого замовлення. Вантаж застрахований у дорозі.</p>'
 '<ul><li>Брак, знайдений на складі в Китаї, в Україну не їде — міняємо на фабриці.</li>'
 '<li>Якщо виявили недолік після отримання — розглядаємо відповідно до чинного законодавства України.</li>'
 '<li>Меблі виготовляються під ваше замовлення, тож обмін і повернення товару належної якості не передбачені законом.</li></ul>'
 '<a href="/garantiya/">Гарантія, обмін і повернення →</a></div>'
 '</section><style>.itb{margin:26px 0 0;background:#fff;border:1px solid var(--line,#e6dfd3);border-radius:16px;padding:6px 18px 18px}'
 '.itb>input{position:absolute;opacity:0;pointer-events:none}.itn{display:flex;gap:4px;border-bottom:1px solid #eee7da;margin:0 0 14px;overflow-x:auto}'
 '.itn label{flex:1;text-align:center;padding:14px 8px 12px;font:600 13px Inter,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:#8f877b;cursor:pointer;border-bottom:2px solid transparent;white-space:nowrap}'
 '#it1:checked~.itn label[for=it1],#it2:checked~.itn label[for=it2],#it3:checked~.itn label[for=it3]{color:#1d1a16;border-color:#C9A063}'
 '.itp{display:none;font-size:15px;line-height:1.6;color:#4a453e}#it1:checked~.p1,#it2:checked~.p2,#it3:checked~.p3{display:block}'
 '.itp p{margin:0 0 8px}.itp ul{margin:0 0 10px;padding-left:18px}.itp li{margin:0 0 6px}.itp a{font-weight:600;color:#7a5c25;text-decoration:none}</style>')


def rug_term(d):
    # частину килимів фабрика робить 20–25 днів, зі складом і перевіркою це близько 4 тижнів (01.01.2027)
    slow = d.get('c') == 'Килими' and any(k == 'Виготовлення' and '25' in v for k, v in d.get('sp', []))
    return 'близько 4 тижнів' if slow else 'до 3 тижнів'

def info_tabs(d):
    v = ADV.get(d.get('c'), 50)
    w = {'perholy': 'перголу', 'altanky': 'альтанку'}.get(d.get('sc'), 'килим' if d.get('c') == 'Килими' else 'диван')
    tabs = INFO_TABS
    if d.get('c') == 'Килими':
        tabs = tabs.replace('зазвичай до 3 тижнів', rug_term(d)).replace('Після цього меблі їдуть', 'Після цього килим їде').replace('коли меблі прибули', 'коли килим прибув')
        # морем не дешевше хоч для одного варіанта: слово «дешевше» не пишемо (01.01.2027)
        if any(s and s[0] is not None and s[0] >= p[1] for p, s in zip(d.get('p') or [], d.get('ps') or [])):
            tabs = tabs.replace('2–2,5 місяця, дешевше.', '2–2,5 місяця.')
    return tabs.replace('виробляти диван без авансу', f'виробляти {w} без авансу').replace('<b>50% передоплата</b>', f'<b>{v}% передоплата</b>').replace('<b>Решта 50%</b>', f'<b>Решта {100 - v}%</b>')

# Фабричні коди (артикул, модель, номер сертифіката) на сайт не виводимо: за ними легко знайти фабрику (23.12.2026)
HIDE_SP = {'артикул', 'модель', 'моделі', 'номер сертифіката', 'номер сертифіката 3c'}
def spv(d):
    return [(k, v) for k, v in (d.get('sp') or []) if k.strip().lower() not in HIDE_SP]

def spec_block(d):
    a, n, k = d['a'], d['n'], d.get('g') or 0
    srcs = [gsrc(d, i) for i in range(1, min(k, 3) + 1)] or [f'/catalog/img/{a}.jpg?v={d.get("iv","")}']
    cls = {1: ' s1', 2: ' s2'}.get(len(srcs), '')
    imgs = ''.join(f'<img data-src="{u}" alt="">' for u in srcs)
    sp = ''.join(f'<tr><td>{esc(kk)}</td><td>{esc(v)}</td></tr>' for kk, v in spv(d))
    rows = ''
    if d.get('m'): rows += f'<tr><td>Матеріали</td><td>{esc(", ".join(d["m"]))}</td></tr>'
    if d.get('s'): rows += f'<tr><td>Стиль</td><td>{esc(", ".join(d["s"]))}</td></tr>'
    if d.get('o'): rows += '<tr><td>Варіанти</td><td>' + '<br>'.join(esc(o) for o in d['o'][:12]) + '</td></tr>'
    return (f'<section class="spec" hidden data-t="Специфікація {esc(a)} {esc(n)} — Accenter">'
            f'<div class="sh"><div><img src="/assets/logo.jpg" alt=""><b>ACCENTER</b></div><span>Дизайнерські меблі та світло · Львів<br>accenter.agency · 073 505 85 04</span></div>'
            f'<span class="sa">Артикул {esc(a)}</span><p class="sn">{esc(n)}</p>'
            + (f'<p class="sx">{esc(d.get("x") or d.get("d", ""))}</p>' if (d.get('x') or d.get('d')) else '')
            + f'<div class="sg{cls}">{imgs}</div>'
            + (f'<h3>Характеристики</h3><table>{sp}{rows}</table>' if (sp or rows) else '')
            + '<div class="spr"></div>'
            + f'<p class="sf">Виготовлення під замовлення. Ціни орієнтовні на дату друку, остаточну ціну підтверджує менеджер.<br>Сторінка моделі: accenter.agency/catalog/m/{esc(a)}/ · Тел.: +380 73 505 85 04</p></section>')

def page(d, rel):
    a, n, cat = d['a'], d['n'], d['c']
    nop = NOP(d)
    lo = None if nop else min([r[1] for r in d['p']] + ([SEAMIN(d)] if SEAMIN(d) is not None else []))
    rows = []
    ps = d.get('ps') or []
    sea = bool(ps) and not nop
    for i, (lab, p1, p2) in enumerate([] if nop else d['p']):
        sp = ps[i] if i < len(ps) and ps[i] else None
        rows.append(f'<tr><td>{esc(lab)}</td><td class="tot">{price(p1, p2)}</td>' + (f'<td class="tot sea">{price(sp[0], sp[1]) if sp else "—"}</td>' if sea else '') + '</tr>')
    rows = ''.join(rows)
    if nop:
        rows = ''.join(f'<tr><td>{esc(lab)}</td><td colspan="3" style="text-align:right">за запитом</td></tr>' for lab, _, _ in d['p'])
    wa = 'https://t.me/accentrua'   # WhatsApp прибрано (02.12): номер не зареєстрований у WhatsApp
    slug = SLUG.get(cat)
    crumbs = (f'<a href="/">Головна</a> / <a href="/catalog/">Каталог</a> / '
              + (f'<a href="/catalog/{slug}/">{esc(cat)}</a> / ' if slug else f'{esc(cat)} / ') + esc(a))
    kv = ''
    sel = ''
    if len(d.get('p') or []) > 1 and not nop:
        sel += '<div class="vsel" data-k="i"><b>Розмір</b><div>' + ''.join(f'<button type="button" data-v="{i}"{" class=on" if i == 0 else ""}>{esc(lab)}</button>' for i, (lab, _, _) in enumerate(d['p'])) + '</div></div>'
    if len(d.get('o') or []) > 1:
        sel += '<div class="vsel" data-k="c"><b>Колір / оздоблення</b><div>' + ''.join(f'<button type="button" data-v="{i}"{" class=on" if i == 0 else ""}>{esc(o)}</button>' for i, o in enumerate(d['o'][:12])) + '</div></div>'
    elif d.get('o'): kv += '<div class="kv"><b>Варіанти</b><ul>' + ''.join(f'<li>{esc(o)}</li>' for o in d['o'][:12]) + '</ul></div>'
    if sel:
        sel = ('<style>.vsel{margin:0 0 14px}.vsel b{display:block;font:600 12px Inter,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:#94723e;margin:0 0 8px}'
               '.vsel div{display:flex;flex-wrap:wrap;gap:8px}.vsel button{min-height:42px;padding:0 16px;border-radius:99px;border:1px solid #d9cfbf;background:#fff;color:#1d1a16;font:500 14px Inter,sans-serif;cursor:pointer}'
               '.vsel button.on{background:#1d1a16;border-color:#1d1a16;color:#EEE8DC}table.t tbody tr.sel td{background:#f3ead9}table.t tbody tr.sel td:first-child{font-weight:600}</style>'
               + sel +
               '<script>(function(){var A=' + json.dumps(a) + ',K="accFavQ";function g(){try{return JSON.parse(localStorage.getItem(K)||"{}")||{}}catch(e){return{}}}'
               'function sv(k,v){var q=g();q[A]=q[A]||{i:0,q:1};q[A][k]=v;try{localStorage.setItem(K,JSON.stringify(q))}catch(e){}}'
               'function hl(i){var r=document.querySelectorAll("table.t tbody tr");r.forEach(function(x,n){x.classList.toggle("sel",n===i)})}'
               'var q=g()[A]||{};document.querySelectorAll(".vsel").forEach(function(box){var k=box.dataset.k,cur=+(q[k]||0);'
               'box.querySelectorAll("button").forEach(function(b){b.classList.toggle("on",+b.dataset.v===cur);b.onclick=function(){box.querySelectorAll("button").forEach(function(x){x.classList.remove("on")});b.classList.add("on");sv(k,+b.dataset.v);if(k==="i")hl(+b.dataset.v)}});'
               'if(k==="i")hl(cur)})})()</script>')
    if d.get('m'): kv += f'<div class="kv"><b>Матеріали</b>{esc(", ".join(d["m"]))}</div>'
    if d.get('s'): kv += f'<div class="kv"><b>Стиль</b>{esc(", ".join(d["s"]))}</div>'
    if spv(d): kv += '<div class="kv"><b>Характеристики</b><table class="spt">' + ''.join(f'<tr><td>{esc(k)}</td><td>{esc(v)}</td></tr>' for k, v in spv(d)) + '</table></div>'
    relh = ''.join(f'<article class="c"><a href="/catalog/m/{esc(r["a"])}/"><img src="/catalog/img/{esc(r["a"])}.jpg?v={r.get("iv","")}" alt="{esc(r["n"])}" loading="lazy" width="400" height="400"></a>'
                   f'<div><span class="art">{esc(r["a"])}</span><h2><a href="/catalog/m/{esc(r["a"])}/" style="text-decoration:none">{esc(r["n"])}</a></h2>'
                   f'<p class="ds">{esc(r.get("d", ""))}</p><p>{duo(r)}</p></div></article>' for r in rel)
    desc = f'{n} ({a}) — {d.get("x") or d.get("d", "")}'[:240].rstrip('.') + f'. {'Ціна за запитом.' if nop else f'Ціна від {uah(lo)} з доставкою до Львова.'} Виготовлення під замовлення, доставка в Україну та Європу.'
    ld = {'@context': 'https://schema.org', '@type': 'Product', 'name': n, 'sku': a, 'description': desc,
          'image': f'{SITE}/catalog/img/{a}.jpg', 'brand': {'@type': 'Brand', 'name': 'Accenter'},  # category не даємо: Google чекає тут свою таксономію товарів
          **({} if nop else {'offers': {'@type': 'Offer', 'priceCurrency': 'UAH', 'price': uah_n(lo),  # Offer (не AggregateOffer): лише так товар може потрапити у вкладку «Покупки»
                     'availability': 'https://schema.org/PreOrder', 'url': f'{SITE}/catalog/m/{a}/'}})}
    _bl = [('Головна', SITE + '/'), ('Каталог', SITE + '/catalog/')] + ([(cat, f'{SITE}/catalog/{slug}/')] if slug else []) + [(n, f'{SITE}/catalog/m/{a}/')]
    bc = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': t, 'item': u} for i, (t, u) in enumerate(_bl)]}
    return f'''<!DOCTYPE html>
<html lang="uk">
<head>
{GTAG}<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(n)} {esc(a)} — {'ціна за запитом' if nop else f'ціна від {uah(lo)}'} | Accenter</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{SITE}/catalog/m/{a}/">
<meta property="og:title" content="{esc(n)} — Accenter"><meta property="og:image" content="{SITE}/catalog/img/{a}.jpg"><meta property="og:url" content="{SITE}/catalog/m/{a}/">
<link rel="icon" href="/assets/logo.jpg">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Lora:wght@400;500&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>{CSS}</style>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(bc, ensure_ascii=False)}</script>
</head>
<body>
<nav><div class="wrap"><a class="brand" href="/"><img src="/assets/logo.jpg" alt="">ACCENTER</a><a class="btn" href="/catalog/">Каталог</a></div></nav>
<main class="wrap">
 <p class="crumbs" style="margin-top:16px">{crumbs}</p>
 <div class="pp">
  <div class="ph">{gallery(d)}{buyer(d)}</div>
  <div class="pi">
   <span class="art">{esc(a)}</span>
   <h1>{esc(n)}</h1>
   {'<a href="#vidguk" style="display:inline-block;margin:0 0 12px;padding:6px 12px;border-radius:99px;background:#1d1a16;color:#EEE8DC;font:600 13px Inter,sans-serif;text-decoration:none">▶ Відео-відгук: модель уже в інтер’єрі</a>' if any(it.get('a') == a for r in RV for it in r.get('items', [])) else ''}
   {f'<p class="ds">{esc(d["d"])}</p>' if d.get('d') else ''}
   {f'<p style="margin:0 0 16px;line-height:1.6;color:#4a453e">{esc(d["x"])}</p>' if d.get('x') else ''}
   {sel}{'<p class="ptm" style="margin:0 0 10px;font-size:14px;line-height:1.5;color:#5c564d">Під замовлення: до 3 тижнів виготовлення й перевірка, потім дорога залізницею 30–40 днів або морем 2–2,5 місяця.</p>'.replace('до 3 тижнів', rug_term(d)) if sea and not nop else ''}<table class="t"><thead><tr><th>Розмір</th>{'<th colspan="3" style="text-align:right">Ціна</th>' if nop else ('<th>Залізницею</th><th>Морем</th>' if sea else '<th>Ціна з доставкою в Україну</th>')}</tr></thead><tbody>{rows}</tbody></table>
   {'<p class="sn">Вартість і термін виготовлення назве менеджер — напишіть нам, розрахуємо з доставкою.</p>' if nop else ''}
   {kv}
   <style>.cta{{gap:10px}}.cta .mfav{{background:var(--gold);color:#1d1a16;border:0;min-height:50px;padding:0 26px;border-radius:99px;font:600 15px Inter,sans-serif;cursor:pointer;flex:1 1 180px}}.cta .mfav.on{{background:#e9dcc4}}.ctc{{position:relative;flex:0 0 auto}}.ctb{{display:inline-flex;align-items:center;gap:8px;min-height:50px;padding:0 20px;border-radius:99px;border:1px solid var(--gold);background:transparent;color:#94723e;font:600 15px Inter,sans-serif;cursor:pointer;text-decoration:none}}.ctb svg{{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linejoin:round}}.ctm{{position:absolute;right:0;top:calc(100% + 8px);z-index:20;min-width:230px;background:#fff;border:1px solid #e6dccb;border-radius:14px;box-shadow:0 12px 30px rgba(0,0,0,.14);padding:6px;display:flex;flex-direction:column}}.ctm[hidden]{{display:none}}.ctm a{{display:block;padding:12px 14px;border-radius:10px;color:#1d1a16;text-decoration:none;font:500 15px Inter,sans-serif}}.ctm a:hover{{background:#f5efe4}}.ctm a small{{display:block;color:#8a8073;font-size:12.5px;margin-top:2px}}.cta2{{display:flex;gap:18px;margin:4px 0 0}}.cta2 button{{background:none;border:0;padding:6px 0;color:#94723e;font:500 14px Inter,sans-serif;text-decoration:underline;text-underline-offset:3px;cursor:pointer}}</style><div class="cta"><button class="mfav" data-a="{a}" type="button">+ У кошик</button><div class="ctc"><a class="ctb" href="tel:+380735058504"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.6 3.5h2.6l1.3 4-1.8 1.3a11 11 0 0 0 6.5 6.5l1.3-1.8 4 1.3v2.6a2 2 0 0 1-2.2 2A16.5 16.5 0 0 1 4.6 5.7a2 2 0 0 1 2-2.2z"/></svg>Подзвонити</a></div></div><div class="cta2"><button class="mpdf" type="button">Специфікація PDF</button><button class="msh" type="button" onclick="(function(){{var u=location.href.split('#')[0],t=document.title;if(navigator.share){{navigator.share({{title:t,url:u}}).catch(function(){{}})}}else{{navigator.clipboard&&navigator.clipboard.writeText(u);alert('Посилання скопійовано')}}}})()">Поділитися</button></div><div class="pdfc" hidden><span>Специфікація для клієнта або агенції:</span><button type="button" class="wp">З цінами</button><button type="button" class="np">Без цін</button><span style="flex-basis:100%">Відкриється друк — оберіть «Зберегти як PDF».</span></div><script>document.addEventListener('click',function(e){{var c=document.querySelector('.ctc');if(c&&!c.contains(e.target)){{var m=c.querySelector('.ctm');if(m&&!m.hidden){{m.hidden=true;c.querySelector('.ctb').setAttribute('aria-expanded','false')}}}}}})</script>{FJS}
   <style>.prt{{display:block;margin:14px 0 0;padding:14px 16px;border-radius:14px;background:#1d1a16;color:#EEE8DC;text-decoration:none}}.prt b{{display:block;font:500 17px Lora,serif;color:#C9A063;margin-bottom:4px}}.prt span{{display:block;font:400 13.5px/1.5 Inter,sans-serif;color:#cfc5b5}}.prt i{{display:inline-block;margin-top:8px;font:600 13.5px Inter,sans-serif;font-style:normal;color:#C9A063}}.prt:hover i{{text-decoration:underline}}</style><a class="prt" href="/designers/"><b>Дизайнерам і агенціям — партнерська програма</b><span>Партнерський прайс на цю модель, каталог без цін і бренду для ваших клієнтів, винагорода з кожного замовлення.</span><i>Стати партнером →</i></a><div id="mgr" data-a="{a}" hidden></div><script>try{{if(localStorage.getItem('accMgr')){{document.getElementById('mgr').hidden=false;var _m=document.createElement('script');_m.src='/assets/mgr.js?v=8';document.head.appendChild(_m)}}}}catch(e){{}}</script>
  </div>
 </div>
 {review_block(d)}
 {info_tabs(d)}
 {spec_block(d)}{PDFJS}
 {fab_block(d)}
 {real_block(d)}
 {video_block(d)}
 {LBJS}
 {decor_block(d)}
 {f'<section class="more"><h2>Схожі моделі</h2><div class="grid">{relh}</div></section>' if rel else ''}
 <div id="mfeed" data-c="{esc(cat)}" data-a="{esc(a)}"></div><script src="/assets/more.js?v=1" defer></script>
</main>
<footer><div class="wrap"><span>Accenter · дизайнерські та авторські меблі · <a href="tel:+380735058504" style="color:inherit;text-decoration:none">073 505 85 04</a></span>{SOC_HTML}</div></footer>
</body>
</html>
'''

if os.path.isdir('catalog/m'):
    shutil.rmtree('catalog/m')
for d in D:
    same = [x for x in D if x['c'] == d['c'] and x['a'] != d['a']]
    common = sorted(same, key=lambda x: (-len(set(x.get('s', [])) & set(d.get('s', []))), abs(MINP(x) - MINP(d))))[:4]
    os.makedirs(f'catalog/m/{d["a"]}', exist_ok=True)
    open(f'catalog/m/{d["a"]}/index.html', 'w', encoding='utf-8').write(page(d, common))

# знятим моделям — сторінка-перехід замість 404 (catalog/removed.json: {артикул: slug категорії})
# Миттєвий meta refresh (0 с) Google вважає постійним перенаправленням, тому без noindex.
def _stub(path, url, label):
    os.makedirs(path, exist_ok=True)
    open(f'{path}/index.html', 'w', encoding='utf-8').write(
        f'<!DOCTYPE html><html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<meta http-equiv="refresh" content="0;url={url}"><link rel="canonical" href="{SITE}{url}"><title>Сторінку перенесено — Accenter</title>'
        '<style>body{font:16px/1.6 Inter,system-ui,sans-serif;background:#f6f3ee;color:#1d1a16;display:flex;min-height:100vh;align-items:center;justify-content:center;margin:0;text-align:center;padding:24px}a{color:#9a7a3e;font-weight:600}</style></head>'
        f'<body><div><p style="font-size:13px;color:#8a8175">{label}</p><h1 style="font:400 26px Georgia,serif">Цієї сторінки вже немає</h1><p>Переходимо до актуальних моделей…</p><p><a href="{url}">Дивитися каталог →</a></p></div></body></html>')

_RM = json.load(open('catalog/removed.json', encoding='utf-8')) if os.path.exists('catalog/removed.json') else {}
_have = {d['a'] for d in D}
for _a, _slug in _RM.items():
    if _a in _have: continue
    _stub(f'catalog/m/{_a}', f'/catalog/{_slug}/' if _slug else '/catalog/', _a)

# інші зниклі адреси (напр. стиль × категорія, де не лишилось моделей): {"/шлях/": "/куди/"}
_RP = json.load(open('catalog/removed_paths.json', encoding='utf-8')) if os.path.exists('catalog/removed_paths.json') else {}
for _p, _u in _RP.items():
    if not os.path.exists('.' + _p + 'index.html'):
        _stub('.' + _p.rstrip('/'), _u, '')

# sitemap: доповнюємо сторінками моделей
sm = open(SM, encoding='utf-8').read()
sm = re.sub(r'\s*<url><loc>[^<]*/catalog/m/[^<]*</loc>.*?</url>', '', sm)
today = re.search(r'<lastmod>([^<]+)</lastmod>', sm).group(1)
add = ''.join(f'  <url><loc>{SITE}/catalog/m/{d["a"]}/</loc><lastmod>{today}</lastmod><priority>0.6</priority></url>\n' for d in D)
sm = sm.replace('</urlset>', add + '</urlset>')
open(SM, 'w', encoding='utf-8').write(sm)
print('pages', len(D))
