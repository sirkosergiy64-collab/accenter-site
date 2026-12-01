"""imgver.py — версія фото для кожної картки (поле iv у catalog/data.json), щоб браузер не показував старі закешовані фото після заміни."""
import json, hashlib, os, glob
D = json.load(open('catalog/data.json'))
for d in D:
    h = hashlib.md5()
    f = f'catalog/img/{d["a"]}.jpg'
    if os.path.exists(f): h.update(open(f, 'rb').read())
    for g in sorted(glob.glob(f'catalog/img/g/{d["a"]}/*.jpg')): h.update(str(os.path.getsize(g)).encode())
    d['iv'] = h.hexdigest()[:6]
json.dump(D, open('catalog/data.json', 'w'), ensure_ascii=False, separators=(',', ':'))
