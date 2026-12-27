"""講義頁的文字與結構規則（可用程式判斷的部分）。
正本：/mnt/project-files/app/gate/gate_rules.py；ortho-notes/.github/scripts/ 的同名檔由 gate.py 複製過去，不要直接改那一份。
每條規則的 id 對應「規則正本.md」的編號。這個檔案會放進公開 repo，不可寫入私人連結。
"""
import re
from html.parser import HTMLParser

HAN = '\u4e00-\u9fff'
BLOCK = {'p', 'li', 'div', 'h1', 'h2', 'h3', 'h4', 'td', 'th', 'tr', 'summary', 'button', 'section', 'text',
         'figcaption', 'option', 'label', 'title', 'nav', 'header', 'table', 'ul', 'ol', 'details'}
VOID = {'br', 'img', 'hr', 'input', 'meta', 'link', 'wbr', 'source', 'path', 'line', 'circle', 'rect', 'use'}


class _P(HTMLParser):
    """把頁面切成 (種類, 一段可見文字)。種類：h 標題、cap 圖說、svg、nav、title、body。script 另外處理。"""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.st, self.buf, self.kind, self.out, self.scripts, self.attrs = [], [], None, [], [], []

    def flush(self):
        t = ''.join(self.buf).strip()
        if t:
            self.out.append((self.kind or 'body', re.sub(r'\s+', ' ', t)))
        self.buf, self.kind = [], None

    def handle_starttag(self, t, a):
        d = dict(a)
        for k in ('alt', 'title', 'aria-label', 'placeholder'):
            if d.get(k):
                self.attrs.append(d[k])
        if t in BLOCK:
            self.flush()
        if t not in VOID:
            self.st.append((t, d.get('class') or ''))

    def handle_startendtag(self, t, a):
        self.handle_starttag(t, a)
        if t not in VOID:
            self.handle_endtag(t)

    def handle_endtag(self, t):
        if t in BLOCK:
            self.flush()
        for i in range(len(self.st) - 1, -1, -1):
            if self.st[i][0] == t:
                del self.st[i:]
                break

    def handle_data(self, d):
        ts = {x[0] for x in self.st}
        if 'style' in ts:
            return
        if 'script' in ts:
            self.scripts.append(d)
            return
        cl = ' '.join(x[1] for x in self.st)
        self.kind = ('title' if 'title' in ts and 'svg' not in ts else 'svg' if 'svg' in ts else
                     'cap' if re.search(r'(^| )cap( |$)', cl) else 'h' if ts & {'h1', 'h2', 'h3'} else
                     'nav' if 'nav' in ts else 'body')
        self.buf.append(d)


def _strings(js):
    """程式裡含中文的字串（測驗、圖卡、模擬器資料），去掉註解。"""
    js = re.sub(r'/\*.*?\*/', ' ', js, flags=re.S)
    js = re.sub(r'(?m)(^|[;{}\s])//(?!["\']).*$', ' ', js)
    for m in re.finditer(r'"((?:[^"\\\n]|\\.)*)"|\'((?:[^\'\\\n]|\\.)*)\'|`((?:[^`\\]|\\.)*)`', js):
        s = next(g for g in m.groups() if g is not None)
        if re.search('[' + HAN + ']', s):
            yield re.sub(r'\s+', ' ', re.sub(r'<svg.*?</svg>', ' ', s, flags=re.S))


def segments(html):
    p = _P()
    p.feed(html)
    p.flush()
    seg = list(p.out) + [('attr', a) for a in p.attrs]
    for s in p.scripts:
        for t in _strings(s):
            seg.append(('data', re.sub(r'<[^>]+>', ' ', t)))
    return seg


ANY = ('h', 'cap', 'svg', 'nav', 'title', 'body', 'data', 'attr')
PROSE = ('h', 'body', 'cap', 'data')
# (編號, 說明, 種類, 規則式)
TEXT = [
    ('T1', '不標示補充', ANY, r'重要補充|書外'),
    ('T2', '不寫製作方式與免責', ANY, r'自行繪製|[依用]人體模型|不代表實際|不是真實影像|以書為準|不在本次截圖|暫不展開|圖中沒有畫出|只畫到'),
    ('T3', '不寫我們、其實', PROSE, r'我們|其實'),
    ('T4', '不用自創詞與口語', PROSE, r'交班表|銜接|接口|主角|壓到誰|長怎樣|壞掉'),
    ('T5', '不用贅詞與制式開場', PROSE, r'值得注意的是|簡單來說|總而言之|這題只在問|原因如下。|臨床上的意義是：|對照前面：'),
    ('T6', '內文不寫書中說', PROSE, r'書中(?!圖)|書裡|書一開頭|原書'),
    ('T7', '標題不用冒號或全形空格', ('h',), r'：|\S\u3000\S'),
    ('T8', '不用箭頭代替句子', ('h', 'body', 'cap'), r'→|->|⇒'),
    ('T9', '括號裡不再放括號', PROSE, r'（[^（）]*（'),
    ('T10', '中文用全形標點', PROSE, r'[' + HAN + r'][,;?!][ ]?[' + HAN + r']|[' + HAN + r']\((?=[' + HAN + r'])'),
    ('T11', '不顯示「最後更新」字樣', ('h', 'body', 'nav', 'cap'), r'最後更新'),
]
PUBLIC_TEXT = [
    ('P1', '公開版不放題號、章次與頁碼', ANY,
     r'(?<![A-Za-z0-9])Q ?\d{1,2}(?![A-Za-z0-9.])|第 ?\d+ ?章|(?<![A-Za-z])Ch\. ?\d|(?<![A-Za-z])pp?\. ?\d'),
]


def check_text(html, public=False):
    out = []
    for kind, t in segments(html):
        for rid, name, kinds, pat in TEXT + (PUBLIC_TEXT if public else []):
            if kind not in kinds:
                continue
            for m in re.finditer(pat, t):
                out.append((rid, name, kind, t[max(0, m.start() - 14):m.end() + 14]))
    return out


def check_frame(html, chapter=False, public=False):
    out = []
    def bad(i, n, s):
        out.append((i, n, 'page', s))
    if not re.search(r'<!--upd--><small class="upd"[^>]*>\d{4}-\d\d-\d\d \d\d:\d\d</small><!--/upd-->', html):
        bad('F1', '標題列要有更新時間', '缺少時間，先跑 stamp.py')
    body = re.sub(r'<(script|style)\b.*?</\1\s*>', '', html, flags=re.S | re.I)
    for c, n in (('eyebrow', '頁首有麵包屑'), ('src', '頁尾有來源段落'), ('lede', '頁首有引言')):
        if re.search(r'class="%s["\s]' % c, body):
            bad('F2', '頁首只有標題列與連結列，頁尾以測驗結束', n)
    if 'href="#src"' in body:
        bad('F2', '頁首只有標題列與連結列，頁尾以測驗結束', '連結列有出處連結')
    if 'id="frame"' not in html or 'id="cjk-wrap"' not in html:
        bad('F3', '所有頁面共用同一個頁框與斷行樣式', '缺少共用樣式，先跑 stamp.py')
    if re.search(r'@font-face|fonts\.googleapis|fonts\.gstatic', html):
        bad('F4', '只用系統襯線字', '載入網路字型')
    if chapter:
        # 公開版只要求測驗；圖卡是私人讀書版的要求
        for i, n in ((('quiz', '測驗'),) if public else (('cards', '圖卡'), ('quiz', '測驗'))):
            if not re.search(r'id="%s"' % i, body):
                bad('F5', '每章都有測驗（私人版另有圖卡）', '缺少' + n)
    return out


def check(html, public=False, chapter=False):
    return check_text(html, public) + check_frame(html, chapter, public)
