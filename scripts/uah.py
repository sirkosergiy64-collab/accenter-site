"""Гривні для заголовків, описів і розмітки: той самий курс і те саме округлення, що й assets/cur.js
(ціна $ × курс з catalog/rates.json, округлено до 10 грн). Значення фіксуються на момент генерації сторінок."""
import json, math
import os
RATE = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'catalog', 'rates.json'), encoding='utf-8'))['USD']
def uah_n(usd): return int(math.floor(usd * RATE / 10 + 0.5) * 10)
def uah(usd): return f'{uah_n(usd):,}'.replace(',', ' ') + ' грн'
