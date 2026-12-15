"""Builds the writing pages: privileged/ (script reader) and txt-bank/ (slide reader).

Run from the repo root, on the machine that holds the source folders:
    python scripts/build-writing.py "C:/Users/AFFAN/Documents"

Needs python-docx and Pillow (pip install python-docx pillow). This is a dev tool only.
The pages it writes are plain static HTML with no dependency, and they are committed,
because the Pages workflow does not run Python.

Privileged: reads Privileged/Episodes/Ep. NN - Title/Ep. NN - Title.docx.
TXT Bank:  reads TXT Bank/Episodes/Ep. NN - Title/*.png. An episode with no PNG is
           not posted yet, so it is left out. Slides become 1080px JPEGs.
"""
import sys, os, re, glob, html
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from PIL import Image

DOCS = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser('~/Documents')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CREDIT = 'design by ALEX ANAKONDAK'


def esc(t):
    return html.escape(t, quote=False)


def page(title, body, depth=1, reader=True, desc=''):
    up = '../' * depth
    cls = ' class="reader"' if reader else ''
    toggle = ('<button class="theme" type="button" id="theme" aria-pressed="false">Light</button>'
              if reader else '')
    return f'''<!doctype html>
<html lang="en"{cls}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · Alex Works</title>
<meta name="description" content="{esc(desc or title)}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%23C8302A'/%3E%3Ctext x='16' y='23' font-family='Georgia,serif' font-size='18' font-weight='700' fill='%23F2EEE4' text-anchor='middle'%3EA%3C/text%3E%3C/svg%3E">
<link rel="stylesheet" href="{up}works.css">
<script src="{up}works.js" defer></script>
</head>
<body>
<header class="bar">
  <a class="bar__home" href="{up}index.html">Alex Works</a>
  <nav class="bar__nav" aria-label="Sections">
    <a href="{up}designs.html">Designs</a>
    <a href="{up}privileged/index.html">Privileged</a>
    <a href="{up}txt-bank/index.html">TXT Bank</a>
  </nav>
  {toggle}
</header>
<main>
{body}
</main>
<footer class="foot">{CREDIT}</footer>
</body>
</html>
'''


def nav(prev, nxt):
    p = f'<a href="{prev[0]}">&larr; {esc(prev[1])}</a>' if prev else '<span></span>'
    n = f'<a href="{nxt[0]}">{esc(nxt[1])} &rarr;</a>' if nxt else '<span></span>'
    return f'<nav class="pager" aria-label="Episodes">{p}<a href="index.html">All episodes</a>{n}</nav>'


def ep_dirs(base):
    out = []
    for d in sorted(glob.glob(os.path.join(base, 'Ep. * - *'))):
        m = re.match(r'Ep\. (\d+) - (.+)$', os.path.basename(d))
        if m:
            out.append((int(m.group(1)), m.group(2), d))
    return out


# ---------- Privileged ----------

def script_html(path):
    ps = Document(path).paragraphs
    starts = [i for i, p in enumerate(ps) if p.text.strip() == 'TEASER']
    ps = ps[starts[0]:] if starts else ps
    out, speech, first_act = [], None, True

    def close():
        nonlocal speech
        if speech:
            cls = 'pv-speech pv-aside' if speech[1] else 'pv-speech'
            out.append(f'<div class="{cls}">' + ''.join(speech[0]) + '</div>')
        speech = None

    for p in ps:
        t = p.text.strip()
        if not t:
            continue
        e = esc(t)
        ind = p.paragraph_format.left_indent
        bold = any(r.bold for r in p.runs if r.text.strip())
        if ind == 2011680:
            close()
            speech = [[f'<p class="pv-name">{e}</p>'], False]
        elif ind == 1463040:
            speech = speech or [[], False]
            if t.lower() == '(to us)':
                speech[1] = True
            speech[0].append(f'<p class="pv-paren">{e}</p>')
        elif ind == 914400:
            speech = speech or [[], False]
            speech[0].append(f'<p class="pv-line">{e}</p>')
        else:
            close()
            if p.alignment == WD_ALIGN_PARAGRAPH.CENTER:
                if any(r.underline for r in p.runs):
                    if not first_act:
                        out.append('<hr>')
                    first_act = False
                    out.append(f'<h2 class="pv-act">{e}</h2>')
                elif t.upper().startswith('TEXT:'):
                    out.append(f'<p class="pv-text">{e}</p>')
                else:
                    cls = 'pv-title' if t == 'PRIVILEGED' else 'pv-card'
                    out.append(f'<p class="{cls}">{e}</p>')
            elif bold and t.startswith(('INT.', 'EXT.', 'INT/EXT')):
                out.append(f'<h3 class="pv-scene">{e}</h3>')
            elif t.upper().startswith('TEXT:'):
                out.append(f'<p class="pv-text">{e}</p>')
            else:
                out.append(f'<p class="pv-action">{e}</p>')
    close()
    return '\n'.join(out)


POSTER_CYCLE = ['soobin', 'yeonjun', 'beomgyu', 'taehyun', 'kai']
POSTER_NAMES = {'soobin': 'Choi Soobin', 'yeonjun': 'Choi Yeonjun', 'beomgyu': 'Choi Beomgyu',
                'taehyun': 'Kang Taehyun', 'kai': 'Huening Kai'}


def poster(dst, who, cls='poster'):
    # Kai is the series cover; episodes cycle Soobin, Yeonjun, Beomgyu, Taehyun, Kai.
    if not os.path.exists(os.path.join(dst, 'posters', f'{who}.jpg')):
        return ''
    return (f'<img class="{cls}" src="posters/{who}.jpg" width="1080" height="1350" '
            f'alt="Privileged poster: {POSTER_NAMES[who]}">\n')


def build_privileged():
    dst = os.path.join(ROOT, 'privileged')
    os.makedirs(dst, exist_ok=True)
    eps = []
    for n, title, d in ep_dirs(os.path.join(DOCS, 'Privileged', 'Episodes')):
        docx = [f for f in glob.glob(os.path.join(d, '*.docx')) if not os.path.basename(f).startswith('~$')]
        if docx:
            eps.append((n, title, docx[0]))
    for i, (n, title, src) in enumerate(eps):
        name = lambda k: f'ep{eps[k][0]:02d}.html'
        label = lambda k: f'Ep. {eps[k][0]:02d}'
        prev = (name(i - 1), label(i - 1)) if i > 0 else None
        nxt = (name(i + 1), label(i + 1)) if i + 1 < len(eps) else None
        body = (f'<article class="script">\n<p class="kicker">Privileged · Episode {n:02d}</p>\n'
                f'<h1 class="ep-title">{esc(title)}</h1>\n'
                + poster(dst, POSTER_CYCLE[(n - 1) % 5]) +
                f'{nav(prev, nxt)}\n{script_html(src)}\n{nav(prev, nxt)}\n</article>')
        with open(os.path.join(dst, f'ep{n:02d}.html'), 'w', encoding='utf-8') as f:
            f.write(page(f'Privileged Ep. {n:02d} - {title}', body))
    items = '\n'.join(f'<li><a href="ep{n:02d}.html"><span class="num">{n:02d}</span>{esc(t)}</a></li>'
                      for n, t, _ in eps)
    body = ('<section class="cover">\n' + poster(dst, 'kai', 'cover__poster') + '<p class="kicker">A TXT corporate comedy-drama · screenplay</p>\n'
            '<h1 class="cover__title">PRIVILEGED</h1>\n'
            '<p class="cover__line">Huening Kai is the lawyer both families trust. That is the problem.</p>\n'
            f'</section>\n<ol class="eps">\n{items}\n</ol>')
    with open(os.path.join(dst, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(page('Privileged', body, desc='Privileged, a TXT screenplay in 29 episodes'))
    print(f'privileged: {len(eps)} episodes')


# ---------- TXT Bank ----------

def slide_key(path):
    m = re.findall(r'\d+', os.path.basename(path))
    return int(m[-1]) if m else 0


def to_jpg(src, out):
    if os.path.exists(out) and os.path.getmtime(out) >= os.path.getmtime(src):
        return
    im = Image.open(src).convert('RGB')
    if im.width > 1080:
        im = im.resize((1080, round(im.height * 1080 / im.width)), Image.LANCZOS)
    im.save(out, 'JPEG', quality=85, optimize=True, progressive=True)


def build_txtbank():
    base = os.path.join(DOCS, 'TXT Bank')
    dst = os.path.join(ROOT, 'txt-bank')
    os.makedirs(os.path.join(dst, 'img'), exist_ok=True)
    eps = []
    for n, title, d in ep_dirs(os.path.join(base, 'Episodes')):
        pngs = sorted(glob.glob(os.path.join(d, '*.png')), key=slide_key)
        if pngs:
            eps.append((n, title, pngs))
    for i, (n, title, pngs) in enumerate(eps):
        folder = os.path.join(dst, 'img', f'ep{n:02d}')
        os.makedirs(folder, exist_ok=True)
        imgs = []
        for k, src in enumerate(pngs, 1):
            to_jpg(src, os.path.join(folder, f'{k:02d}.jpg'))
            im = Image.open(src)
            lazy = '' if k == 1 else ' loading="lazy"'
            imgs.append(f'<img src="img/ep{n:02d}/{k:02d}.jpg" width="{min(im.width,1080)}" '
                        f'height="{round(im.height*min(im.width,1080)/im.width)}" '
                        f'alt="Ep. {n:02d} slide {k} of {len(pngs)}"{lazy} decoding="async">')
        name = lambda k: f'ep{eps[k][0]:02d}.html'
        label = lambda k: f'Ep. {eps[k][0]:02d}'
        prev = (name(i - 1), label(i - 1)) if i > 0 else None
        nxt = (name(i + 1), label(i + 1)) if i + 1 < len(eps) else None
        body = (f'<article class="slides">\n<p class="kicker">TXT Bank · Episode {n:02d} · {len(pngs)} slides</p>\n'
                f'<h1 class="ep-title">{esc(title)}</h1>\n{nav(prev, nxt)}\n'
                + '\n'.join(imgs) + f'\n{nav(prev, nxt)}\n</article>')
        with open(os.path.join(dst, f'ep{n:02d}.html'), 'w', encoding='utf-8') as f:
            f.write(page(f'TXT Bank Ep. {n:02d} - {title}', body))
    poster = os.path.join(base, 'TV Show Poster.png')
    cover = ''
    if os.path.exists(poster):
        to_jpg(poster, os.path.join(dst, 'img', 'poster.jpg'))
        cover = '<img class="cover__poster" src="img/poster.jpg" alt="TXT Bank poster">\n'
    items = '\n'.join(f'<li><a href="ep{n:02d}.html"><span class="num">{n:02d}</span>{esc(t)}</a></li>'
                      for n, t, _ in eps)
    body = (f'<section class="cover">\n{cover}<p class="kicker">A TXT mockumentary microdrama · posted on Threads</p>\n'
            '<h1 class="cover__title">TXT Bank</h1>\n'
            '<p class="cover__line">THURSDAYS 9PM · MOA TV</p>\n'
            f'</section>\n<ol class="eps">\n{items}\n</ol>')
    with open(os.path.join(dst, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(page('TXT Bank', body, desc='TXT Bank, a TXT microdrama told in slides'))
    print(f'txt-bank: {len(eps)} episodes')


if __name__ == '__main__':
    build_privileged()
    build_txtbank()
