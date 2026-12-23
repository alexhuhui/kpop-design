"""Builds the writing pages: writing.html (the list), privileged/, txt-bank/ and natural-causes/.

Run from the repo root, on the machine that holds the source folders:
    python scripts/build-writing.py "C:/Users/AFFAN/Documents/Writing"

Needs python-docx and Pillow (pip install python-docx pillow). This is a dev tool only.
The pages it writes are plain static HTML with no dependency, and they are committed,
because the Pages workflow does not run Python.

Privileged: reads Privileged/Episodes/Ep. NN - Title/Ep. NN - Title.docx.
Natural Causes: reads Natural Causes/Natural Causes - Full Draft.docx (one screenplay),
           and a poster from Natural Causes/Poster.png if it is there.
Writing:   writing.html lists every title in WORKS. A new title = one WORKS entry.
TXT Bank:  reads TXT Bank/Episodes/Ep. NN - Title/*.docx, up to TXTBANK_THROUGH.
           To release an episode, raise that number and rebuild. An episode that also
           has PNG slides keeps them on a second page (1080px JPEGs).
"""
import sys, os, re, glob, html
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from PIL import Image

DOCS = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser('~/Documents/Writing')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CREDIT = 'design by ALEX ANAKONDAK'
TXTBANK_THROUGH = 4   # last TXT Bank episode shown on the site
TXTBANK_TITLES = {12: '9:30'}   # a Windows folder name can't hold a colon

# The Writing page, newest first. One entry per title: (folder, kind, title, line, link text).
WORKS = [
    ('natural-causes', 'MOVIE', 'Natural Causes',
     'A TXT dark-comedy slasher. Five friends, one lake house, one very patient man in a mask.',
     'READ THE SCREENPLAY'),
    ('privileged', 'SCREENPLAY', 'Privileged',
     'A TXT corporate comedy-drama. Kai is the lawyer both families trust.', 'READ THE SCRIPTS'),
    ('txt-bank', 'SITCOM', 'TXT Bank',
     'A TXT mockumentary sitcom set in the smallest bank branch in Seoul.', 'READ THE SCRIPTS'),
]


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
    <a href="{up}writing.html">Writing</a>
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

def script_html(path, start='TEASER', title='PRIVILEGED'):
    ps = Document(path).paragraphs
    starts = [i for i, p in enumerate(ps) if p.text.strip() == start]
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
                    cls = 'pv-title' if t == title else 'pv-card'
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


def bank_html(path):
    """The script part of a TXT Bank docx, from COLD OPEN on. [SLIDE n] tags are
    production notes from the Threads version, so they are left out."""
    ps = Document(path).paragraphs
    starts = [i for i, p in enumerate(ps) if p.text.strip() == 'COLD OPEN']
    if not starts:
        raise SystemExit(f'No COLD OPEN line in {path}')
    out, speech = [], []

    def close():
        if speech:
            out.append('<div class="pv-speech">' + ''.join(speech) + '</div>')
            speech.clear()

    for p in ps[starts[-1]:]:
        t = p.text.strip()
        if not t or re.fullmatch(r'\[SLIDE \d+\]', t):
            continue
        e = esc(t)
        ind = p.paragraph_format.left_indent
        if ind == 2011680:
            close()
            speech.append(f'<p class="pv-name">{e}</p>')
        elif ind == 1463040:
            speech.append(f'<p class="pv-paren">{e}</p>')
        elif ind == 914400:
            speech.append(f'<p class="pv-line">{e}</p>')
        else:
            close()
            if t == 'COLD OPEN':
                out.append(f'<h2 class="pv-act">{e}</h2>')
            elif t == 'TITLE CARD: TXT BANK':
                out.append('<p class="pv-title">TXT BANK</p>')
            elif t.startswith("KAI'S MINUTES"):
                out.append(f'<p class="pv-text">{e}</p>')
            elif p.alignment in (WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.RIGHT):
                card = re.sub(r'^(TITLE|END) CARD: ', '', t)
                out.append(f'<p class="pv-card">{esc(card)}</p>')
            elif t.startswith(('INT.', 'EXT.', 'INT/EXT')):
                out.append(f'<h3 class="pv-scene">{e}</h3>')
            else:
                out.append(f'<p class="pv-action">{e}</p>')
    close()
    return '\n'.join(out)


def slides_page(dst, n, title, pngs):
    """The original Threads slides of an episode, kept as epNN-slides.html."""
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
    back = f'<p class="alt"><a href="ep{n:02d}.html">Read it as a script</a></p>'
    body = (f'<article class="slides">\n<p class="kicker">TXT Bank · Episode {n:02d} · {len(pngs)} slides</p>\n'
            f'<h1 class="ep-title">{esc(title)}</h1>\n{back}\n' + '\n'.join(imgs) + f'\n{back}\n</article>')
    with open(os.path.join(dst, f'ep{n:02d}-slides.html'), 'w', encoding='utf-8') as f:
        f.write(page(f'TXT Bank Ep. {n:02d} - {title} (slides)', body))


def build_txtbank():
    base = os.path.join(DOCS, 'TXT Bank')
    dst = os.path.join(ROOT, 'txt-bank')
    os.makedirs(os.path.join(dst, 'img'), exist_ok=True)
    eps = []
    for n, title, d in ep_dirs(os.path.join(base, 'Episodes')):
        docx = [f for f in glob.glob(os.path.join(d, '*.docx')) if not os.path.basename(f).startswith('~$')]
        if n <= TXTBANK_THROUGH and docx:
            pngs = sorted(glob.glob(os.path.join(d, '*.png')), key=slide_key)
            eps.append((n, TXTBANK_TITLES.get(n, title), docx[0], pngs))
    for i, (n, title, src, pngs) in enumerate(eps):
        name = lambda k: f'ep{eps[k][0]:02d}.html'
        label = lambda k: f'Ep. {eps[k][0]:02d}'
        prev = (name(i - 1), label(i - 1)) if i > 0 else None
        nxt = (name(i + 1), label(i + 1)) if i + 1 < len(eps) else None
        alt = ''
        if pngs:
            slides_page(dst, n, title, pngs)
            alt = f'<p class="alt"><a href="ep{n:02d}-slides.html">See the original slides</a></p>\n'
        body = (f'<article class="script bank">\n<p class="kicker">TXT Bank · Episode {n:02d}</p>\n'
                f'<h1 class="ep-title">{esc(title)}</h1>\n{alt}{nav(prev, nxt)}\n'
                f'{bank_html(src)}\n{nav(prev, nxt)}\n</article>')
        with open(os.path.join(dst, f'ep{n:02d}.html'), 'w', encoding='utf-8') as f:
            f.write(page(f'TXT Bank Ep. {n:02d} - {title}', body))
    poster = os.path.join(base, 'TV Show Poster.png')
    cover = ''
    if os.path.exists(poster):
        to_jpg(poster, os.path.join(dst, 'img', 'poster.jpg'))
        cover = '<img class="cover__poster" src="img/poster.jpg" alt="TXT Bank poster">\n'
    items = '\n'.join(f'<li><a href="ep{n:02d}.html"><span class="num">{n:02d}</span>{esc(t)}</a></li>'
                      for n, t, _, _ in eps)
    body = (f'<section class="cover">\n{cover}<p class="kicker">A TXT mockumentary sitcom · screenplay</p>\n'
            '<h1 class="cover__title">TXT Bank</h1>\n'
            '<p class="cover__line">THURSDAYS 9PM · MOA TV</p>\n'
            f'</section>\n<ol class="eps">\n{items}\n</ol>')
    with open(os.path.join(dst, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(page('TXT Bank', body, desc='TXT Bank, a TXT mockumentary sitcom in scripts'))
    print(f'txt-bank: {len(eps)} episodes')


# ---------- Natural Causes ----------

def build_natural_causes():
    base = os.path.join(DOCS, 'Natural Causes')
    dst = os.path.join(ROOT, 'natural-causes')
    os.makedirs(dst, exist_ok=True)
    src = os.path.join(base, 'Natural Causes - Full Draft.docx')
    poster = os.path.join(base, 'Poster.png')
    cover = ''
    if os.path.exists(poster):
        to_jpg(poster, os.path.join(dst, 'poster.jpg'))
        w, h = Image.open(poster).size
        cover = (f'<img class="cover__poster" src="poster.jpg" width="1080" height="{round(h*1080/w)}" '
                 'alt="Natural Causes poster">\n')
    body = (f'<section class="cover">\n{cover}<p class="kicker">A TXT dark-comedy slasher · screenplay</p>\n'
            '<h1 class="cover__title">Natural Causes</h1>\n'
            '<p class="cover__line">Five friends. One lake house. One very patient man in a mask.</p>\n'
            '</section>\n'
            '<article class="script">\n'
            f'{script_html(src, start="COLD OPEN", title="NATURAL CAUSES")}\n</article>')
    with open(os.path.join(dst, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(page('Natural Causes', body, desc='Natural Causes, a TXT dark-comedy slasher screenplay'))
    print('natural-causes: 1 screenplay')


# ---------- Writing (the list) ----------

def build_writing_index():
    doors = ''.join(
        f'    <a class="door" href="{d}/index.html">\n'
        f'      <span class="door__no">{k}</span>\n'
        f'      <h2 class="door__name">{esc(t)}</h2>\n'
        f'      <p class="door__what">{esc(line)}</p>\n'
        f'      <span class="door__go">{go} &rarr;</span>\n'
        '    </a>\n' for d, k, t, line, go in WORKS)
    body = ('<header class="home__head">\n  <p class="kicker">Writing</p>\n'
            '  <h1 class="home__name">Writing</h1>\n'
            '  <p class="home__line">Screenplays and scripts, all starring TXT. Newest first.</p>\n'
            f'</header>\n<div class="doors">\n{doors}</div>')
    with open(os.path.join(ROOT, 'writing.html'), 'w', encoding='utf-8') as f:
        f.write(page('Writing', body, depth=0, reader=False,
                     desc='Writing by Alex Works: TXT screenplays and scripts'))
    print(f'writing: {len(WORKS)} titles')


if __name__ == '__main__':
    build_writing_index()
    build_privileged()
    build_txtbank()
    build_natural_causes()
