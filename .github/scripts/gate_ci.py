#!/usr/bin/env python3
"""GitHub Actions 上的關卡：推送的內容必須就是 gate.py 檢查過的那一份，而且公開頁再檢查一次。不過就不部署。"""
import hashlib, json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import gate_rules as rules
os.chdir(ROOT)
errs = []
try:
    G = json.load(open('gate.json', encoding='utf-8'))
except Exception:
    print('::error::沒有 gate.json：這次推送沒有經過 gate.py push'); sys.exit(1)
fs = [f for f in subprocess.run(['git', 'ls-files', '-z'], capture_output=True, text=True, check=True).stdout.split('\0')
      if f and f != 'gate.json' and not f.startswith('.github/')]
now = {f: hashlib.sha256(open(f, 'rb').read()).hexdigest() for f in fs}
for f in sorted(set(now) | set(G['files'])):
    if now.get(f) != G['files'].get(f):
        errs.append(f'{f} 和 gate.py 檢查過的內容不同')
known = list(G.get('known', []))
PUB = set(re.findall(r'claude\.ai/artifact/([A-Za-z0-9]+)', open(os.path.join(HERE, 'public_slugs.txt')).read()))
for f in fs:
    if f.startswith('m/') or not f.endswith(('.html', '.json')):
        continue
    t = open(f, encoding='utf-8').read()
    if '#k=' in t or re.search(r'(ortho-notes|ortho\.droideight\.com)/m(/|\b)|href="(\.\./|\./)*m/', t):
        errs.append(f'{f} 連到私人手機版')
    for s in re.findall(r'claude\.ai/artifact/([A-Za-z0-9]+)', t):
        if s not in PUB:
            errs.append(f'{f} 連到不在公開清單的 artifact')
    if f.endswith('.html') and not f.startswith('wp/'):
        for rid, name, kind, snip in rules.check(t, True, f != 'index.html' and '3d' not in f and 'balance' not in f and not f.startswith('simulator/')):
            k = rid + '|' + snip
            if k in known: known.remove(k)
            else: errs.append(f'{rid} {name}：{f}「{snip}」')
for e in errs[:60]: print('::error::' + e)
print('FAIL %d 項，停止部署' % len(errs) if errs else 'PASS')
sys.exit(1 if errs else 0)
