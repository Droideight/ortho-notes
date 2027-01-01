"""把 wp/orthopaedics.html 的自動目錄換成 Ward Tools 樣子的卡片。文字、連結、圖片、時間都照原檔，不改內容。"""
import json, re
NAVY, PALE, W = '#1f3a60', '#e6ecf4', '#ffffff'
FF = "'Noto Sans TC','PingFang TC','Microsoft JhengHei',sans-serif"
j = lambda d: json.dumps(d, ensure_ascii=False, separators=(',', ':'))  # 不能有空格：wp_sync.py 靠字串找目錄標記

def para(t, size, w='400', lh='1.6', mt=None):
    st = {"typography": {"fontSize": size, "fontWeight": w, "lineHeight": lh}}; s = ''
    if mt: st["spacing"] = {"margin": {"top": mt}}; s = f'margin-top:{mt};'
    return f'<!-- wp:paragraph {j({"style": st})} -->\n<p style="{s}font-size:{size};font-weight:{w};line-height:{lh}">{t}</p>\n<!-- /wp:paragraph -->'

def head(t, size, lv, color='', anchor=''):
    st = {"typography": {"fontSize": size, "fontWeight": "900", "lineHeight": "1.3", "textTransform": "none", "letterSpacing": "0", "fontFamily": FF}}
    a = {"style": st}; c = ''; s = f'font-family:{FF};font-size:{size};font-weight:900;letter-spacing:0;line-height:1.3;text-transform:none'
    if lv != 2: a = {"level": lv, "style": st}
    if color: st["color"] = {"text": color}; c = ' has-text-color'; s = f'color:{color};' + s
    return f'<!-- wp:heading {j(a)} -->\n<h{lv} class="wp-block-heading{c}" style="{s}">{t}</h{lv}>\n<!-- /wp:heading -->'

def image(src, alt, href=''):
    im = f'<img src="{src}" alt="{alt}"/>'
    if href: im = f'<a href="{href}">{im}</a>'
    return f'<!-- wp:image {j({"sizeSlug": "full", "linkDestination": "custom" if href else "none"})} -->\n<figure class="wp-block-image size-full">{im}</figure>\n<!-- /wp:image -->'

def col(w, *x):
    return f'<!-- wp:column {j({"verticalAlignment": "center", "width": w})} -->\n<div class="wp-block-column is-vertically-aligned-center" style="flex-basis:{w}">' + '\n\n'.join(x) + '</div>\n<!-- /wp:column -->'

def cols(*x):
    a = {"verticalAlignment": "center", "style": {"spacing": {"margin": {"bottom": "0"}}}}; c = 'wp-block-columns are-vertically-aligned-center'; s = ' style="margin-bottom:0"'
    return f'<!-- wp:columns {j(a)} -->\n<div class="{c}"{s}>' + '\n\n'.join(x) + '</div>\n<!-- /wp:columns -->'

def buttons(items):
    b = []
    for t, u in items:
        a = {"style": {"color": {"background": NAVY, "text": W}, "border": {"radius": "0px"}}}
        b.append(f'<!-- wp:button {j(a)} -->\n<div class="wp-block-button"><a class="wp-block-button__link has-text-color has-background wp-element-button" href="{u}" style="border-radius:0px;color:{W};background-color:{NAVY}">{t}</a></div>\n<!-- /wp:button -->')
    return '<!-- wp:buttons -->\n<div class="wp-block-buttons">' + '\n\n'.join(b) + '</div>\n<!-- /wp:buttons -->'

def band(t, aid):
    a = {"anchor": aid, "style": {"color": {"background": NAVY}, "spacing": {"padding": {"top": "12px", "right": "20px", "bottom": "12px", "left": "20px"}, "margin": {"top": "40px", "bottom": "20px"}}}, "layout": {"type": "default"}}
    return f'<!-- wp:group {j(a)} -->\n<div class="wp-block-group has-background" id="{aid}" style="background-color:{NAVY};margin-top:40px;margin-bottom:20px;padding-top:12px;padding-right:20px;padding-bottom:12px;padding-left:20px">' + head(t, '1.6rem', 2, W) + '</div>\n<!-- /wp:group -->'

def sheet(body, top, bottom, extra=None, cls=''):
    """白底的外框。上下兩塊接在一起，中間不留空。"""
    a = dict(extra or {}); a.update({"align": "wide", "style": {"color": {"background": W, "text": "#111111"}, "spacing": {"padding": {"top": top, "right": "24px", "bottom": bottom, "left": "24px"}, "margin": {"top": "0", "bottom": "0"}}, "typography": {"fontFamily": FF}}, "layout": {"type": "default"}})
    return f'<!-- wp:group {j(a)} -->\n<div class="wp-block-group alignwide{cls} has-text-color has-background" style="color:#111111;background-color:{W};margin-top:0;margin-bottom:0;padding-top:{top};padding-right:24px;padding-bottom:{bottom};padding-left:24px;font-family:{FF}">' + '\n\n'.join(body) + '</div>\n<!-- /wp:group -->'

def rows(n):
    """一排 2 或 3 張，最後一排不留空格。"""
    if n in (1, 2): return [n]
    r = [3] * (n // 3); m = n % 3
    if m == 1: r[-1:] = [2, 2]
    elif m == 2: r.append(2)
    return r

def card(src, alt, href, n, *x):
    ratio = {1: '4/1', 2: '2/1', 3: '3/2'}[n]
    im = f'<!-- wp:image {j({"width": "100%", "aspectRatio": ratio, "scale": "cover", "sizeSlug": "full", "linkDestination": "custom"})} -->\n<figure class="wp-block-image size-full is-resized"><a href="{href}"><img src="{src}" alt="{alt}" style="aspect-ratio:{ratio};object-fit:cover;width:100%"/></a></figure>\n<!-- /wp:image -->'
    p = {"top": "12px", "right": "16px", "bottom": "16px", "left": "16px"}
    tx = f'<!-- wp:group {j({"style": {"spacing": {"padding": p, "margin": {"top": "0"}}}, "layout": {"type": "default"}})} -->\n<div class="wp-block-group" style="margin-top:0;' + ';'.join(f'padding-{k}:{v}' for k, v in p.items()) + '">' + '\n\n'.join(x) + '</div>\n<!-- /wp:group -->'
    return f'<!-- wp:column {j({"style": {"color": {"background": PALE}}})} -->\n<div class="wp-block-column has-background" style="background-color:{PALE}">{im}\n\n{tx}</div>\n<!-- /wp:column -->'

def row(cs):
    a = {"style": {"spacing": {"blockGap": {"top": "16px", "left": "16px"}, "margin": {"top": "0", "bottom": "16px"}}}}
    return f'<!-- wp:columns {j(a)} -->\n<div class="wp-block-columns" style="margin-top:0;margin-bottom:16px">' + '\n\n'.join(cs) + '</div>\n<!-- /wp:columns -->'

def parse(auto):
    nav = re.findall(r'wp-element-button" href="(#[^"]+)">([^<]+)</a>', auto)
    parts = []
    for m in re.finditer(r'<p id="([^"]+)"[^>]*><strong>(.*?)</strong></p>(.*?)(?=<p id="|\Z)', auto, re.S):
        e = re.findall(r'<figure[^>]*><a href="([^"]+)"><img src="([^"]+)" alt="([^"]*)"\s*/></a></figure>.*?<strong><a href="\1">([^<]+)</a></strong><br\s*/?><em>([^<]+)</em>.*?has-small-font-size">(.*?)<br\s*/?>\s*([^<]*)</p>', m[3], re.S)
        parts.append((m[1], m[2], e))
    if not parts or sum(len(p[2]) for p in parts) != auto.count('<img '):
        raise ValueError('目錄格式變了，讀不完整')
    return nav, parts

def restyle(auto, pics=None):
    """pics：{原縮圖網址: 裁好的圖網址}，沒有的用原圖。"""
    nav, parts = parse(auto); pics = pics or {}
    body = [buttons([(t, u) for u, t in nav])]
    for aid, title, es in parts:
        body.append(band(title, aid)); it = iter(es)
        for n in rows(len(es)):
            body.append(row([card(pics.get(src, src), alt, u, n,
                                  para(f'<strong><a href="{u}">{t}</a></strong><br><em>{en}</em>', '1.1rem', lh='1.5'),
                                  para(f'{d}<br>{upd}', '0.95rem', mt='8px'))
                             for u, src, alt, t, en, d, upd in (next(it) for _ in range(n))]))
    name = re.search(r'"metadata":\{"name":"([^"]+)"\}', auto)[1]
    return sheet(body, '0px', '24px', {"metadata": {"name": name}, "className": "ortho-auto"}, ' ortho-auto')
