"""Ціноутворення Accenter (Сергій, 29.11.2026).

Ціна на сайті = собівартість у Львові + маржа, де маржа = max(90% собівартості, $400),
але не нижча за попередню «фабрика × 3» (дорогі компактні речі не дешевшають).
Модель показується лише тоді, коли 90% її собівартості ≥ $350 — інакше заробіток замалий і її ховаємо.
Декор не показуємо зовсім.

Собівартість у Львові (сіре карго морем, під ключ):
  ціна фабрики + доставка по Китаю + обрешітка зі щитами + об'єм упаковки × ставка карго
  + страховка 1% + Нова пошта від складу карго до Львова.

На вході — ціна «фабрика × 3» у доларах (так її рахує конвеєр), тож ціна фабрики в доларах = ціна / 3.
Модуль нічого не пише про собівартість у публічні дані: лише нову ціну й позначку v2.
"""
import math, re

CARGO_M3 = 300      # $ за м³, сіре карго морем під ключ (змінити, коли буде реальна ставка)
CHINA = 45          # $ ≈ ¥300 доставка від фабрики до складу карго
CRATE_M3, CRATE_MIN = 35, 15   # $ обрешітка зі щитами
INSURANCE = 0.01    # від ціни фабрики
NP_LVIV = 20        # $ від складу карго до Львова
MARKUP, MIN_MARGIN, KEEP_MARGIN = 0.9, 400, 350
PAD = 10            # см на упаковку з кожного боку (разом)
HIDE_CATS = {'Декор'}

DEF = {'Консолі': [120, 35, 80], 'Журнальні столи': [100, 60, 45], 'Буфети': [160, 45, 85], 'Комоди': [100, 45, 100],
       'ТВ-тумби': [180, 40, 50], 'Обідні столи': [160, 90, 76], 'Приставні столики': [50, 50, 55],
       'Туалетні столики': [100, 45, 140], 'Шафи й вітрини': [100, 45, 200], 'Інше': [100, 50, 80]}


def dims(label, cat):
    df = DEF.get(cat, [100, 50, 80])
    n = [float(x.replace(',', '.')) for x in re.findall(r'\d+(?:[.,]\d+)?', label or '')]
    n = [x for x in n if 15 <= x <= 400]
    if 'Ø' in (label or '') and n: return [n[0], n[0], n[1] if len(n) > 1 else df[2]]
    if len(n) >= 3: return n[:3]
    if len(n) == 2: return [n[0], n[1], df[2]]
    if len(n) == 1: return [n[0], min(df[1], n[0]), df[2]]
    return df


def volume(label, cat):
    x = dims(label, cat)
    if cat == 'Обідні столи':  # стільниця й ноги їдуть розібраними: плаский ящик
        x = [x[0], x[1], 30]
    return (x[0] + PAD) * (x[1] + PAD) * (x[2] + PAD) / 1e6


def landed(price_x3, label, cat):
    f = price_x3 / 3
    v = volume(label, cat)
    return f + CHINA + max(CRATE_MIN, CRATE_M3 * v) + CARGO_M3 * v + INSURANCE * f + NP_LVIV


def retail(price_x3, label, cat):
    """Нова ціна або None, якщо на цьому розмірі не заробляємо мінімум."""
    if price_x3 is None: return None
    c = landed(price_x3, label, cat)
    if MARKUP * c < KEEP_MARGIN: return None
    return c + max(MARKUP * c, MIN_MARGIN)


def nice(v):
    if v is None: return None
    if v < 100: return int(math.ceil(v / 5) * 5)
    if v < 1000:
        h, r = divmod(int(math.ceil(v)), 100)
        for s in (0, 20, 50, 80):
            if r <= s: return h * 100 + s
        return (h + 1) * 100
    if v < 5000: return int(math.ceil(v / 50) * 50)
    return int(math.ceil(v / 100) * 100)


def apply(items):
    """Перераховує ціни на місці. Повертає (залишені, приховані артикули).
    Моделі з позначкою v2 вже перераховані — їх не чіпаємо. Моделі без жодної ціни («за запитом») лишаються."""
    keep, hid = [], []
    for x in items:
        if x.get('c') in HIDE_CATS: hid.append(x['a']); continue
        if x.get('v2'): keep.append(x); continue
        rows = x.get('p') or []
        if all(r[1] is None for r in rows):
            x['v2'] = 1; keep.append(x); continue
        new = []
        for lab, lo, hi in rows:
            a, b = retail(lo, lab, x['c']), retail(hi, lab, x['c'])
            if a is None: continue          # розмір, на якому не заробляємо — ховаємо
            if b is None: b = a
            a, b = max(a, lo), max(b, hi or lo)   # не дешевшаємо: якщо «×3» вже вище, лишаємо його
            new.append([lab, nice(a), nice(max(a, b))])
        if not new: hid.append(x['a']); continue
        x['p'] = new; x['v2'] = 1; keep.append(x)
    return keep, hid
