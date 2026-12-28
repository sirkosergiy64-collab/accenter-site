#!/usr/bin/env python3
"""catalog/legacy.json: що означали номери розмірів і кольорів у старих кошиках (accFavQ, до 28.12.2026).
Старий кошик пам'ятав номер у списку, а список міг змінитися. Проходимо всі версії catalog/data.json від появи кошика (02.12.2026)
і лишаємо назву лише тоді, коли номер весь цей час означав одне й те саме й така назва є зараз. Інакше порожньо: людина обирає сама.
Моделі, де розмір і колір завжди були одні, у файл не йдуть. Запуск з повною історією: python3 scripts/legacy_variants.py
Запустити востаннє перед самою викладкою нового кошика; після неї файл заморожено, старі номери більше не з'являються."""
import json, os, subprocess
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
git = lambda *a: subprocess.run(['git', '-C', R, *a], capture_output=True, check=True).stdout
SINCE = '2026-12-02T07:00:00+02:00'
# самі написи виправлено, розмір той самий (28.12.2026)
SAME = {('SB-02024', '150×46 см'): '150×46,5×85 см', ('TV-02011', '180×40 см'): '180×40×50 см', ('CN-02004', '100×40 см'): '100×40×90 см',
        ('CH-02014', '80×40 см'): '80×40×80 см', ('SB-02007', '100×10×85 см'): '100×40×85 см'}
now = {m['a']: m for m in json.load(open(R + '/catalog/data.json', encoding='utf-8'))}
seen = {'p': {}, 'o': {}}
log = lambda *x: git('log', '--format=%H', *x, 'HEAD', '--', 'catalog/data.json').decode().split()
for h in log('--since=' + SINCE) + log('-1', '--until=' + SINCE):
    try: D = json.loads(git('show', h + ':catalog/data.json'))
    except Exception: continue
    for m in D:
        if m['a'] in now:
            seen['p'].setdefault(m['a'], set()).add(tuple(SAME.get((m['a'], r[0]), r[0]) for r in m.get('p') or []))
            seen['o'].setdefault(m['a'], set()).add(tuple(m.get('o') or []))
out, lost = {'p': {}, 'o': {}}, 0
for k in 'po':
    for a, vs in sorted(seen[k].items()):
        cur = [r[0] for r in now[a]['p']] if k == 'p' else (now[a].get('o') or [])
        vs = [v for v in vs if v]; n = max(map(len, vs), default=0)
        if n < 2 and len(cur) < 2: continue
        row = [v.pop() if len(v) == 1 and list(v)[0] in cur else '' for v in ({x[i] for x in vs if i < len(x)} for i in range(n))]
        lost += '' in row; out[k][a] = row
json.dump(out, open(R + '/catalog/legacy.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('моделей із розмірами', len(out['p']), 'з кольорами', len(out['o']), '| де бодай один номер невідомий', lost)
