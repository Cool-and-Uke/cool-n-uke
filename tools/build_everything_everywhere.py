#!/usr/bin/env python3
"""Build uploads/everything_everywhere.pdf: every song from every songbook, once, A to Z.

Run from anywhere:  python3 tools/build_everything_everywhere.py

Needs (Linux): poppler-utils (pdfinfo, pdftotext, pdfseparate, pdfunite, pdftoppm),
ghostscript, tesseract-ocr and chromium. Re-run it whenever a songbook PDF changes.

How it works:
  * Each songbook page holds one song; its title is the first "Title - Artist" line.
    Pages with no text layer are read with OCR.
  * Songs are matched by title (case, punctuation and quote style ignored).
  * When a song is in several books, the copy kept is one with searchable text,
    preferring the books in the order of BOOKS below.
  * A cover (from the home page banner) and a contents list are made with Chromium,
    then everything is joined and passed through Ghostscript, which merges the fonts
    and drawings the pages share (without it the file is hundreds of MB) and adds
    A-Z bookmarks for every song and clickable links in the contents.
"""
import datetime
import html
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOADS = os.path.join(REPO, 'uploads')
OUTPUT = os.path.join(UPLOADS, 'everything_everywhere.pdf')
TITLE = 'Everything Everywhere'

# Songbooks in order of preference for duplicate songs (first wins), with the
# pages that are not songs (covers).
BOOKS = [
    ('cau_greatest_hits_part_1_-_a_to_m_2024_second_issue.pdf', 'Greatest Hits 2013 to 2024 (Part 1)', {1}),
    ('cau_greatest_hits_part_2_-_n_to_y_2024_second_issue.pdf', 'Greatest Hits 2013 to 2024 (Part 2)', set()),
    ('book_5_-_ive_started_so_ill_finish.pdf', "I've Started So I'll Finish", set()),
    ('book_3_songs_for_social_distancing.pdf', 'Songs for Social Distancing', {1}),
    ('book_2_-_this_is_your_music.pdf', 'This Is Your Music', {1}),
    ('songs-to-learn-and-spoil-1.2.pdf', 'Songs to Learn and Spoil', {1}),
]

# Pages whose title line the automatic reading gets wrong: (file, page) -> "Song - Artist".
TITLE_FIXES = {
    ('book_2_-_this_is_your_music.pdf', 16): 'Hot Tamales "They\'re Red Hot"',
    ('book_2_-_this_is_your_music.pdf', 24): 'Lady Madonna - Beatles',
    ('cau_greatest_hits_part_1_-_a_to_m_2024_second_issue.pdf', 65): 'Lady Madonna - Beatles',
    ('book_3_songs_for_social_distancing.pdf', 56): 'You and Me (Were Meant to be Together) - Paul Heaton and Jacqui Abbott',
    ('songs-to-learn-and-spoil-1.2.pdf', 49): 'Mack the Knife',
}

DASH = r'\s[-–—]\s|[-–—]\s|\s[-–—]'
CONTENTS_PER_COLUMN = 50
CONTENTS_COLUMNS = 2


def run(*cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw).stdout


def page_count(pdf):
    return int(re.search(r'Pages:\s+(\d+)', run('pdfinfo', pdf)).group(1))


def title_from_text(lines):
    for line in lines[:12]:
        if (re.search(DASH, line) and len(line) < 95 and re.match(r'[A-Z0-9]', line)
                and not line.startswith(('Intro', 'INTRO'))):
            return line
    return None


def title_from_ocr(pdf, page, workdir):
    # Read the top strip of the page (where the title is) at 200 dpi.
    img = os.path.join(workdir, 'ocr')
    run('pdftoppm', '-f', str(page), '-l', str(page), '-r', '200', '-gray',
        '-x', '0', '-y', '0', '-W', '1654', '-H', '330', '-png', '-singlefile', pdf, img)
    lines = [l.strip() for l in run('tesseract', img + '.png', '-', '--psm', '6').splitlines() if l.strip()]
    return next((l for l in lines[:3] if re.search(r'\s[-–—]\s', l)), lines[0] if lines else '')


def key(song):
    s = unicodedata.normalize('NFKD', song).lower().replace('&', 'and')
    s = re.sub(r"[’'`‘]", '', s)
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def read_songs(workdir):
    songs = []
    for rank, (name, label, skip) in enumerate(BOOKS):
        pdf = os.path.join(UPLOADS, name)
        for page in range(1, page_count(pdf) + 1):
            if page in skip:
                continue
            text = run('pdftotext', '-f', str(page), '-l', str(page), pdf, '-')
            has_text = bool(text.strip())
            title = (TITLE_FIXES.get((name, page))
                     or (title_from_text([l.strip() for l in text.splitlines() if l.strip()]) if has_text
                         else title_from_ocr(pdf, page, workdir)))
            if not title:
                raise SystemExit(f'No title found on {name} page {page}: add it to TITLE_FIXES')
            title = re.sub(r'\s+', ' ', title.replace('­', '')).strip()
            parts = re.split(r'\s*[-–—]\s*(?=\S)', title, maxsplit=1) if re.search(DASH, title) else [title]
            songs.append(dict(pdf=pdf, page=page, label=label, rank=(0 if has_text else 1, rank),
                              song=parts[0].strip(), artist=parts[1].strip() if len(parts) > 1 else ''))
    return songs


def choose(songs):
    best = {}
    for s in songs:
        k = key(s['song'])
        if k not in best or s['rank'] < best[k]['rank']:
            best[k] = s
    return [best[k] for k in sorted(best)]


def front_matter_html(chosen):
    fonts = os.path.join(REPO, 'assets', 'cdn2', 'fonts')
    css = f'''
@font-face {{ font-family: Bebas; src: url("file://{fonts}/Bebas/regular.ttf"); }}
@font-face {{ font-family: Lora; src: url("file://{fonts}/Lora/regular.ttf"); }}
@font-face {{ font-family: Lora; font-style: italic; src: url("file://{fonts}/Lora/italic.ttf"); }}
@page {{ size: A4; margin: 0; }}
html, body {{ margin: 0; padding: 0; }}
'''
    books = [label for _, label, _ in BOOKS]
    cover = f'''<!DOCTYPE html><html><head><meta charset="utf-8"><style>{css}
html, body {{ background: #0d0000; }}
body {{ color: #fff; width: 210mm; height: 296mm; overflow: hidden; position: relative;
        font-family: Lora, serif; text-align: center; }}
img {{ display: block; width: 190mm; margin: 14mm auto 0; }}
h1 {{ font-family: Bebas, sans-serif; font-weight: normal; color: #dab844; font-size: 70pt;
      line-height: 1; margin: 22mm 0 0; letter-spacing: 1pt; }}
.sub {{ font-size: 18pt; margin-top: 8mm; }}
.count {{ font-size: 14pt; color: #d5d5d5; margin-top: 4mm; font-style: italic; }}
.books {{ position: absolute; bottom: 16mm; left: 25mm; right: 25mm; font-size: 10pt; color: #a1a1a1; line-height: 1.6; }}
</style></head><body>
<img src="file://{UPLOADS}/cool-and-uke-front-page-mill_orig.jpg">
<h1>{html.escape(TITLE).replace(' ', '<br>', 1)}</h1>
<div class="sub">Every song from every Cool and Uke songbook</div>
<div class="count">{len(chosen)} songs, A to Z</div>
<div class="books">Collected from {html.escape(', '.join(books[:-1]))} and {html.escape(books[-1])}.
<br><br>{datetime.date.today():%B %Y}</div>
</body></html>'''

    items = []
    for s in chosen:
        artist = f' <span class="artist">{html.escape(s["artist"])}</span>' if s['artist'] else ''
        items.append(f'<li><span class="t">{html.escape(s["song"])}{artist}</span><span class="p">{s["out_page"]}</span></li>')
    per_page = CONTENTS_PER_COLUMN * CONTENTS_COLUMNS
    sections = []
    for p in range(0, len(items), per_page):
        chunk = items[p:p + per_page]
        cols = ''.join(f'<ul>{"".join(chunk[c:c + CONTENTS_PER_COLUMN])}</ul>'
                       for c in range(0, len(chunk), CONTENTS_PER_COLUMN))
        heading = 'Contents' if p == 0 else 'Contents (continued)'
        sections.append(f'<section><h2>{heading}</h2><div class="cols">{cols}</div></section>')
    contents = f'''<!DOCTYPE html><html><head><meta charset="utf-8"><style>{css}
section {{ width: 210mm; height: 297mm; box-sizing: border-box; padding: 14mm 12mm 10mm;
           page-break-after: always; overflow: hidden; }}
section:last-child {{ page-break-after: auto; }}
h2 {{ font-family: Bebas, sans-serif; font-weight: normal; font-size: 30pt; margin: 0 0 5mm; color: #2a2a2a; }}
.cols {{ display: flex; gap: 8mm; }}
ul {{ list-style: none; margin: 0; padding: 0; flex: 1; min-width: 0; }}
li {{ display: flex; font-family: Lora, serif; font-size: 8.6pt; line-height: 4.9mm; white-space: nowrap; }}
.t {{ flex: 1; overflow: hidden; text-overflow: ellipsis; }}
.artist {{ color: #777; font-style: italic; }}
.p {{ padding-left: 2mm; }}
</style></head><body>{"".join(sections)}</body></html>'''
    return cover, contents


def pdf_string(text):
    """A PDF text string that keeps curly quotes and accents (UTF-16 with byte-order mark)."""
    return '<FEFF' + text.encode('utf-16-be').hex().upper() + '>'


def contents_links(contents_pdf, chosen):
    """pdfmark links making each contents line jump to its song.

    The page numbers printed in the contents are located with pdftotext; each link
    covers its line from the start of the column to the page number.
    """
    expected = iter(chosen)
    marks = []
    xml = run('pdftotext', '-bbox', contents_pdf, '-')
    for n, page in enumerate(re.findall(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', xml, re.S)):
        width, height = float(page[0]), float(page[1])
        words = [(float(a), float(b), float(c), float(d), w) for a, b, c, d, w in
                 re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>', page[2])]
        columns = [[], []]
        for x0, y0, x1, y1, w in words:
            columns[0 if x1 < width / 2 else 1].append((x0, y0, x1, y1, w))
        for col in columns:
            if not col:
                continue
            left = min(w[0] for w in col)
            numbers = sorted((w for w in col if w[4].isdigit() and w[0] > left + 100), key=lambda w: w[1])
            for x0, y0, x1, y1, w in numbers:
                s = next(expected)
                if int(w) != s['out_page']:
                    raise SystemExit(f'Contents link check failed: found page {w} for {s["song"]}')
                rect = f'{left - 1:.1f} {height - y1 - 1:.1f} {x1 + 1:.1f} {height - y0 + 1:.1f}'
                marks.append(f'[/SrcPg {2 + n} /Rect [{rect}] /Border [0 0 0] /Page {s["out_page"]} '
                             f'/View [/XYZ null null null] /Subtype /Link /ANN pdfmark')
    if next(expected, None) is not None:
        raise SystemExit('Contents link check failed: not every song was found in the contents')
    return marks


def bookmarks(chosen):
    """pdfmark bookmarks: Contents, then the songs under collapsed A-Z letter headings."""
    marks = [f'[/Title {pdf_string("Contents")} /Page 2 /View [/XYZ null null null] /OUT pdfmark']
    groups = {}
    for s in chosen:
        first = key(s['song'])[:1].upper()
        groups.setdefault(first if first.isalpha() else '#', []).append(s)
    for letter, songs in groups.items():
        marks.append(f'[/Count -{len(songs)} /Title {pdf_string(letter)} /Page {songs[0]["out_page"]} '
                     f'/View [/XYZ null null null] /OUT pdfmark')
        for s in songs:
            title = f'{s["song"]} – {s["artist"]}' if s['artist'] else s['song']
            marks.append(f'[/Title {pdf_string(title)} /Page {s["out_page"]} /View [/XYZ null null null] /OUT pdfmark')
    marks.append(f'[/Title {pdf_string(TITLE)} /Author {pdf_string("Cool and Uke")} /DOCINFO pdfmark')
    marks.append('[/PageMode /UseOutlines /DOCVIEW pdfmark')
    return marks


def print_pdf(html_text, path):
    src = path[:-4] + '.html'
    with open(src, 'w', encoding='utf-8') as f:
        f.write(html_text)
    run('chromium', '--headless', '--disable-gpu', '--no-pdf-header-footer',
        f'--print-to-pdf={path}', f'file://{src}')


def main():
    # Snap-packaged Chromium cannot read /tmp, so work in a folder under the home directory.
    workdir = tempfile.mkdtemp(prefix='everything-everywhere-', dir=os.path.expanduser('~'))
    try:
        chosen = choose(read_songs(workdir))
        contents_pages = -(-len(chosen) // (CONTENTS_PER_COLUMN * CONTENTS_COLUMNS))
        for i, s in enumerate(chosen):
            s['out_page'] = 2 + contents_pages + i
        cover_html, contents_html = front_matter_html(chosen)

        cover_all = os.path.join(workdir, 'cover-all.pdf')
        cover = os.path.join(workdir, 'cover.pdf')
        contents = os.path.join(workdir, 'contents.pdf')
        print_pdf(cover_html, cover_all)
        run('pdfseparate', '-f', '1', '-l', '1', cover_all, cover)  # Chromium adds a spill-over page
        print_pdf(contents_html, contents)

        parts = [cover, contents]
        for s in chosen:
            part = os.path.join(workdir, f'song-{s["out_page"]:04d}.pdf')
            run('pdfseparate', '-f', str(s['page']), '-l', str(s['page']), s['pdf'], part)
            parts.append(part)
        joined = os.path.join(workdir, 'joined.pdf')
        run('pdfunite', *parts, joined)
        marks = os.path.join(workdir, 'marks.ps')
        with open(marks, 'w', encoding='ascii') as f:
            f.write('\n'.join(contents_links(contents, chosen) + bookmarks(chosen)) + '\n')
        # RGB conversion avoids an empty colour profile Ghostscript would otherwise write for the cover.
        run('gs', '-q', '-dNOPAUSE', '-dBATCH', '-dSAFER', '-sDEVICE=pdfwrite',
            '-sColorConversionStrategy=RGB', f'-sOutputFile={OUTPUT}', joined, marks)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

    print(f'{OUTPUT}: {len(chosen)} songs, {page_count(OUTPUT)} pages, {os.path.getsize(OUTPUT) / 1e6:.1f} MB')
    for s in chosen:
        print(f'  {s["out_page"]:4}  {s["song"]} - {s["artist"]}  [{s["label"]} p{s["page"]}]')


if __name__ == '__main__':
    main()
