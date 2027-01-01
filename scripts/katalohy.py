"""katalohy.py — кнопка «Подивитись каталог» на сторінках категорій: веде на PDF у Telegram-каналі @accentr_home.

Новий каталог = один рядок у scripts/katalohy.json, потім python3 scripts/katalohy.py:
  uk, ru — назва людською мовою, без назв фабрик;
  p      — номери дописів у каналі (частини одного каталогу по порядку);
  de     — сторінки /catalog/<slug>/; «slug:1,4» = показати там лише частини 1 і 4.
Один каталог на сторінці: кнопка веде прямо на допис. Кілька: розкриває короткий список.
Можна запускати скільки завгодно разів: блоки стоять між <!--KT--> і <!--/KT-->, ціни й решта сторінки не міняються.
Запускається сам у кінці seo.py. Натискання рахує наявний channel_click (scripts/gtag.html)."""
import html, json, os, re

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TG = 'https://t.me/accentr_home/'
T = {'uk': {'h': 'Не знайшли своє?', 'many': 'У каталогах моделей більше. Вони в PDF, у нашому Telegram-каналі.',
            'one': 'Є ще каталог «{}». Він у PDF, у нашому Telegram-каналі.', 'b': 'Подивитись каталог', 'cat': 'Каталог', 'open': 'Відкрити', 'part': 'Частина'},
     'ru': {'h': 'Не нашли своё?', 'many': 'В каталогах моделей больше. Они в PDF, в нашем Telegram-канале.',
            'one': 'Есть ещё каталог «{}». Он в PDF, в нашем Telegram-канале.', 'b': 'Посмотреть каталог', 'cat': 'Каталог', 'open': 'Открыть', 'part': 'Часть'}}
CSS = ('<style>.ktt{margin:12px 0 0;font-size:14px}.ktt a{display:inline-block;padding:6px 0;color:var(--gold)}'
       '.kt{scroll-margin-top:76px;padding-top:8px;padding-bottom:8px}.kt h2{font:400 28px Lora,serif;margin:16px 0 6px}.kt p{margin:0 0 14px;color:#4a453e}'
       '.kt summary,.kt .ktb{display:inline-flex;align-items:center;min-height:46px;padding:0 24px;border-radius:99px;background:var(--gold);color:#1d1a16;font:600 15px Inter,sans-serif;text-decoration:none;cursor:pointer;list-style:none}'
       '.kt summary::-webkit-details-marker{display:none}.kt ul{list-style:none;margin:14px 0 0;padding:0;max-width:760px}'
       '.kt li{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px 16px;padding:10px 0;border-bottom:1px solid var(--line)}.kt li span{flex:1 1 220px}'
       '.kt li div{display:flex;flex-wrap:wrap;gap:6px}.kt li a{display:inline-flex;align-items:center;justify-content:center;min-width:44px;min-height:44px;padding:0 14px;border:1px solid var(--line);border-radius:99px;background:#fff;text-decoration:none;font-size:14px}</style>')
esc = lambda s: html.escape(s, quote=True)
A = lambda n, cls, text, label='': f'<a{cls} href="{TG}{n}" target="_blank" rel="noopener"{label}>{esc(text)}</a>'


def load():
    """slug → [(каталог, [(номер частини, допис), …]), …] у порядку файла."""
    pages = {}
    for k in json.load(open('scripts/katalohy.json', encoding='utf-8')):
        for d in k['de']:
            slug, _, parts = d.partition(':')
            idx = [int(x) for x in parts.split(',')] if parts else range(1, len(k['p']) + 1)
            pages.setdefault(slug, []).append((k, [(i, k['p'][i - 1]) for i in idx]))
    return pages


def blocks(items, lang):
    """(рядок у шапку, блок під списком моделей)"""
    t = T[lang]
    if len(items) == 1 and len(items[0][1]) == 1:
        k, [(_, post)] = items[0]
        top = A(post, '', f'{t["cat"]}: {k[lang]}')
        body = f'<p>{esc(t["one"].format(k[lang]))}</p>{A(post, " class=ktb", t["b"])}'
    else:
        top = f'<a href="#katalohy" onclick="document.querySelector(\'.kt details\').open=true">{t["b"]}</a>'
        rows = ''
        for k, parts in items:
            if len(parts) == 1:
                btn = A(parts[0][1], '', t['open'], f' aria-label="{t["open"]}: {esc(k[lang])}"')
            else:
                btn = ''.join(A(p, '', f'{t["part"]} {i}' if n == 0 else str(i), f' aria-label="{esc(k[lang])}, {t["part"].lower()} {i}"') for n, (i, p) in enumerate(parts))
            rows += f'<li><span>{esc(k[lang])}</span><div>{btn}</div></li>'
        body = f'<p>{t["many"]}</p><details><summary>{t["b"]}</summary><ul>{rows}</ul></details>'
    return (f'<!--KT--><p class="ktt">{top}</p><!--/KT-->',
            f'<!--KT-->{CSS}<section class="wrap kt" id="katalohy"><h2>{t["h"]}</h2>{body}</section><!--/KT-->')


def main():
    pages, done, n = load(), [], 0
    for lang, root in (('uk', 'catalog/'), ('ru', 'ru/catalog/')):
        for dp, _, files in os.walk(root):
            if 'index.html' not in files or dp.startswith(('catalog/m/', 'catalog/img')): continue
            slug, f = os.path.relpath(dp, root), os.path.join(dp, 'index.html')
            s0 = open(f, encoding='utf-8').read()
            s = re.sub(r'<!--KT-->.*?<!--/KT-->', '', s0, flags=re.S)
            if slug in pages:
                top, body = blocks(pages[slug], lang)
                assert s.count('</div></header>\n<main') == 1 and s.count('</main>\n') == 1, f
                s = s.replace('</div></header>\n<main', top + '</div></header>\n<main').replace('</main>\n', '</main>\n' + body, 1)
                done.append(f)
            if s != s0: open(f, 'w', encoding='utf-8').write(s); n += 1
    print('katalohy:', len(done), 'сторінок з кнопкою, змінено', n, '| нема сторінки:', sorted(p for p in pages if f'catalog/{p}/index.html' not in done))


main()
