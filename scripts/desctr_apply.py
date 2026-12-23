"""desctr_apply.py — перенести перевірені фото опису (ops/raw/desctr/АРТ/NN.jpg) у картки.
Галерея в R2 (gr): нові фото — у catalog/img/g/АРТ/<n>.jpg, у gi додаємо «L<n>» (n від 11 або після наявних файлів).
Галерея в репо: дописуємо файли g+1, g+2… і збільшуємо g. Пише ops/gallery.json (indent 0) і catalog/data.json.
Тимчасову теку АРТ прибирає. Запуск: python scripts/desctr_apply.py [АРТ ...] (без аргументів — усі готові)."""
import json, os, sys, glob, shutil
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(R)
SRC = 'ops/raw/desctr'
G = json.load(open('ops/gallery.json', encoding='utf-8'))
D = json.load(open('catalog/data.json', encoding='utf-8')); DD = {d['a']: d for d in D}
arts = sys.argv[1:] or sorted(os.path.basename(p) for p in glob.glob(f'{SRC}/*') if os.path.isdir(p))
tot = 0
for a in arts:
    fs = sorted(glob.glob(f'{SRC}/{a}/[0-9][0-9].jpg'))
    d = DD.get(a)
    if not d: continue
    if fs:
        os.makedirs(f'catalog/img/g/{a}', exist_ok=True)
        m = G.setdefault(a, {}); g = m.get('g') or d.get('g') or 0
        have = [int(os.path.basename(x)[:-4]) for x in glob.glob(f'catalog/img/g/{a}/*.jpg') if os.path.basename(x)[:-4].isdigit()]
        if m.get('r2'):
            gi = m.get('gi') or list(range(1, g + 1)); n = max([10] + have)
            for f in fs:
                n += 1; shutil.copy(f, f'catalog/img/g/{a}/{n}.jpg'); gi.append(f'L{n}')
            m['gi'] = gi; m['g'] = len(gi)
        else:
            if g < 1:                                       # галереї не було — першим лишаємо головне фото картки
                shutil.copy(f'catalog/img/{a}.jpg', f'catalog/img/g/{a}/1.jpg'); g = 1
            for f in fs:
                g += 1; shutil.copy(f, f'catalog/img/g/{a}/{g}.jpg')
            m['g'] = g
            if 'main' not in m: m['main'] = 1
        d['g'] = m['g']
        if m.get('r2'): d['gr'] = 1; d['gi'] = m['gi']
        tot += len(fs); print(a, '+', len(fs), '→', m['g'])
    shutil.rmtree(f'{SRC}/{a}')
json.dump(G, open('ops/gallery.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
json.dump(D, open('catalog/data.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('усього фото', tot)
