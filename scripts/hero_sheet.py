"""Аркуш для перевірки відбору фото заставки (лише для прев'ю): зверху — що піде на головну, знизу — відсіяні з причиною."""
import json, os
from PIL import Image, ImageDraw, ImageFont
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
J = json.load(open('assets/hero/new.json')); QC = json.load(open('ops/hero_qc.json'))
F = ImageFont.load_default(size=20)
tiles = []
for x in J['items']:
    tiles.append((x['h'].split('?')[0].lstrip('/'), f"ТАК {x['a']} {x['c']}", (40, 120, 60)))
for a, r in list(QC.items())[:400]:
    if r.get('ok'): continue
    if len([t for t in tiles if t[2][0] == 150]) >= 16: break
    tiles.append((f'catalog/img/{a}.jpg', f"НІ {a}: {(r.get('why') or ['?'])[0].split(': ',1)[-1]}", (150, 40, 40)))
W, H, C = 400, 330, 4
sheet = Image.new('RGB', (W * C, H * ((len(tiles) + C - 1) // C)), (245, 242, 236))
d = ImageDraw.Draw(sheet)
for k, (f, t, col) in enumerate(tiles):
    x, y = (k % C) * W, (k // C) * H
    try:
        im = Image.open(f).convert('RGB'); im.thumbnail((W - 10, H - 40)); sheet.paste(im, (x + 5, y + 5))
        t += f' {Image.open(f).width}px'
    except Exception as e:
        t += ' (немає файлу)'
    d.rectangle((x + 5, y + H - 34, x + W - 5, y + H - 4), fill=col); d.text((x + 10, y + H - 31), t[:38], font=F, fill='white')
sheet.save('ops/hero_sheet.jpg', quality=80); print('sheet', len(tiles))
