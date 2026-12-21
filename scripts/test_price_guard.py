"""Тест ACC-01: аномальна ціна-заглушка (як у DT-05016, 240×100) не проходить, нормальні розміри рахуються.
Запуск: python3 -m unittest scripts/test_price_guard.py -v"""
import glob, json, os, re, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import price_guard, pricing

# Умовні вхідні ціни (не фабричні): чотири нормальні розміри й заглушка на місці 240×100, як у DT-05016.
ROWS = [('160×80×75 см', 2000), ('180×80×75 см', 2250), ('200×100×75 см', 2500),
        ('220×100×75 см', 2800), ('240×100×75 см', 450_000_000)]


def raw(rows):
    return {'a': 'DT-05016', 'n': 'Обідній стіл Закінф', 'c': 'Обідні столи', 'p': [[lab, v, v] for lab, v in rows],
            'm': ['керамограніт', 'нержавіюча сталь'], 'd': 'стільниця з керамограніту'}


class PriceGuard(unittest.TestCase):
    def test_import_cuts_only_bad_variant(self):
        logs = []
        bad = raw(ROWS)
        good = raw(ROWS[:4])
        orig = price_guard.strip
        price_guard.strip = lambda items, src, log=None: orig(items, src, logs.append)
        try:
            kept, _ = pricing.apply([bad])
        finally:
            price_guard.strip = orig
        ref, _ = pricing.apply([good])
        self.assertEqual([r[0] for r in kept[0]['p']], [r for r, _ in ROWS[:4]])
        self.assertEqual(kept[0]['p'], ref[0]['p'])      # нормальні розміри — ті самі ціни
        self.assertEqual(kept[0]['ps'], ref[0]['ps'])
        self.assertEqual(len(logs), 1)
        for part in ('DT-05016', '240×100×75 см', 'pricing.apply'):
            self.assertIn(part, logs[0])

    def test_client_price_value_on_card(self):
        # число з клієнтського прайсу для 240×100 (¥2 000 000 600)
        x = {'a': 'DT-05016', 'p': [['220×100×75 см', 4000, 4000], ['240×100×75 см', 2_000_000_600, 2_000_000_600],
                                    ['160×80×75 см', 2850, 2850]], 'ps': [[3450, 3450], [1_700_000_000, 1_700_000_000], [2500, 2500]]}
        msgs = price_guard.strip([x], 'test', lambda m: None)
        self.assertEqual(x['p'], [['220×100×75 см', 4000, 4000], ['160×80×75 см', 2850, 2850]])
        self.assertEqual(x['ps'], [[3450, 3450], [2500, 2500]])
        self.assertEqual(len(msgs), 1)

    def test_sibling_ratio(self):
        x = {'a': 'T-1', 'p': [['a', 1000, 1000], ['b', 1100, 1100], ['c', 1200, 1200], ['d', 99_000, 99_000]]}
        price_guard.strip([x], 'test', lambda m: None)
        self.assertEqual([r[0] for r in x['p']], ['a', 'b', 'c'])

    def test_only_bad_price_becomes_on_request(self):
        x = {'a': 'T-2', 'p': [['стандарт', 999_999_999, 999_999_999]], 'ps': [[1, 1]]}
        price_guard.strip([x], 'test', lambda m: None)
        self.assertEqual(x['p'], [['стандарт', None, None]])
        self.assertNotIn('ps', x)

    def test_current_catalog_has_no_false_positives(self):
        self.assertEqual(price_guard.main([]), 0)

    def test_cli_fails_on_anomaly(self):
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, 'x.json')
            with open(f, 'w') as fh:
                json.dump([{'a': 'DT-05016', 'p': [['240×100×75 см', 2_000_000_600, 2_000_000_600]]}], fh)
            r = subprocess.run([sys.executable, os.path.join(HERE, 'price_guard.py'), f], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn('DT-05016 · 240×100×75 см', r.stdout)


# ---- Каталог, кошик, пошук на головній (браузер) і згенеровані сторінки: дані з pending*.json теж ----
# Тестова модель з аномальним варіантом у pending; ціни — умовні, не фабричні.
PEND = {'a': 'DT-90002', 'n': 'Обідній стіл Тест', 'c': 'Обідні столи', 'mt': ['Дерево'], 'm': ['дерево'], 'd': 'тест',
        's': ['Мінімалізм'], 'st': ['Сучасний'], 'v2': 1,
        'p': [['160×80×75 см', 2850, 2850], ['240×100×75 см', 450_000_000, 450_000_000], ['220×100×75 см', 4000, 4000]],
        'ps': [[2500, 2500], [400_000_000, 400_000_000], [3450, 3450]]}
CLEAN_P = [['160×80×75 см', 2850, 2850], ['220×100×75 см', 4000, 4000]]
CLEAN_PS = [[2500, 2500], [3450, 3450]]
NORMAL = {'a': 'DT-90001', 'n': 'Обідній стіл Норма', 'c': 'Обідні столи', 'mt': ['Дерево'], 'm': ['дерево'], 'd': 'тест',
          's': ['Мінімалізм'], 'st': ['Сучасний'], 'v2': 1, 'p': [['160×80 см', 2700, 2700]], 'ps': [[2400, 2400]]}


def js_guard(items):
    """Проганяє assets/price-guard.js (той самий файл, що підключено в каталозі й на головній) у Node."""
    code = ("const g=require(process.argv[1]);let s='';process.stdin.on('data',c=>s+=c)"
            ".on('end',()=>process.stdout.write(JSON.stringify(g(JSON.parse(s)))))")
    r = subprocess.run(['node', '-e', code, os.path.join(ROOT, 'assets', 'price-guard.js')],
                       input=json.dumps(items), capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def flat(s):
    return re.sub(r'[\s\u00a0\u202f,.]', '', s)


@unittest.skipUnless(shutil.which('node'), 'потрібен Node.js')
class BrowserGuard(unittest.TestCase):
    def test_catalog_cart_drop_anomaly_from_pending(self):
        out = js_guard([NORMAL, PEND])                    # як у каталозі: data.json + pending12.json
        self.assertEqual(out[0], NORMAL)                  # інша модель без змін
        self.assertEqual(out[1]['p'], CLEAN_P)            # нормальні розміри й ціни без змін
        self.assertEqual(out[1]['ps'], CLEAN_PS)
        self.assertNotIn('450000000', json.dumps({k: v for k, v in out[1].items() if k != '_pl'}))

    def test_js_and_python_agree(self):
        py = json.loads(json.dumps([NORMAL, PEND]))
        price_guard.strip(py, 'test', lambda m: None, keep_labels=True)
        self.assertEqual(js_guard([NORMAL, PEND]), py)

    def test_js_no_false_positives_on_live_data(self):
        items = json.loads(read(os.path.join(ROOT, 'catalog', 'data.json')))
        for f in sorted(glob.glob(os.path.join(ROOT, 'catalog', 'pending*.json'))):
            items += json.loads(read(f))
        self.assertEqual(js_guard(items), items)

    def test_pages_pass_data_and_pending_through_guard(self):
        # catalog/index.html — каталог і кошик (?fav: кошик рендерить ціни з тих самих даних); index.html — пошук на головній
        for page, fetch_pending in (('catalog/index.html', "fetch('pending12.json'"), ('index.html', "'/catalog/pending12.json'")):
            s = read(os.path.join(ROOT, page))
            i = s.index(fetch_pending)
            tag = s.find('<script src="/assets/price-guard.js')
            self.assertTrue(0 <= tag < i, page)
            self.assertIn('accGuard', s[i:i + 300], page)


class GeneratedPages(unittest.TestCase):
    def test_card_and_category_pages_from_pending(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(HERE, os.path.join(d, 'scripts'))
            os.makedirs(os.path.join(d, 'catalog'))
            for name, body in (('catalog/data.json', [NORMAL]), ('catalog/pending99.json', [PEND])):
                with open(os.path.join(d, name), 'w', encoding='utf-8') as f:
                    json.dump(body, f, ensure_ascii=False)
            with open(os.path.join(d, 'sitemap.xml'), 'w') as f:
                f.write('<?xml version="1.0"?><urlset></urlset>')
            for s in ('seo.py', 'products.py'):
                r = subprocess.run([sys.executable, os.path.join('scripts', s)], cwd=d, capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr[-800:])
                self.assertIn('DT-90002 · 240×100×75 см', r.stdout)
            raw_card = read(os.path.join(d, 'catalog', 'm', 'DT-90002', 'index.html'))
            card = flat(raw_card)
            cat = flat(read(os.path.join(d, 'catalog', 'obidni-stoly', 'index.html')))
        for big in ('450000000', '400000000'):
            self.assertNotIn(big, card)
            self.assertNotIn(big, cat)
        for ok in ('$2850', '$4000', '$2500', '$3450'):   # нормальні розміри на картці з тими самими цінами
            self.assertIn(ok, card)
        if shutil.which('node'):                         # картка теж пам'ятає розмір за назвою
            m = re.search(r'L=(\[.*?\]),P=(\[.*?\]|null);(function vi\(s\)\{.*?return l==null\?-1:L\.indexOf\(l\)\})', raw_card)
            self.assertTrue(m, 'немає vi() на картці')
            code = 'const L=%s,P=%s;%s;process.stdout.write(JSON.stringify([vi({i:1}),vi({i:2}),vi({l:"220×100×75 см"}),vi({i:0})]))' % m.groups()
            r = subprocess.run(['node', '-e', code], capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(r.stdout), [-1, 1, 1, 0])
            self.assertIn('sv("l",L[', raw_card)


# ---- Кошик зі збереженим вибором: розмір, прибраний заслоном, не підміняється сусіднім ----
FIVE = {'a': 'DT-90003', 'n': 'Стіл', 'c': 'Обідні столи',
        'p': [['160×80×75 см', 2850, 2850], ['180×80×75 см', 3100, 3100], ['200×100×75 см', 3650, 3650],
              ['220×100×75 см', 4000, 4000], ['240×100×75 см', 450_000_000, 450_000_000]],
        'ps': [[2500, 2500], [2700, 2700], [3150, 3150], [3450, 3450], [400_000_000, 400_000_000]]}


def cart_lines(items, saved):
    """Справжній код кошика з catalog/index.html (fvx, fvu, favLine) у Node: дані проходять заслін, потім кошик
    рахує рядок для кожної моделі зі збереженим вибором saved = {артикул: {i, l}}."""
    page = read(os.path.join(ROOT, 'catalog', 'index.html'))
    i = page.index('const fvx='); j = page.index('function favPanel(')
    code = ("const g=require(process.argv[1]);globalThis.window=globalThis;window.accVariant=g.accVariant;"
            "let s='';process.stdin.on('data',c=>s+=c).on('end',()=>{const {items,saved}=JSON.parse(s);"
            "const FQ=saved,fq=a=>FQ[a]||(FQ[a]={i:0,q:1});let DM='r';const esc=x=>x;" + page[i:j] +
            "g(items);process.stdout.write(JSON.stringify(items.map(d=>{const L=favLine(d);return{lab:L.r[0],lo:L.lo,ix:fvx(d)}})))})")
    r = subprocess.run(['node', '-e', code, os.path.join(ROOT, 'assets', 'price-guard.js')],
                       input=json.dumps({'items': items, 'saved': saved}), capture_output=True, text=True)
    if r.returncode:
        raise AssertionError(r.stderr[-1500:])
    return json.loads(r.stdout)


@unittest.skipUnless(shutil.which('node'), 'потрібен Node.js')
class CartSavedChoice(unittest.TestCase):
    def test_saved_cut_size_is_unavailable_not_220(self):
        # старий запис кошика: лише номер 4 (240×100) у початковому порядку
        [L] = cart_lines([FIVE], {'DT-90003': {'i': 4, 'q': 1}})
        self.assertEqual(L['ix'], -1)
        self.assertIsNone(L['lo'])                       # ціни немає, у суму не йде
        self.assertTrue(L['lab'].startswith('240×100×75 см'))
        self.assertIn('недоступний', L['lab'])

    def test_neighbour_choices_keep_their_prices(self):
        for saved, lab, price in (({'i': 3}, '220×100×75 см', 4000), ({'i': 0}, '160×80×75 см', 2850),
                                  ({'i': 9, 'l': '200×100×75 см'}, '200×100×75 см', 3650)):
            [L] = cart_lines([FIVE], {'DT-90003': dict(saved, q=1)})
            self.assertEqual((L['lab'], L['lo']), (lab, price), saved)

    def test_cut_in_the_middle_does_not_shift(self):
        mid = {'a': 'DT-90004', 'n': 'Стіл', 'c': 'Обідні столи',
               'p': [['160×80×75 см', 2850, 2850], ['240×100×75 см', 450_000_000, 450_000_000], ['220×100×75 см', 4000, 4000]]}
        a, b, c = (cart_lines([json.loads(json.dumps(mid))], {'DT-90004': s})[0] for s in ({'i': 1}, {'i': 2}, {'l': '220×100×75 см'}))
        self.assertEqual(a['ix'], -1)                    # був вибраний 240 → недоступний
        self.assertEqual((b['lab'], b['lo']), ('220×100×75 см', 4000))
        self.assertEqual((c['lab'], c['lo']), ('220×100×75 см', 4000))

    def test_model_without_cuts_behaves_as_before(self):
        [L] = cart_lines([NORMAL], {'DT-90001': {'i': 0, 'q': 1}})
        self.assertEqual((L['lab'], L['lo']), ('160×80 см', 2700))

    def test_cart_select_saves_size_name(self):
        page = read(os.path.join(ROOT, 'catalog', 'index.html'))
        h = page[page.index("e.target.closest('.fvs')"):][:300]
        self.assertIn('q.l=', h)


if __name__ == '__main__':
    unittest.main()
