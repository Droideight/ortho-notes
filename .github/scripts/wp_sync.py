"""Rewrite droideight.com/orthopaedics from wp/orthopaedics.html.

Keeps everything above the auto part (Pin's own intro, edited in WordPress)
and replaces only the auto part. MODE=draft writes a draft preview page;
MODE=live updates the real page.
"""
import json, os, sys, urllib.parse, urllib.request

API = 'https://public-api.wordpress.com'
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
T = json.load(open(os.path.join(ROOT, 'wp', 'target.json')))
AUTO = open(os.path.join(ROOT, 'wp', 'orthopaedics.html'), encoding='utf-8').read().strip()
# 換成 droideight.com 的卡片排版（wp_layout.py）。讀不懂目錄格式時照原樣放，不擋更新。
sys.path.insert(0, HERE)
try:
    from wp_layout import restyle
    AUTO = restyle(AUTO, json.load(open(os.path.join(HERE, 'wp_pics.json'), encoding='utf-8'))).strip()
except Exception as e:
    print('::warning::卡片排版失敗，改用原本的目錄：%s' % e)
MODE = (os.environ.get('MODE') or 'draft').strip().lower()
PREVIEW_SLUG = 'orthopaedics-preview'

need = ['WPCOM_CLIENT_ID', 'WPCOM_CLIENT_SECRET', 'WPCOM_USERNAME', 'WPCOM_PASSWORD']
missing = [k for k in need if not os.environ.get(k)]
if missing:
    print('::notice::WordPress secrets not set yet (' + ', '.join(missing) + '); skipping.')
    sys.exit(0)


def call(method, path, data=None, token=None, form=False):
    body = None
    headers = {'User-Agent': 'ortho-notes-sync'}
    if data is not None:
        if form:
            body = urllib.parse.urlencode(data).encode()
            headers['Content-Type'] = 'application/x-www-form-urlencoded'
        else:
            body = json.dumps(data).encode()
            headers['Content-Type'] = 'application/json'
    if token:
        headers['Authorization'] = 'Bearer ' + token
    req = urllib.request.Request(API + path, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors='replace')[:500]
        print(f'::error::{method} {path.split("?")[0]} failed: {e.code} {msg}')
        sys.exit(1)


tok = call('POST', '/oauth2/token', {
    'client_id': os.environ['WPCOM_CLIENT_ID'], 'client_secret': os.environ['WPCOM_CLIENT_SECRET'],
    'grant_type': 'password', 'username': os.environ['WPCOM_USERNAME'],
    'password': os.environ['WPCOM_PASSWORD']}, form=True)['access_token']

base = f"/wp/v2/sites/{T['site']}/pages"
live = call('GET', f"{base}/{T['page']}?context=edit", token=tok)
raw = live['content']['raw']

# Keep Pin's part: everything before the auto group; on the first run, everything
# up to and including the first separator (the old hand-made list follows it).
i = raw.find('<!-- wp:group {"metadata":{"name":"自動目錄')
if i < 0:
    j = raw.find('<!-- /wp:separator -->')
    if j < 0:
        print('::error::Cannot find where the intro ends; not touching the page.')
        sys.exit(1)
    head = raw[:j + len('<!-- /wp:separator -->')]
else:
    head = raw[:i].rstrip()
new = head.rstrip() + '\n\n' + AUTO + '\n'

if MODE == 'live':
    if new.strip() == raw.strip():
        print('Live page already up to date.')
    else:
        r = call('POST', f"{base}/{T['page']}", {'content': new}, token=tok)
        print('Updated live page:', r.get('link'))
    # The preview draft is no longer needed once live updates run (moved to trash).
    for d in call('GET', f"{base}?slug={PREVIEW_SLUG}&status=draft,private&context=edit", token=tok):
        call('DELETE', f"{base}/{d['id']}", token=tok)
        print('Moved preview draft to trash:', d['id'])
else:
    found = call('GET', f"{base}?slug={PREVIEW_SLUG}&status=draft,private&context=edit", token=tok)
    payload = {'title': live['title']['raw'] + '（預覽）', 'content': new, 'status': 'draft',
               'slug': PREVIEW_SLUG, 'template': live.get('template', '')}
    if found:
        r = call('POST', f"{base}/{found[0]['id']}", payload, token=tok)
    else:
        r = call('POST', base, payload, token=tok)
    print(f"Draft preview (open while signed in to WordPress): https://droideight.com/?page_id={r['id']}&preview=true")
