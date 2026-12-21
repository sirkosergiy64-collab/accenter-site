"""Тест ACC-01: аномальна ціна-заглушка (як у DT-05016, 240×100) не проходить, нормальні розміри рахуються.
Запуск: python3 -m unittest scripts/test_price_guard.py -v"""
import copy, json, os, subprocess, sys, tempfile, unittest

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
            json.dump([{'a': 'DT-05016', 'p': [['240×100×75 см', 2_000_000_600, 2_000_000_600]]}], open(f, 'w'))
            r = subprocess.run([sys.executable, os.path.join(HERE, 'price_guard.py'), f], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn('DT-05016 · 240×100×75 см', r.stdout)


if __name__ == '__main__':
    unittest.main()
