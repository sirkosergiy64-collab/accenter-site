"""Accenter Reels: генерація відео через Gemini API (Omni Flash).

Режими:
  check  — безкоштовно: перевіряє ключ і які відеомоделі видно (без генерації).
  gen    — платно: генерує один ролик за ops/reel.json, шифрує його публічним
           ключем ops/reel_pub.pem і кладе в гілку reel-review (не публікація).
"""
import base64, json, os, sys, time, urllib.request, urllib.error

K = os.environ.get('K', '').strip()
API = 'https://generativelanguage.googleapis.com/v1beta'
H = {'x-goog-api-key': K}


def req(url, body=None, method=None, timeout=60, raw=False):
    data = json.dumps(body).encode() if body is not None else None
    hd = dict(H)
    if data is not None:
        hd['Content-Type'] = 'application/json'
    r = urllib.request.Request(url, data, hd, method=method)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            b = resp.read()
            return b if raw else json.loads(b or b'{}')
    except urllib.error.HTTPError as e:
        msg = e.read().decode('utf-8', 'replace')[:1500]
        print(f'HTTP {e.code}: {msg}')
        sys.exit(2)


def check():
    if not K:
        print('Немає секрету GEMINI_API_KEY'); sys.exit(1)
    d = req(f'{API}/models?pageSize=1000')
    names = [m['name'] for m in d.get('models', [])]
    vid = [n for n in names if 'omni' in n or 'veo' in n]
    print('Ключ працює. Моделей:', len(names))
    print('Відеомоделі:', vid or 'немає')
    for c in os.environ.get('CANDS', '').split():
        if K.endswith(c):
            print('Ключ у секреті закінчується на', c)


def find_video(o, out):
    """Шукає в довільній відповіді частину з відео (data або uri)."""
    if isinstance(o, dict):
        if (o.get('type') == 'video' or str(o.get('mime_type', '')).startswith('video')) and (o.get('data') or o.get('uri')):
            out.append(o)
        for v in o.values():
            find_video(v, out)
    elif isinstance(o, list):
        for v in o:
            find_video(v, out)


def strip_data(o):
    if isinstance(o, dict):
        return {k: (f'<{len(v)} chars>' if k == 'data' and isinstance(v, str) else strip_data(v)) for k, v in o.items()}
    if isinstance(o, list):
        return [strip_data(v) for v in o]
    return o


def gen():
    if not K:
        print('Немає секрету GEMINI_API_KEY'); sys.exit(1)
    job = json.load(open('ops/reel.json'))
    prompt = open(job['prompt_file']).read().strip()
    parts = []
    for p in job.get('refs', []):
        mt = 'image/png' if p.endswith('.png') else 'image/jpeg'
        parts.append({'type': 'image', 'data': base64.b64encode(open(p, 'rb').read()).decode(), 'mime_type': mt})
    parts.append({'type': 'text', 'text': prompt})
    body = {
        'model': job.get('model', 'gemini-omni-1.2-flash'),
        'input': parts,
        'response_format': {'type': 'video', 'aspect_ratio': job.get('aspect_ratio', '9:16'),
                            'resolution': job.get('resolution', '720p'), 'delivery': 'uri'},
        'background': False, 'store': False, 'stream': False,
    }
    t0 = time.time()
    print('Генерую:', body['model'], body['response_format'])
    d = req(f'{API}/interactions', body, timeout=1500)
    print(f'Відповідь за {time.time()-t0:.0f} с:', json.dumps(strip_data(d), ensure_ascii=False)[:3000])
    vids = []
    find_video(d, vids)
    if not vids:
        print('У відповіді немає відео'); sys.exit(3)
    v = vids[0]
    if v.get('data'):
        blob = base64.b64decode(v['data'])
    else:
        uri = v['uri']
        name = uri.split('/v1beta/')[-1].split(':')[0].split('?')[0] if 'files/' in uri else None
        if name and name.startswith('files/'):
            for _ in range(120):
                f = req(f'{API}/{name}')
                st = f.get('state')
                if st == 'ACTIVE':
                    break
                if st == 'FAILED':
                    print('Файл FAILED:', f); sys.exit(4)
                time.sleep(5)
            blob = req(f'{API}/{name}:download?alt=media', raw=True, timeout=300)
        else:
            blob = req(uri, raw=True, timeout=300)
    open('/tmp/reel.mp4', 'wb').write(blob)
    print('Відео збережено, байт:', len(blob))


if __name__ == '__main__':
    {'check': check, 'gen': gen}[sys.argv[1]]()
