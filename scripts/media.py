"""Додає до моделей галереї, фото покупців і характеристики:
ops/gallery.json ({АРТ: {g, rp, vd, main}}; vd — кількість відео в assets/video/АРТ/N.mp4) і catalog/specs.json ({АРТ: [[назва, значення], ...]}) → поля g, rp, sp.
Викликається з merge_extra.py та cats/build_site.py, тож поля не губляться при перебудові каталогу."""
import json, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(p):
    p = f'{R}/{p}'
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}


MAS = re.compile(r'[Мм]асив(?:у|ом|і)?(?: дерева)?')   # «масив» на сайті не пишемо (Сергій не довіряє цим заявам фабрик)


def _clean(v):
    if isinstance(v, str):
        return MAS.sub(lambda m: 'Дерево' if m.group()[0] == 'М' else 'дерево', v)
    if isinstance(v, list): return [_clean(x) for x in v]
    return v


def text(d):
    """Розгорнутий опис моделі з характеристик (якщо фабричного опису x немає)."""
    sp = dict(d.get('sp') or [])
    parts = []
    st = ', '.join(x.lower() for x in d.get('s', [])[:2])
    parts.append(f"{d['n']}." + (f" Стиль: {st}." if st else ''))
    mat = [f'{k.lower()} — {sp[k]}' for k in ('Корпус', 'Стільниця', 'Облицювання') if sp.get(k)]
    if mat: parts.append(mat[0][0].upper() + '; '.join(mat)[1:] + '.')
    elif d.get('m'): parts.append('Матеріали: ' + ', '.join(d['m']) + '.')
    if sp.get('Покриття'): parts.append(f"Покриття: {sp['Покриття']}.")
    if sp.get('Фурнітура'): parts.append(f"Фурнітура з матеріалу «{sp['Фурнітура']}».")
    cnt = [f'{k.lower()} — {sp[k]}' for k in ('Шухляд', 'Дверцят') if sp.get(k)]
    if cnt: parts.append(cnt[0][0].upper() + ', '.join(cnt)[1:] + '.')
    sizes = [r[0] for r in d.get('p', []) if r and r[0] and 'уточн' not in r[0].lower()]
    if len(sizes) > 1:
        import re as _re
        if all(_re.search(r'\d', z) for z in sizes): parts.append(f"Є в {len(sizes)} розмірах: {', '.join(sizes[:8])}.")
        else: parts.append(f"Варіанти на вибір ({len(sizes)}): {', '.join(sizes[:8])}. Ціни — у таблиці.")
    elif sizes: parts.append(f"Розмір: {sizes[0]}.")
    if len(d.get('o', [])) > 1: parts.append(f"Варіантів кольору й оздоблення: {len(d['o'])}.")
    if sp.get('Вага брутто'): parts.append(f"Вага в упаковці {sp['Вага брутто']}" + (f", упаковка {sp['Упаковка']}." if sp.get('Упаковка') else '.'))
    parts.append('Перед відправкою з фабрики надсилаємо фото й відео саме вашого виробу для погодження.')
    return ' '.join(parts)


def apply(D):
    G, S = _load('ops/gallery.json'), _load('catalog/specs.json')
    for d in D:
        for k in ('n', 'd', 'o', 'm', 'x'):
            if k in d: d[k] = _clean(d[k])
        m = G.get(d['a'], {})
        if m.get('g', 0) >= 2: d['g'] = m['g']
        else: d.pop('g', None)                 # галерею прибрали або в ній лишилось одне фото
        if m.get('r2') and d.get('g'):
            d['gr'] = 1                         # галерея в R2 (webp 1400 px)
            if m.get('gi') and m['gi'] != list(range(1, d['g'] + 1)): d['gi'] = m['gi']
            else: d.pop('gi', None)
        else: d.pop('gr', None); d.pop('gi', None)
        if m.get('rp'): d['rp'] = m['rp']
        else: d.pop('rp', None)
        if m.get('vd'): d['vd'] = m['vd']
        else: d.pop('vd', None)
        if S.get(d['a']): d['sp'] = S[d['a']]
        if d.get('sp') and (not d.get('x') or d.get('xa')):
            d['x'], d['xa'] = text(d), 1       # xa — опис згенеровано автоматично (перезаписується)
    return D


if __name__ == '__main__':
    import glob
    for f in [f'{R}/catalog/data.json'] + sorted(glob.glob(f'{R}/catalog/pending*.json')):
        D = apply(json.load(open(f, encoding='utf-8')))
        json.dump(D, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(os.path.basename(f), sum(1 for d in D if d.get('g')), 'галерей,', sum(1 for d in D if d.get('rp')), 'з фото покупців,', sum(1 for d in D if d.get('sp')), 'з характеристиками')

# фото покупців (catalog/img/b/АРТ/N.jpg) → d['bp'] = кількість
try:
    _BP = json.load(open('ops/bp.json', encoding='utf-8'))
    _D = json.load(open('catalog/data.json', encoding='utf-8'))
    for _d in _D:
        if _BP.get(_d['a']): _d['bp'] = _BP[_d['a']]
        else: _d.pop('bp', None)
    json.dump(_D, open('catalog/data.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
except FileNotFoundError: pass
