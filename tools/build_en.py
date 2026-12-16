#!/usr/bin/env python3
"""Build the English site (/en/) from the Hebrew pages.

Run from the repository root after any change to the Hebrew pages:  python3 tools/build_en.py
Every Hebrew text and attribute is looked up in tools/en_strings.py; the build stops and lists
anything missing, so the English pages never show leftover Hebrew.
"""
import re, glob, html, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from en_strings import T

SITE = 'https://mosheb-design.github.io'
HEB = re.compile(r'[֐-׿]')
ISO = re.compile('[⁦⁧⁨⁩‎‏]|&#8294;|&#8295;|&#8296;|&#8297;')
missing = set()

def norm(s):
    s = html.unescape(ISO.sub('', s)).replace('⁠', '').replace('\xa0', ' ')
    s = s.replace('‎', '')
    return re.sub(r'\s+', ' ', s).strip()

def tr(raw, attr):
    lead = re.match(r'\s*', raw).group(); trail = raw[len(raw.rstrip()):]
    key = norm(raw)
    if key not in T:
        missing.add(key); return raw
    out = html.escape(T[key], quote=attr)
    return lead + out + trail

def tr_tag(tag):
    def rep(m):
        v = m.group(2)
        return m.group(1) + '="' + (tr(v, True) if HEB.search(v) else v) + '"'
    return re.sub(r'([\w:-]+)="([^"]*)"', rep, tag)

SCRIPT_STRINGS = [("'תמונה מוגדלת'", "'Enlarged image'"), ('aria-label="סגירה"', 'aria-label="Close"'),
                  ("'<button type=\"button\" aria-label=\"תמונה '+(i+1)+' מתוך '", "'<button type=\"button\" aria-label=\"Image '+(i+1)+' of '"),
                  # structured data for search engines (home page)
                  (',"alternateName":"Moshe Bariach"', ''), ('"name":"משה בריח"', '"name":"Moshe Bariach"'),
                  ('"jobTitle":"מעצב תעשייתי"', '"jobTitle":"Industrial Designer"'),
                  ('"name":"המכללה הטכנולוגית באר שבע"', '"name":"Technological College of Be\'er Sheva"'),
                  ('"addressLocality":"באר שבע"', '"addressLocality":"Be\'er Sheva"'),
                  ('"url":"https://mosheb-design.github.io/"', '"url":"https://mosheb-design.github.io/en/"')]

def translate(src):
    parts = re.split(r'(<script[^>]*>.*?</script>|<[^>]+>)', src, flags=re.S)
    out = []
    for p in parts:
        if p.startswith('<script'):
            for a, b in SCRIPT_STRINGS: p = p.replace(a, b)
            if HEB.search(p): missing.add('SCRIPT: ' + HEB.search(p).string[max(0, HEB.search(p).start() - 40):HEB.search(p).start() + 40])
        elif p.startswith('<'):
            p = tr_tag(p)
        elif HEB.search(p):
            p = tr(p, False)
        out.append(p)
    return ''.join(out)

REFLOW = ("var pe=[].filter.call(st.children,function(c){return c.hasAttribute('data-pe');});"
  "pe.forEach(function(c){if(c.dataset.t0===undefined)c.dataset.t0=parseFloat(c.style.top)||0;c.style.top=c.dataset.t0+'px';c.style.translate='';});"
  "pe.sort(function(a,b){return a.dataset.t0-b.dataset.t0;});var placed=[],sh=0;"
  "pe.forEach(function(c){var r=c.getBoundingClientRect(),t=+c.dataset.t0+sh,gap=c.classList.contains('lab')?28:10;"
  "placed.forEach(function(q){if(r.left<q.r-2&&q.l<r.right-2&&t<q.b+gap)t=q.b+gap;});"
  "sh=t-c.dataset.t0;c.style.top=t+'px';placed.push({l:r.left,r:r.right,b:t+r.height});});")
ASSET = r'(?:img|files|js|models|style\.css|slides\.css|favicon|apple-touch)'

def build(path):
    src = open(path, encoding='utf-8').read()
    depth = path.count('/')                      # 0 = index.html, 1 = projects/x.html
    src = re.sub(r'<a class="lang"[^>]*>[^<]*</a>', '', src)
    src = re.sub(r'<link rel="alternate" hreflang="[^"]*" href="[^"]*">\n?', '', src)
    s = src.replace('<html lang="he" dir="rtl">', '<html lang="en" dir="ltr">', 1)
    s = s.replace('content="he_IL"', 'content="en_US"')
    # one level deeper: shared assets get one more "../"; pages inside /en/ keep their relative links
    if depth == 0:
        s = re.sub(r'((?:href|src|poster|data-src|data-anim|data-desktop|data-phone)=")(' + ASSET + ')', r'\1../\2', s)
        s = re.sub(r'(srcset="[^"]*")', lambda m: re.sub(r'(^srcset="|, )(img/)', r'\1../\2', m.group(1)), s)
    else:
        s = re.sub(r'((?:href|src|poster|data-src|data-anim|data-desktop|data-phone)=")\.\./(' + ASSET + ')', r'\1../../\2', s)
        s = re.sub(r'(srcset="[^"]*")', lambda m: m.group(1).replace('../img/', '../../img/'), s)
    # canonical / og:url / hreflang
    page = '' if path == 'index.html' else path
    s = re.sub(r'(<link rel="canonical" href=")[^"]*', r'\1' + SITE + '/en/' + page, s)
    s = re.sub(r'(<meta property="og:url" content=")[^"]*', r'\1' + SITE + '/en/' + page, s)
    alt = (f'<link rel="alternate" hreflang="he" href="{SITE}/{page}">'
           f'<link rel="alternate" hreflang="en" href="{SITE}/en/{page}">')
    s = s.replace('<link rel="preconnect"', alt + '\n<link rel="preconnect"', 1)
    # language switch: back to the same page in Hebrew
    he_href = ('../' if depth == 0 else '../../') + path
    s = s.replace('</nav>', f'<a class="lang" href="{he_href}" hreflang="he" lang="he">עב</a></nav>', 1)
    # direction-dependent glyphs: card chevrons point right, prev/next arrows swap
    s = s.replace('points="14.5 5 7.5 12 14.5 19"', 'points="9.5 5 16.5 12 9.5 19"')
    s = s.replace('<span class="pn-a" aria-hidden="true">→</span>', '<span class="pn-a" aria-hidden="true">←</span>', 1)
    s = re.sub(r'(class="pn-next".*?<span class="pn-a" aria-hidden="true">)←', r'\1→', s, count=1, flags=re.S)
    # slides are composed left-to-right with row-reverse for Hebrew reading order; English reads the natural way
    s = s.replace('flex-direction:row-reverse', 'flex-direction:row')
    # lamp: "before" should come first when reading left to right -> swap the two pressed/unpressed groups
    if path.endswith('lamp.html'):
        g1 = {'left:702px;top:154px': 'left:277px;top:154px', 'left:617px;top:100px': 'left:196px;top:100px',
              'left:798px;top:98px': 'left:376px;top:98px', 'left:662px;top:352px;width:256px': 'left:237px;top:352px;width:256px'}
        g2 = {'left:277px;top:154px': 'left:702px;top:154px', 'left:196px;top:98px': 'left:617px;top:98px',
              'left:376px;top:96px': 'left:798px;top:96px', 'left:237px;top:352px;width:262px': 'left:662px;top:352px;width:262px'}
        allm = {**g1, **g2}
        s = re.sub('|'.join(re.escape(k) for k in allm), lambda m: allm[m.group(0)], s)
        # the phone layout lists "before" second as well
        s = s.replace('<figure class="fig cut"><img src="../../img/lamp-before', '<figure class="fig cut" style="order:-1"><img src="../../img/lamp-before', 1)
    # contact extras
    s = s.replace('class="copy-btn"', 'class="copy-btn" data-done="Copied"')
    s = s.replace('download="משה בריח.vcf"', 'download="Moshe Bariach.vcf"').replace('files/moshe-bariach.vcf', 'files/moshe-bariach-en.vcf')
    s = re.sub(r'files/portfolio-(desktop|phone)\.pdf', r'files/portfolio-en-\1.pdf', s)
    s = s.replace('download="תיק עבודות – משה בריח (מחשב).pdf"', 'download="Moshe Bariach – Portfolio (desktop).pdf"')
    # English runs longer than Hebrew: in the fixed desktop slides, push text in the side panel down where it would overlap
    anchor = "st.style.transform='none';st.style.height='1080px';"
    if anchor in s:
        s = s.replace(anchor, anchor + REFLOW, 1)
    s = translate(s)
    dst = os.path.join('en', path)
    os.makedirs(os.path.dirname(dst) or 'en', exist_ok=True)
    open(dst, 'w', encoding='utf-8').write(s)

def add_switch_to_hebrew(path):
    """Hebrew page -> link to its English twin (idempotent)."""
    s = open(path, encoding='utf-8').read()
    depth = path.count('/')
    page = '' if path == 'index.html' else path
    en_href = ('en/' if depth == 0 else '../en/') + path
    s = re.sub(r'<a class="lang"[^>]*>[^<]*</a>', '', s)
    s = s.replace('</nav>', f'<a class="lang" href="{en_href}" hreflang="en" lang="en">EN</a></nav>', 1)
    s = re.sub(r'<link rel="alternate" hreflang="[^"]*" href="[^"]*">', '', s)
    s = s.replace('<link rel="preconnect"', f'<link rel="alternate" hreflang="he" href="{SITE}/{page}"><link rel="alternate" hreflang="en" href="{SITE}/en/{page}">\n<link rel="preconnect"', 1)
    s = s.replace('\n\n<link rel="preconnect"', '\n<link rel="preconnect"')
    s = re.sub(r'\n(?:[ \t]*\n)+(?=<link rel="alternate")', '\n', s)   # no blank lines piling up on each build
    open(path, 'w', encoding='utf-8').write(s)

import hashlib, os
def bust(path):
    s = open(path, encoding='utf-8').read()
    for css in ('style.css', 'slides.css', 'js/pager.js'):
        h = hashlib.sha1(open(css, 'rb').read()).hexdigest()[:8]
        s = re.sub(re.escape(css) + r'\?v=[0-9a-f]+', f'{css}?v={h}', s)
    open(path, 'w', encoding='utf-8').write(s)

pages = ['index.html'] + sorted(p for p in glob.glob('projects/*.html') if not p.endswith('more.html'))
for p in pages:
    bust(p)
    add_switch_to_hebrew(p)
    build(p)
# downloadable files (portfolio PDFs, diploma, contact cards) get a version tag, so a browser that kept an
# old copy fetches the new one after every rebuild
def bust_files(path):
    s = open(path, encoding='utf-8').read(); d = os.path.dirname(path)
    def rep(m):
        f = os.path.normpath(os.path.join(d, m.group(1)))
        return m.group(1) + '?v=' + hashlib.sha1(open(f, 'rb').read()).hexdigest()[:8] if os.path.exists(f) else m.group(0)
    s2 = re.sub(r'((?:\.\./)*files/[\w.-]+\.(?:pdf|vcf))(?:\?v=[0-9a-f]+)?', rep, s)
    if s2 != s: open(path, 'w', encoding='utf-8').write(s2)
for p in pages + ['en/' + p for p in pages]:
    bust_files(p)
if missing:
    print('MISSING translations:'); [print(' ', repr(m)) for m in sorted(missing)]; sys.exit(1)
print('built', len(pages), 'English pages')
