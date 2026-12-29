"""改寫 droideight.com 之前，先確認公開網站的 HTTPS 打得開，而且舊網址會轉到新網址。"""
import sys, time, urllib.request
HOST = open('CNAME', encoding='utf-8').read().strip()
NEW, OLD = f'https://{HOST}/', 'https://droideight.github.io/ortho-notes/'

def final(u):
    r = urllib.request.Request(u, headers={'User-Agent': 'ortho-notes-verify', 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(r, timeout=20) as x:
        return x.geturl(), x.status

for i in range(20):
    try:
        print('新網址', *final(NEW)); break
    except Exception as e:
        print('新網址還打不開：', e); time.sleep(30)
else:
    sys.exit('::error::%s 的 HTTPS 打不開，先不更新 droideight.com' % NEW)
for u in (f'http://{HOST}/', OLD, OLD + 'simulator/', OLD + 'm/'):
    try:
        to, s = final(u); print(u, '->', to, s)
        if not to.startswith(NEW): print('::warning::%s 沒有轉到 %s（到了 %s）；到 Settings > Pages 勾選 Enforce HTTPS' % (u, NEW, to))
    except Exception as e:
        print('::warning::%s 打不開：%s' % (u, e))
