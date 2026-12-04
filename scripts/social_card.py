"""Картинка 1080×1350 для експертного поста (Instagram / Threads / Telegram).

python3 scripts/social_card.py --slug fabryky-2 --title "ФАБРИКА В КИТАЇ" --accent "робить щось одне." \
    --sub "Короткий підзаголовок" --arts SF-01012,SB-02004,CT-01006 \
    --labels "Дивани|у фабрики диванів;Корпусні меблі|у фабрики корпусних меблів;Журнальні столи|у фабрики столів"

1–3 артикули з каталогу (беремо catalog/img/g/ART/1.jpg, інакше catalog/img/ART.jpg).
Файл: social/<slug>.jpg. Після git push доступний як
https://raw.githubusercontent.com/sirkosergiy64-collab/accenter-site/main/social/<slug>.jpg
"""
import argparse, json, os
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = '/usr/share/fonts/opentype/inter/Inter-%s.otf'
W, H = 1080, 1350
BG, GOLD, CREAM, GREY = (29, 26, 22), (201, 160, 99), (245, 239, 228), (200, 192, 180)


def font(w, s):
    try:
        return ImageFont.truetype(F % w, s)
    except OSError:
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)


def wrap(d, text, f, maxw):
    lines, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f) <= maxw:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def photo(a):
    G = json.load(open(os.path.join(ROOT, 'ops/gallery.json')))
    p = os.path.join(ROOT, f'catalog/img/g/{a}/1.jpg') if a in G else os.path.join(ROOT, f'catalog/img/{a}.jpg')
    return Image.open(p).convert('RGB')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--slug', required=True)
    ap.add_argument('--title', required=True)
    ap.add_argument('--accent', default='')
    ap.add_argument('--sub', default='')
    ap.add_argument('--arts', required=True)
    ap.add_argument('--labels', default='')
    a = ap.parse_args()
    arts = [x.strip() for x in a.arts.split(',') if x.strip()][:3]
    labels = [l.split('|') for l in a.labels.split(';')] if a.labels else []
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    B, M, S = font('Bold', 62), font('SemiBold', 34), font('Medium', 28)
    y = 60
    for ln in wrap(d, a.title, B, W - 120):
        d.text((60, y), ln, font=B, fill=CREAM); y += 75
    for ln in wrap(d, a.accent, B, W - 120) if a.accent else []:
        d.text((60, y), ln, font=B, fill=GOLD); y += 75
    y += 10
    for ln in wrap(d, a.sub, S, W - 120) if a.sub else []:
        d.text((60, y), ln, font=S, fill=GREY); y += 38
    y += 25
    n = len(arts); gap = 16; W2 = W - 120
    h = (H - y - 90 - gap * (n - 1)) // n
    for i, art in enumerate(arts):
        ph = ImageOps.fit(photo(art), (W2, h), centering=(.5, .55))
        mask = Image.new('L', (W2, h), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, W2, h), 28, fill=255)
        im.paste(ph, (60, y), mask)
        if i < len(labels) and labels[i][0]:
            ov = Image.new('RGBA', (W2, h), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
            for k in range(140):
                od.line((0, h - k, W2, h - k), fill=(0, 0, 0, int(185 * (1 - k / 140))))
            im.paste(ov, (60, y), ov)
            d.text((90, y + h - 92), labels[i][0], font=M, fill=CREAM)
            if len(labels[i]) > 1:
                d.text((90, y + h - 50), labels[i][1], font=S, fill=GOLD)
        y += h + gap
    d.text((60, H - 70), 'accenter.agency', font=M, fill=GOLD)
    os.makedirs(os.path.join(ROOT, 'social'), exist_ok=True)
    out = os.path.join(ROOT, 'social', a.slug + '.jpg')
    im.save(out, quality=90)
    print(out)


if __name__ == '__main__':
    main()
