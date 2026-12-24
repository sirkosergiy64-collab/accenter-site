"""Оновлює catalog/rates.json: курс продажу USD та EUR з сайту львівського обмінника NAMOMENTI.
Якщо обмінник недоступний, цифри підозрілі або курс стрибнув більш ніж на MAX_JUMP — файл не змінюється
(на сайті лишається останній перевірений курс), а запуск падає: червоний запуск і є сигнал.
Справжній стрибок курсу підтверджують вручну: вписати новий курс у catalog/rates.json."""
import json, re, sys, time, urllib.request, html, datetime, zoneinfo

URL = 'https://lviv.namomente.ua/'
MAX_JUMP = 0.03

UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36',
      'Accept-Language': 'uk-UA,uk;q=0.9'}

def text(url):
    req = urllib.request.Request(url, headers=UA)
    raw = urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'ignore')
    raw = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', raw, flags=re.S)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', raw)))

def sell(t, cur):
    # таблиця «Курс валют у Львові»: Валюта | Купівля | Продаж
    m = re.search(r'Курс валют у Львові.{0,80}?Купівля Продаж.*?\b' + cur + r' ?/ ?UAH (\d{2}[.,]\d{1,4}) (\d{2}[.,]\d{1,4})\b', t)
    if not m:
        raise ValueError(f'{cur}: не знайдено курс продажу на сторінці обмінника')
    buy, sale = (float(x.replace(',', '.')) for x in m.groups())
    if not 0 <= sale - buy < buy * 0.05:
        raise ValueError(f'{cur}: купівля {buy} і продаж {sale} не схожі на правду')
    return round(sale, 2)

def check(old, usd, eur):
    if not (30 < usd < 90 and 30 < eur < 100 and eur > usd):
        raise ValueError(f'підозрілі значення: {usd} {eur}')
    for cur, new in (('USD', usd), ('EUR', eur)):
        if abs(new / old[cur] - 1) > MAX_JUMP:
            raise ValueError(f'{cur}: стрибок понад {MAX_JUMP:.0%}: було {old[cur]}, стало {new}')

def fetch():
    for n in range(3):
        try:
            return text(URL)
        except Exception:
            if n == 2: raise
            time.sleep(20)

def main():
    path = 'catalog/rates.json'
    old = json.load(open(path, encoding='utf-8'))
    try:
        t = fetch()
        usd, eur = sell(t, 'USD'), sell(t, 'EUR')
        check(old, usd, eur)
    except Exception as e:
        print(f'::error title=Курс валют не оновлено::{e}. На сайті лишається ${old["USD"]} / €{old["EUR"]} від {old["date"]} {old["time"]}.')
        sys.exit(1)
    now = datetime.datetime.now(zoneinfo.ZoneInfo('Europe/Kyiv'))
    new = {'date': now.strftime('%d.%m.%Y'), 'time': now.strftime('%H:%M'), 'USD': usd, 'EUR': eur,
           'src': 'обмінник у Львові, продаж'}
    if all(old.get(k) == new[k] for k in ('USD', 'EUR', 'date', 'src')):
        print('Без змін', usd, eur); return
    json.dump(new, open(path, 'w', encoding='utf-8'), ensure_ascii=False)
    print('Оновлено', new)

if __name__ == '__main__':
    main()
