"""部署後實際打開 droideight.com 與 ortho-notes，確認每一章的連結與更新時間都是這次推送的版本。"""
import html, os, re, sys, time, urllib.request
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
wp = open(os.path.join(ROOT, 'wp', 'orthopaedics.html'), encoding='utf-8').read()
want = re.findall(r'<strong><a href="([^"]+)">([^<]+)</a></strong>.*?(\d{4}-\d\d-\d\d \d\d:\d\d)', wp, re.S)

def get(u):
    r = urllib.request.Request(u + ('&' if '?' in u else '?') + 'v=%d' % time.time(), headers={'User-Agent': 'ortho-notes-verify', 'Cache-Control': 'no-cache'})
    return html.unescape(urllib.request.urlopen(r, timeout=60).read().decode('utf-8', 'replace'))

def missing():
    out = []
    try:
        site = get('https://droideight.com/orthopaedics')
    except Exception as e:
        return ['droideight.com 打不開：%s' % e]
    for url, title, t in want:
        if url not in site or title not in site: out.append('droideight.com 沒有「%s」' % title)
        elif t not in site: out.append('droideight.com 的「%s」不是 %s 的版本' % (title, t))
        try:
            if t not in get(url): out.append('%s 不是 %s 的版本' % (url, t))
        except Exception as e:
            out.append('%s 打不開：%s' % (url, e))
    return out

if not want: sys.exit('::error::wp/orthopaedics.html 裡找不到任何章節')
for i in range(12):
    bad = missing()
    if not bad: break
    time.sleep(30)
for b in bad: print('::error::' + b)
print('FAIL' if bad else 'PASS %d 章都已在網站上' % len(want))
sys.exit(1 if bad else 0)
