"""Isolated Telegram catalogue tests; run from repository root.

python3 -m unittest discover -s scripts -p test_telegram_catalogs.py -v
No publication, network request or generated-file write.
"""
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from telegram_catalogs import catalogue_url, catalogue_links, load_registry, telegram_catalog_block

# Synthetic URL fixtures: these post IDs are not production registry entries.
A = 'https://t.me/accentr_home/123456789'
B = 'https://t.me/accentr_home/987654321'
CHECKED = '2026-12-31T06:00:00+00:00'


def verified(url):
    return {'url': url, 'verified': True, 'verified_at': CHECKED}


class TelegramCatalogueTests(unittest.TestCase):
    def setUp(self):
        self.model = {'a': 'TEST-01', 'c': 'Килими'}
        self.registry = {'products': {}, 'categories': {'Килими': verified(A)}}

    def test_verified_category_fallback(self):
        self.assertEqual(catalogue_url(self.model, self.registry), A)

    def test_verified_sku_precedence(self):
        self.registry['products']['TEST-01'] = verified(B)
        self.assertEqual(catalogue_url(self.model, self.registry), B)

    def test_explicit_suppression_and_invalid_override(self):
        for bad in (None, {}, {'url': B}, verified('https://t.me/accentr_home')):
            with self.subTest(bad=bad):
                self.registry['products']['TEST-01'] = bad
                self.assertIsNone(catalogue_url(self.model, self.registry))

    def test_multiple_catalogues_and_deduplication(self):
        c = 'https://t.me/accentr_home/777777'
        self.registry['products']['TEST-01'] = [
            {'public_title': 'Модельний каталог', **verified(B)}, verified(B)
        ]
        self.registry['categories']['Килими'] = [
            verified(A), verified(B), {'url': c, 'verified': False},
            {'public_title': 'Килими ручної роботи', **verified(c)}
        ]
        self.assertEqual([url for url, _ in catalogue_links(self.model, self.registry)],
                         [B, A, c])
        block = telegram_catalog_block(self.model, self.registry)
        self.assertEqual(block.count('href='), 3)
        self.assertLess(block.index(B), block.index(A))
        self.assertIn('Інші каталоги цієї категорії (2)', block)
        self.assertIn('Килими ручної роботи', block)

    def test_private_metadata_not_rendered(self):
        self.registry['categories']['Килими'] = [{'public_title': 'WeChat @private',
            'supplier': 'Never render supplier', 'internal_sku': 'Never render SKU', **verified(A)}]
        block = telegram_catalog_block(self.model, self.registry)
        self.assertNotIn('WeChat', block)
        self.assertNotIn('private', block)
        self.assertNotIn('Never render', block)

    def test_missing_unrelated_category_or_bad_registry(self):
        for bad in ({}, None, [], {'categories': []}, {'categories': {'Світильники': verified(A)}}):
            with self.subTest(bad=bad):
                self.assertEqual(telegram_catalog_block(self.model, bad), '')

    def test_strict_direct_public_post(self):
        for bad in (
            'https://t.me/accentr_home', 'https://t.me/accentr_home/0',
            'https://t.me/accentr_home/01', 'https://t.me/accentr_home/-1',
            'https://t.me/accentr_home/12?start=foo', 'https://t.me/accentr_home/12#foo',
            'https://t.me/accentr_home/12/extra', 'https://t.me/c/123/12',
            'http://t.me/accentr_home/12', 'https://t.me/other/12',
            'https://t.me.evil/accentr_home/12', 'https://t.me/accentr_home/１２',
            'javascript:alert(1)', 'https://t.me/accentr_home/12" onclick="x',
            'https://t.me/accentr_home/12\n',
        ):
            with self.subTest(bad=bad):
                self.registry['categories']['Килими'] = verified(bad)
                self.assertIsNone(catalogue_url(self.model, self.registry))

    def test_verification_record_required(self):
        for bad in ({'url': A, 'verified': False, 'verified_at': CHECKED},
                    {'url': A, 'verified': 1, 'verified_at': CHECKED},
                    {'url': A, 'verified': True},
                    {'url': A, 'verified': True, 'verified_at': 'not a time'},
                    {'url': A, 'verified': True, 'verified_at': '2026-12-31'}):
            with self.subTest(bad=bad):
                self.registry['categories']['Килими'] = bad
                self.assertEqual(telegram_catalog_block(self.model, self.registry), '')

    def test_html_and_secure_anchor(self):
        block = telegram_catalog_block(self.model, self.registry)
        self.assertEqual(block.count('href='), 1)
        self.assertIn('href="' + A + '"', block)
        self.assertIn('Переглянути каталог у Telegram', block)
        self.assertIn('rel="noopener noreferrer"', block)
        self.assertIn('min-height:44px', block)

    def test_registry_loading(self):
        for bad in ('not json', '[]', 'null'):
            with patch('builtins.open', return_value=io.StringIO(bad)):
                self.assertEqual(load_registry(), {})
        with patch('builtins.open', side_effect=FileNotFoundError):
            self.assertEqual(load_registry(), {})
        with patch('builtins.open', return_value=io.StringIO(json.dumps(self.registry))):
            self.assertEqual(load_registry(), self.registry)


class ActualProductTemplateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Execute only the original renderer declarations; never the generation
        # loop that removes/rebuilds catalog/m and writes the sitemap.
        source = Path('scripts/products.py').read_text(encoding='utf-8')
        marker = "\nif os.path.isdir('catalog/m'):"
        if source.count(marker) != 1:
            raise AssertionError('Product generator boundary changed; review before running')
        declarations = source.split(marker, 1)[0]
        cls.module = {}
        exec(compile(declarations, 'scripts/products.py', 'exec'), cls.module)

    def test_real_product_template_only_adds_expected_block(self):
        m = self.module
        for category in ('Комоди', 'Світильники', 'Сантехніка'):
            model = next(d for d in m['D'] if d['c'] == category)
            with self.subTest(sku=model['a'], category=category):
                m['TELEGRAM_CATALOGS'] = {}
                before = m['page'](model, [])
                self.assertNotIn('class="tg-catalog"', before)
                registry = {'categories': {category: verified(A)}, 'products': {}}
                m['TELEGRAM_CATALOGS'] = registry
                after = m['page'](model, [])
                block = telegram_catalog_block(model, registry)
                self.assertEqual(after.count(block), 1)
                self.assertLess(after.index(block), after.index('id="mfeed"'))
                # All other page HTML, including SEO, price and existing CTAs, is identical.
                self.assertEqual(after.replace(block, ''), before)
                m['TELEGRAM_CATALOGS'] = {'categories': {'Не та категорія': verified(A)}}
                self.assertEqual(m['page'](model, []), before)


if __name__ == '__main__':
    unittest.main()
