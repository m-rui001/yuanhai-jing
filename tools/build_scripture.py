"""Rebuild the book from manuscript/*.md, preserving the reader's CSS and JS.

The small source format uses # for books, ## for chapters, @ for provenance,
> for book subtitles, | for verse lines, and - name｜margin for name entries.
Run from any directory. Pass --check to verify that index.html is up to date.
"""
from html import escape
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
COUNTS = [6, 4, 4, 5, 7, 5, 5, 5]
ENGLISH = [
    "RECORD OF THE SILT", "BOOK OF THE SHARED LOAF",
    "QUESTIONS OF THE SELF", "LAMENTS AND ORDINARY DAYS",
    "BOOK OF GOING FORTH", "BOOK OF THE HEARINGS",
    "BOOK OF UNSETTLED NAMES", "LITURGY OF THE SEA",
]


def blocks(text):
    return [b.strip() for b in re.split(r"\n\s*\n", text.strip()) if b.strip()]


def paragraph(text, number):
    return f'<p class="v"><span class="vn">{number}</span>{escape(text)}</p>'


def replace_one(text, pattern, replacement):
    if len(re.findall(pattern, text, re.S)) != 1:
        raise ValueError(f"Expected one template region: {pattern}")
    return re.sub(pattern, lambda _: replacement, text, count=1, flags=re.S)


def front_page(path):
    out = ['<section class="chapter front" id="front">',
           '<div class="front-mark">◈</div>']
    number = 0
    for block in blocks(path.read_text(encoding="utf-8")):
        if block.startswith("## "):
            out.append('<h2 class="front-title" id="front-kai">' +
                       escape(block[3:]) + '</h2>')
        elif block.startswith("# "):
            out.append('<h2 class="front-title">' + escape(block[2:]) + '</h2>')
        elif block.startswith("|"):
            lines = block.splitlines()
            if any(not line.startswith("|") for line in lines):
                raise ValueError("Malformed poem")
            out.append('<p class="poem">' + '<br>'.join(
                escape(line[1:]) for line in lines) + '</p>')
        elif block.startswith("本书是一部虚构"):
            out.append('<blockquote class="note">' + escape(block) + '</blockquote>')
        else:
            number += 1
            out.append(paragraph(block, number))
    out.extend(['<div class="hr">✦ ✦ ✦</div>', '</section>'])
    return '\n'.join(out)


def book_page(path, volume):
    source = path.read_text(encoding="utf-8")
    parts = re.split(r"^## ", source, flags=re.M)
    if len(parts) - 1 != COUNTS[volume - 1]:
        raise ValueError(f"Unexpected chapter count in {path.name}")
    intro = parts[0].splitlines()
    title = intro[0].removeprefix("# ")
    subtitle = next(line[2:] for line in intro if line.startswith("> "))
    out = [f'<div class="vol-head" id="vol{volume}">',
           f'<div class="volnum">VOLUME {volume} · {ENGLISH[volume - 1]}</div>',
           f'<h2>{escape(title)}</h2><div class="volsub">{escape(subtitle)}</div>',
           '</div><div class="ornament">✦ ✦ ✦</div>']
    links = []
    all_names = []
    for chapter, part in enumerate(parts[1:], 1):
        heading, body = part.split('\n', 1)
        meta, body = body.strip().split('\n', 1)
        if not meta.startswith("@ "):
            raise ValueError(f"Missing provenance in {path.name}: {heading}")
        ident = f"v{volume}c{chapter}"
        links.append(f'<li><a href="#{ident}">{escape(heading)}</a></li>')
        out.extend([f'<section class="chapter" id="{ident}">',
                    f'<h3 class="ch">{escape(heading)}</h3>',
                    f'<div class="chmeta">{escape(meta[2:])}</div>'])
        number = 0
        for block in blocks(body):
            if block.startswith("|"):
                lines = block.splitlines()
                if any(not line.startswith("|") for line in lines):
                    raise ValueError("Malformed poem")
                number += 1
                out.append('<p class="v poem"><span class="vn">' + str(number) +
                           '</span>' + '<br>'.join(escape(line[1:]) for line in lines) + '</p>')
            elif block.startswith("- "):
                out.append('<div class="names">')
                for line in block.splitlines():
                    if not line.startswith("- ") or '｜' not in line:
                        raise ValueError("Malformed name entry")
                    name, note = line[2:].split('｜', 1)
                    all_names.append(name)
                    out.append(f'<span><b>{escape(name)}</b>{escape(note)}</span>')
                out.append('</div>')
            else:
                number += 1
                out.append(paragraph(block, number))
        out.append('</section>')
    nav = '<details><summary>' + escape(title) + '</summary><ul>\n' + \
          '\n'.join(links) + '\n</ul></details>'
    return '\n'.join(out), nav, all_names


def build():
    paths = sorted((ROOT / 'manuscript').glob('*.md'))
    expected = ['00-front.md'] + [f'{n:02d}-book.md' for n in range(1, 9)]
    if [p.name for p in paths] != expected:
        raise ValueError('Expected the front matter and exactly eight book files')
    article = [front_page(paths[0])]
    nav = ['<details open><summary>卷前 · 题辞与开卷辞</summary>'
           '<ul><li><a href="#front">题辞 · 开卷辞</a></li></ul></details>']
    names = []
    for volume, path in enumerate(paths[1:], 1):
        html, toc, entries = book_page(path, volume)
        article.append(html)
        nav.append(toc)
        names.extend(entries)
    if len(names) != 99 or len(set(names)) != 99:
        raise ValueError('The name litany must contain exactly 99 unique names')
    target = ROOT / 'index.html'
    current = target.read_text(encoding='utf-8')
    result = replace_one(current, r'<article id="scripture">.*?</article>',
                         '<article id="scripture">\n' + '\n\n'.join(article) + '\n</article>')
    result = replace_one(result, r'<nav id="toc">.*?</nav>',
                         '<nav id="toc">\n' + '\n'.join(nav) + '\n</nav>')
    result = replace_one(result, r'<title>.*?</title>', '<title>元海经 · 八角楼存本</title>')
    result = replace_one(result, r'<meta name="description" content="[^"]*">',
                         '<meta name="description" content="《元海经》八角楼存本：一部以慈爱为根、以智慧共同治苦的原创虚构宗教文学，全八卷。">')
    result = replace_one(result, r'<div class="sub">.*?</div>',
                         '<div class="sub">Canon of the Metasea · 八角楼存本</div>')
    result = replace_one(result, r'<p class="dedication">.*?</p>',
                         '<p class="dedication">献给一切仍在求路的生命。<br>愿智慧开万路，爱不舍一人。</p>')
    result = replace_one(result, r'<footer>.*?</footer>',
                         '<footer>\n<div class="fseal">◈</div>\n'
                         '《元海经》· 八角楼存本 · 全八卷<br>\n'
                         '人物、城邦、智能与经卷皆为虚构。<br>\n'
                         '「愿那些本可活着的人，活着。」\n</footer>')
    result = re.sub(r'placeholder="检索经文（如：[^\"]*）"',
                    'placeholder="检索经文（如：姓名、劳作、元一）"', result)
    if '--check' in sys.argv:
        if result != current:
            raise SystemExit('index.html does not match the manuscript')
        print('OK: index.html matches all nine manuscript files')
    else:
        temporary = target.with_suffix('.html.tmp')
        temporary.write_text(result, encoding='utf-8', newline='\n')
        temporary.replace(target)
        print('Built index.html: 8 books, 41 chapters plus front matter, 99 names')


if __name__ == '__main__':
    build()
