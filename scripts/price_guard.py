"""Заслін від аномальних цін (ACC-01, 21.12.2026).

Ціна-заглушка з 1688 (напр. ¥1 000 000 000 «ціну уточнюйте») не має потрапити на сайт.
Варіант вважаємо аномальним, якщо його ціна:
  • не додатне число, або
  • більша за CAP ($100 000; найдорожча реальна модель на сайті ~$22 000), або
  • більша за SIBLING_X (10) медіан інших варіантів тієї самої моделі.
Такий варіант прибираємо з цін (p і відповідний рядок ps), нічого не підставляємо;
інші варіанти моделі лишаються як є. Якщо нормальних цін не лишилось — модель «за запитом». Повідомлення називає артикул, варіант, ціну й джерело.

CLI: python3 scripts/price_guard.py [файл.json ...] — перевіряє catalog/data.json, catalog/prices.json,
catalog/pending*.json і catalog/extra/*.json (або вказані файли), друкує аномалії й завершується з кодом 1, якщо вони є."""
import glob, json, os, statistics, sys

CAP = 100_000
SIBLING_X = 10


def _bad(v):
    return not isinstance(v, (int, float)) or isinstance(v, bool) or v <= 0 or v != v


def problems(item, source):
    """Список аномалій однієї моделі: [(індекс варіанта, повідомлення)]."""
    rows = item.get('p') or []
    out = []
    vals = [[v for v in r[1:3] if v is not None] for r in rows]
    for i, (r, vs) in enumerate(zip(rows, vals)):
        if not vs:
            continue                                   # «за запитом» — не аномалія
        why = None
        if any(_bad(v) for v in vs):
            why = 'не додатне число'
        elif max(vs) > CAP:
            why = f'понад ${CAP:,}'.replace(',', ' ')
        else:
            others = [min(o) for j, o in enumerate(vals) if j != i and o and not any(_bad(v) for v in o) and max(o) <= CAP]
            if len(others) >= 2 and max(vs) > SIBLING_X * statistics.median(others):
                why = f'у {SIBLING_X}+ разів дорожче за інші розміри'
        ps = (item.get('ps') or [])
        if why is None and i < len(ps) and ps[i]:
            svs = [v for v in ps[i] if v is not None]
            if any(_bad(v) for v in svs) or (svs and max(svs) > CAP):
                why = 'аномальна ціна морем'
        if why:
            out.append((i, f'ЦІНА ВІДСІЧЕНА: {item.get("a")} · {r[0]} · {r[1]}–{r[2]} · джерело: {source} · {why}'))
    return out


def strip(items, source, log=print, keep_labels=False):
    """Прибирає аномальні варіанти на місці. Повертає список повідомлень.
    keep_labels=True: у модель пишеться _pl — початковий порядок розмірів, щоб старий вибір у кошику
    (лише номер розміру) не підмінився сусіднім розміром. Лише для генерації сторінок, не для data.json."""
    msgs = []
    for x in items:
        bad = problems(x, source)
        if not bad:
            continue
        drop = {i for i, _ in bad}
        if keep_labels:
            x['_pl'] = [r[0] for r in x['p']]
        left = [r for i, r in enumerate(x['p']) if i not in drop]
        if any(v is not None for r in left for v in r[1:3]):
            x['p'] = left
            if x.get('ps'):
                x['ps'] = [r for i, r in enumerate(x['ps']) if i not in drop]
        else:                                          # жодної нормальної ціни — уся модель «за запитом»
            x['p'] = [[r[0], None, None] for r in x['p']]
            x.pop('ps', None)
        for _, m in bad:
            log(m)
            msgs.append(m)
    return msgs


def _items(path):
    with open(path, encoding='utf-8') as f:
        d = json.load(f)
    if isinstance(d, dict):                            # prices.json: {артикул: {p, ps}}
        return [dict(v, a=k) for k, v in d.items() if isinstance(v, dict)]
    return d


def main(paths):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if not paths:
        paths = ([f'{root}/catalog/data.json', f'{root}/catalog/prices.json'] + sorted(glob.glob(f'{root}/catalog/pending*.json'))
                 + sorted(glob.glob(f'{root}/catalog/extra/*.json')))
    found = []
    for p in paths:
        if os.path.exists(p):
            for x in _items(p):
                found += [m for _, m in problems(x, os.path.relpath(p, root))]
    for m in found:
        print(m)
    print('аномальних цін:', len(found))
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
