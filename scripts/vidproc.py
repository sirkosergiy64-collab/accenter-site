"""Обробка відео відгуків на GitHub. job.json:
 {"src": {"name": "drive_file_id", ...},
  "cuts": [{"out": "назва", "src": "name", "ss": 3.5, "to": 18.0, "kind": "site|reel|story", "crop": "x:y:w:h" (необов.)}]}
probe: качає з Drive → mezzanine 1080p у R2 rev/src/NAME.mp4 + контактні листи ops/rev/NAME_sheetN.jpg (кадр щосекунди з часом).
cuts: ріже з mezzanine → R2 rev/out/OUT.mp4 (+ постер ops/rev/OUT.jpg)."""
import json, os, subprocess, sys, glob
from PIL import Image, ImageDraw, ImageFont
J = json.load(open(sys.argv[1])); T = os.environ.get('RUNNER_TEMP', '/tmp')
EP = f"https://{os.environ['ACC']}.r2.cloudflarestorage.com"
sh = lambda c: subprocess.run(c, shell=True, check=True)
def s3(src, dst, ct): sh(f'aws s3 cp "{src}" "s3://accenter-img/{dst}" --content-type {ct} --cache-control "public, max-age=31536000" --endpoint-url {EP} --only-show-errors')
try: F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
except Exception: F = None
os.makedirs('ops/rev', exist_ok=True)
for name, fid in J.get('src', {}).items():
    raw = f'{T}/{name}.mov'; mez = f'{T}/{name}.mp4'
    if not os.path.exists(mez):
        sh(f'curl -sL -o "{raw}" "https://drive.usercontent.google.com/download?id={fid}&export=download&confirm=t"')
        print(name, os.path.getsize(raw), flush=True)
        SC = "scale='if(gt(iw,ih),-2,1080)':'if(gt(iw,ih),1080,-2)',fps=30"
        TM = 'zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p'
        hdr = 'arib-std-b67' in subprocess.run(f'ffprobe -v error -select_streams v:0 -show_entries stream=color_transfer -of csv=p=0 "{raw}"', shell=True, capture_output=True, text=True).stdout
        cmd = lambda vf: f'ffmpeg -v error -y -i "{raw}" -vf "{vf}" -c:v libx264 -preset veryfast -crf 20 -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart "{mez}"'
        try: sh(cmd((TM + ',' + SC) if hdr else SC))
        except Exception: sh(cmd(SC + ',format=yuv420p'))
        os.remove(raw); s3(mez, f'rev/src/{name}.mp4', 'video/mp4')
    dur = float(subprocess.run(f'ffprobe -v error -show_entries format=duration -of csv=p=0 "{mez}"', shell=True, capture_output=True, text=True).stdout)
    fr = f'{T}/fr_{name}'; os.makedirs(fr, exist_ok=True)
    sh(f'ffmpeg -v error -y -i "{mez}" -vf "fps=1,scale=-2:300" "{fr}/%04d.jpg"')
    fs = sorted(glob.glob(f'{fr}/*.jpg')); per = 40
    for p in range(0, len(fs), per):
        ims = [Image.open(f) for f in fs[p:p + per]]; w = max(i.width for i in ims); h = max(i.height for i in ims)
        W = Image.new('RGB', (8 * (w + 4), ((len(ims) + 7) // 8) * (h + 4)), 'white'); d = ImageDraw.Draw(W)
        for k, im in enumerate(ims):
            x, y = (k % 8) * (w + 4), (k // 8) * (h + 4); W.paste(im, (x, y)); d.text((x + 6, y + 4), f'{p + k}s', fill='yellow', font=F)
        W.save(f'ops/rev/{name}_sheet{p // per + 1}.jpg', quality=70)
    json.dump({'dur': dur}, open(f'ops/rev/{name}.json', 'w'))
R2P = 'https://pub-f0b7a707678b4368b5401dcab3609e1b.r2.dev'
def mezz(src):
    m = f'{T}/{src}.mp4'
    if not os.path.exists(m): sh(f'curl -sSfL -A Mozilla/5.0 -o "{m}" "{R2P}/rev/src/{src}.mp4"')
    return m
# транскрипція голосу Сергія (Сергій 07.12: голос у відгуках не прибирати, додавати текст) → ops/rev/NAME_tr.enc (шифровано)
if J.get('tr'):
    from faster_whisper import WhisperModel
    WM = WhisperModel(J.get('model', 'medium'), device='cpu', compute_type='int8')
    for src in J['tr']:
        import numpy as np
        pcm = subprocess.run(f'ffmpeg -v error -i "{mezz(src)}" -ac 1 -ar 16000 -f f32le -', shell=True, check=True, capture_output=True).stdout
        segs, info = WM.transcribe(np.frombuffer(pcm, np.float32), language=J.get('lang', 'uk'), word_timestamps=True, vad_filter=True, beam_size=5)
        out = {'lang': info.language, 'segs': [{'s': round(g.start, 2), 'e': round(g.end, 2), 't': g.text.strip(),
                'w': [[round(w.start, 2), round(w.end, 2), w.word] for w in (g.words or [])]} for g in segs]}
        tmp = f'{T}/{src}_tr.json'; json.dump(out, open(tmp, 'w'), ensure_ascii=False)
        sh(f'openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass env:IMGKEY -in "{tmp}" -out "ops/rev/{src}_tr.enc"'); os.remove(tmp)
        print('tr', src, len(out['segs']), flush=True)
for c in J.get('cuts', []):
    parts = c.get('parts') or [[c['src'], c['ss'], c['to']]]
    out = f'{T}/{c["out"]}.mp4'; vf = []
    if c.get('crop'): vf.append('crop=' + c['crop'])
    if c['kind'] in ('reel', 'story'): vf.append('scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920')
    else: vf.append("scale='if(gt(iw,ih),-2,720)':'if(gt(iw,ih),720,-2)'")
    vf.append('setsar=1,fps=30')
    if c.get('speed'): vf.append(f'setpts=PTS/{c["speed"]}')
    ins = ' '.join(f'-ss {a} -to {b} -i "{mezz(sr)}"' for sr, a, b in parts)
    n = len(parts); mute = c.get('mute', False)   # Сергій 07.12: голос ніколи не прибирати без дозволу
    fc = ''.join(f'[{i}:v]{",".join(vf)}[v{i}];' for i in range(n))
    if mute: fc += ''.join(f'[v{i}]' for i in range(n)) + f'concat=n={n}:v=1:a=0[v]'; mp = '-map "[v]" -an'
    else: fc += ''.join(f'[v{i}][{i}:a]' for i in range(n)) + f'concat=n={n}:v=1:a=1[v][a]'; mp = '-map "[v]" -map "[a]" -c:a aac -b:a 128k'
    if c.get('srt'):   # вшиті субтитри з тексту начитки
        srt = f'{T}/{c["out"]}.srt'; open(srt, 'w').write(c['srt'])
        fs = 11   # у масштабі libass (висота 288)
        fc = fc.replace('concat=n=' + str(n) + ':v=1:a=0[v]', 'concat=n=' + str(n) + ':v=1:a=0[vc];[vc]subtitles=' + srt + ":force_style='FontName=DejaVu Sans,FontSize=" + str(fs) + ",Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H80000000,BorderStyle=1,Outline=1.2,Shadow=0,MarginV=22,MarginL=14,MarginR=14'[v]")
        fc = fc.replace('concat=n=' + str(n) + ':v=1:a=1[v][a]', 'concat=n=' + str(n) + ':v=1:a=1[vc][a];[vc]subtitles=' + srt + ":force_style='FontName=DejaVu Sans,FontSize=" + str(fs) + ",Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H80000000,BorderStyle=1,Outline=1.2,Shadow=0,MarginV=22,MarginL=14,MarginR=14'[v]")
    sh(f'ffmpeg -v error -y {ins} -filter_complex "{fc}" {mp} -c:v libx264 -preset veryfast -crf {23 if c["kind"] == "site" else 20} -pix_fmt yuv420p -movflags +faststart "{out}"')
    s3(out, f'rev/out/{c["out"]}.mp4', 'video/mp4')
    sh(f'ffmpeg -v error -y -ss {c.get("poster", 0.5)} -i "{out}" -frames:v 1 -vf scale=-2:960 -q:v 3 "ops/rev/{c["out"]}.jpg"')
    print('cut', c['out'], os.path.getsize(out), flush=True)
