"""Панель менеджера: додати нові моделі в зашифровані дані (ops/mgr.enc → KV).

Запускається лише в GitHub Actions (mgradd.yml). Нічого з даних не друкує:
у лог ідуть тільки назви полів, кількості й артикули.

  python scripts/mgr_add.py schema BULK.json
  python scripts/mgr_add.py merge  BULK.json DELTA.json OUT_FULL.json OUT_CHANGED.json
"""
import json
import statistics
import sys
from collections import Counter


def shard(a):
    return sum(ord(c) for c in a) % 16


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def entries(bulk):
    """{артикул: запис} з усіх ms:<n> і m:<a>."""
    out = {}
    for it in bulk:
        k = it['key']
        v = it['value']
        v = json.loads(v) if isinstance(v, str) else v
        if k.startswith('ms:'):
            out.update(v)
        elif k.startswith('m:'):
            out[k[2:]] = v
    return out


def schema(bulk):
    print('items:', len(bulk), 'type:', type(bulk).__name__)
    print('prefixes:', dict(Counter(it['key'].split(':')[0] for it in bulk)))
    print('item fields:', sorted({f for it in bulk for f in it}), 'value type:', dict(Counter(type(it['value']).__name__ for it in bulk)))
    es = entries(bulk)
    print('entries:', len(es))
    print('entry keys:', dict(Counter(k for m in es.values() for k in m)))
    print('r keys:', dict(Counter(k for m in es.values() for r in m.get('r') or [] for k in r)))
    print('s keys:', dict(Counter(k for m in es.values() if isinstance(m.get('s'), dict) for k in m['s'])))
    print('chk values:', dict(Counter(m['s'].get('chk') for m in es.values() if isinstance(m.get('s'), dict))))
    print('an values:', dict(Counter(m['s'].get('an') for m in es.values() if isinstance(m.get('s'), dict))))
    print('adv values:', dict(Counter(m.get('adv') for m in es.values())))
    rates = [r['cny'] / r['f'] for m in es.values() for r in m.get('r') or [] if r.get('f')]
    if rates:
        print('rate median/min/max:', round(statistics.median(rates), 3), round(min(rates), 3), round(max(rates), 3))
    ok = 0
    for m in es.values():
        for r in m.get('r') or []:
            try:
                if abs(r['f'] + r['ag'] + r['in'] + r['cn'] + r['kr'] - r['cr']) < 1.5:
                    ok += 1
            except (KeyError, TypeError):
                pass
    print('cr = f+ag+in+cn+kr holds for', ok, 'variants')
    print('types r:', {k: type(v).__name__ for m in list(es.values())[:1] for r in m['r'][:1] for k, v in r.items()})


def merge(bulk, delta, out_full, out_changed):
    es = entries(bulk)
    ek = {k for m in es.values() for k in m}
    rk = {k for m in es.values() for r in m.get('r') or [] for k in r}
    sk = {k for m in es.values() if isinstance(m.get('s'), dict) for k in m['s']}
    upd = {a[1:] for a in delta if a.startswith('=')}   # '=АРТИКУЛ' — оновити наявну модель
    delta = {a.lstrip('='): m for a, m in delta.items()}
    bad = []
    for a, m in delta.items():
        if set(m) - ek:
            bad.append((a, 'entry', sorted(set(m) - ek)))
        for r in m['r']:
            if set(r) - rk:
                bad.append((a, 'r', sorted(set(r) - rk)))
        if set(m.get('s') or {}) - sk:
            bad.append((a, 's', sorted(set(m['s']) - sk)))
    if bad:
        print('Невідомі поля, зупиняюсь:', bad)
        sys.exit(1)
    by_key = {it['key']: it for it in bulk}
    changed, added, skipped = set(), [], []
    for a in sorted(delta):
        if a in es:
            if a not in upd:
                skipped.append(a)
                continue
            for k, it in by_key.items():
                v = json.loads(it['value']) if isinstance(it['value'], str) else it['value']
                if k == 'm:' + a or (k.startswith('ms:') and a in v):
                    it['value'] = json.dumps(delta[a] if k == 'm:' + a else {**v, a: delta[a]}, ensure_ascii=False, separators=(',', ':'))
                    changed.add(k)
            added.append(a)
            continue
        k = 'ms:%d' % shard(a)
        if k in by_key:
            v = by_key[k]['value']
            d = json.loads(v) if isinstance(v, str) else v
            d[a] = delta[a]
            by_key[k]['value'] = json.dumps(d, ensure_ascii=False, separators=(',', ':'))
        else:
            k = 'm:' + a
            it = {'key': k, 'value': json.dumps(delta[a], ensure_ascii=False, separators=(',', ':'))}
            bulk.append(it)
            by_key[k] = it
        changed.add(k)
        added.append(a)
    print('added', len(added), ':', ' '.join(added))
    print('skipped (already there)', len(skipped), ':', ' '.join(skipped))
    print('changed keys:', sorted(changed))
    with open(out_full, 'w', encoding='utf-8') as f:
        json.dump(bulk, f, ensure_ascii=False, separators=(',', ':'))
    with open(out_changed, 'w', encoding='utf-8') as f:
        json.dump([by_key[k] for k in sorted(changed)], f, ensure_ascii=False, separators=(',', ':'))
    if not added:
        sys.exit(1)


if __name__ == '__main__':
    if sys.argv[1] == 'schema':
        schema(load(sys.argv[2]))
    else:
        merge(load(sys.argv[2]), load(sys.argv[3]), sys.argv[4], sys.argv[5])
