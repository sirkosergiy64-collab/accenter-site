"""chatinject.py — додає онлайн-чат (assets/chat.js) перед </body> на всіх сторінках сайту; стару кнопку месенджерів .hlp ховає."""
import glob, os
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TAG = '<script src="/assets/chat.js?v=3" async></script>'
HIDE = '<style>.hlp{display:none!important}</style>'
n = 0
for f in glob.glob('**/*.html', recursive=True):
    if f.startswith(('ops/', 'node_modules/')): continue
    s = open(f, encoding='utf-8').read()
    if TAG in s or '</body>' not in s: continue
    add = TAG + (HIDE if 'class="hlp' in s else '')
    i = s.rfind('</body>'); s = s[:i] + add + '\n' + s[i:]
    open(f, 'w', encoding='utf-8').write(s); n += 1
print('chat added', n)
import sys; sys.path.insert(0, 'scripts')
import sitemaps  # останній крок: sitemap.xml (індекс) і частини з чесними датами — з ops/sitemap_all.xml
