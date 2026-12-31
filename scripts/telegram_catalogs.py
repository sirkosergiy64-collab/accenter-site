"""Verified public Telegram catalogue links for Ukrainian model pages.

Populate the registry only after checking the actual published PDF post.
The generator is offline: URL shape alone does not prove a relevant PDF.
Only public-safe catalogue titles and public post links are rendered.
"""
import html
import json
import re
from datetime import datetime

DIRECT_POST = re.compile(r'https://t\.me/accentr_home/[1-9][0-9]*', re.ASCII)


def load_registry(path='ops/telegram_catalogs.json'):
    """Fail closed for absent or invalid data; never block catalogue generation."""
    try:
        with open(path, encoding='utf-8') as fp:
            value = json.load(fp)
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def _verified_entry(entry):
    if not isinstance(entry, dict) or entry.get('verified') is not True:
        return None
    url, checked = entry.get('url'), entry.get('verified_at')
    if not isinstance(url, str) or DIRECT_POST.fullmatch(url) is None:
        return None
    if not isinstance(checked, str):
        return None
    try:
        timestamp = datetime.fromisoformat(checked)
        if timestamp.tzinfo is None:
            return None
    except ValueError:
        return None
    title = entry.get('public_title')
    if (not isinstance(title, str) or not title.strip() or len(title) > 120
            or re.search(r'[@:/]|wechat|1688|taobao|alibaba|whatsapp', title, re.I)
            or any(ord(ch) < 32 for ch in title)):
        title = ''
    return url, title


def _entries(value):
    # A single record is supported for convenience; lists preserve editorial order.
    entries = value if isinstance(value, list) else [value]
    return [item for entry in entries if (item := _verified_entry(entry)) is not None]


def catalogue_links(model, registry):
    """SKU matches take priority; category matches fill the optional compact list.

    An explicit SKU value of null or an entirely invalid/empty override hides
    the section for that SKU rather than falling back to an unrelated catalogue.
    """
    if not isinstance(registry, dict):
        return []
    products = registry.get('products', {})
    categories = registry.get('categories', {})
    sku = model.get('a')
    category = model.get('c')
    primary = []
    if isinstance(products, dict) and sku in products:
        primary = _entries(products[sku])
        if not primary:
            return []
    collection = _entries(categories.get(category)) if isinstance(categories, dict) else []
    seen = set()
    result = []
    for url, title in primary + collection:
        if url not in seen:
            seen.add(url)
            result.append((url, title))
    return result


def catalogue_url(model, registry):
    """Return the first verified post, or no link."""
    links = catalogue_links(model, registry)
    return links[0][0] if links else None


def _anchor(url, text, button=False):
    style = (
        'display:inline-flex;align-items:center;box-sizing:border-box;max-width:100%;'
        'min-height:44px;padding:10px 16px;border-radius:10px;background:#1d1a16;'
        'color:#fff;font:600 14px/1.4 Inter,sans-serif;text-decoration:underline'
        if button else
        'display:inline-flex;align-items:center;min-height:44px;max-width:100%;'
        'color:#694b24;text-decoration:underline;font:500 14px/1.4 Inter,sans-serif;'
        'overflow-wrap:anywhere'
    )
    return ('<a class="tg-catalog-link" href="' + html.escape(url, quote=True) +
            '" target="_blank" rel="noopener noreferrer" style="' + style + '">' +
            html.escape(text) + '</a>')


def telegram_catalog_block(model, registry):
    """Render only verified post links, not a link to the channel homepage."""
    links = catalogue_links(model, registry)
    if not links:
        return ''
    url, title = links[0]
    first_title = ('<p style="margin:0 0 8px;font:500 14px/1.5 Inter,sans-serif">'
                   + html.escape(title) + '</p>') if title else ''
    other = ''
    if len(links) > 1:
        items = ''.join(
            '<li>' + _anchor(u, t or f'Каталог {i}') + '</li>'
            for i, (u, t) in enumerate(links[1:], start=2)
        )
        other = ('<details style="margin-top:12px"><summary style="cursor:pointer;min-height:44px;'
                 'padding-top:10px;box-sizing:border-box;font:600 14px/1.4 Inter,sans-serif">'
                 'Інші каталоги цієї категорії (' + str(len(links) - 1) + ')</summary>'
                 '<ul style="margin:4px 0 0;padding-left:20px">' + items + '</ul></details>')
    return (
        '<section class="tg-catalog" aria-label="Повний каталог" '
        'style="margin:28px 0;padding:20px;border:1px solid #d9cfbf;border-radius:14px;'
        'background:#f6f3ee;color:#1d1a16">'
        '<h2 style="margin:0 0 8px;font:500 22px Lora,Georgia,serif">Повний каталог</h2>'
        '<p style="margin:0 0 12px;font:400 14px/1.5 Inter,sans-serif">'
        'Більше моделей, розмірів і варіантів оформлення в каталозі Accenter.</p>'
        + first_title + _anchor(url, 'Переглянути каталог у Telegram', button=True)
        + other + '</section>'
    )
