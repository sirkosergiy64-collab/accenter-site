"""klym.py — робочий цикл Клима (ШІ-менеджер Accenter) на GitHub.
Вхід під кодом AI_CODE (секрет). 1) виконує доручення з ops/klym/act.enc (зашифровано), 2) знімає зріз CRM:
хто я, заявки з сайту, угоди/задачі/оплати з Офісу → ops/klym/snap.enc (зашифровано; є контакти клієнтів).
Відкрито пишеться лише ops/klym/status.json — лічильники, без персональних даних."""
import json, os, sys, urllib.request, datetime, subprocess
CODE = os.environ['AI_CODE'].strip(); T = os.environ.get('RUNNER_TEMP', '/tmp')
WURL = open('ops/viz_url.txt').read().strip(); OURL = open('ops/office_url.txt').read().strip()
H = {'Content-Type': 'application/json', 'Origin': 'https://accenter.agency', 'User-Agent': 'Mozilla/5.0 Accenter-Klym'}
def post(url, body, ct='application/json'):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={**H, 'Content-Type': ct}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=90) as r: return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try: return json.loads(e.read().decode())
        except Exception: return {'error': 'http', 'status': e.code}
def office(action, extra=None): return post(OURL, {'code': CODE, 'action': action, **(extra or {})}, 'text/plain;charset=utf-8')
os.makedirs('ops/klym', exist_ok=True)
done = []
act_p = f'{T}/act.json'
if os.path.exists(act_p):
    for a in json.load(open(act_p)).get('acts', []):
        if a.get('kind') == 'office': r = office(a['action'], a.get('extra'))
        elif a.get('kind') == 'lead': r = post(WURL + '/leads', {'code': CODE, 'done': a['id'], 'st': a.get('st', 'done')})
        else: r = {'error': 'kind'}
        done.append({'id': a.get('id') or a.get('action'), 'ok': not r.get('error'), 'err': r.get('error'), 'detail': str(r.get('detail', ''))[:200]})
who = post(WURL + '/mgr', {'code': CODE})
leads = post(WURL + '/leads', {'code': CODE})
db = office('boot')
if db.get('lite') or not db.get('error'):
    db2 = office('boot2')
    if isinstance(db2, dict) and not db2.get('error'): db.update(db2)
snap = {'t': datetime.datetime.utcnow().isoformat() + 'Z', 'who': who, 'leads': leads.get('leads'), 'db': db, 'done': done}
json.dump(snap, open(f'{T}/snap.json', 'w'), ensure_ascii=False)
subprocess.run(['openssl', 'enc', '-aes-256-cbc', '-pbkdf2', '-iter', '200000', '-salt', '-pass', 'env:IMGKEY', '-in', f'{T}/snap.json', '-out', 'ops/klym/snap.enc'], check=True)
cnt = {k: len(v) for k, v in db.items() if isinstance(v, list)} if isinstance(db, dict) else {}
st = {'t': snap['t'], 'who': {'n': who.get('n'), 'role': who.get('role'), 'ai': who.get('ai')}, 'whoerr': who.get('error'),
      'leads': len(leads.get('leads') or []), 'leads_new': sum(1 for x in (leads.get('leads') or []) if not x.get('st')), 'leaderr': leads.get('error'),
      'office_err': db.get('error') if isinstance(db, dict) else 'bad', 'office': cnt, 'done': [{k: d[k] for k in ('ok', 'err')} for d in done]}
json.dump(st, open('ops/klym/status.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(st, ensure_ascii=False))
