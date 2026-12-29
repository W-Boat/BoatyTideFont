"""Read the PDF independently of its DOM. Run either by build.py or on an existing PDF."""

import io
import itertools
from unicodedata import normalize

import fitz
import uharfbuzz as hb
from fontTools.ttLib import TTFont

LOCAL_FORMS = '骨直漢令葛海辻刃'


def check_local_forms(woff2):
    """Exercise the reader's actual subset, where GSUB closure must retain Japanese forms."""
    with TTFont(io.BytesIO(woff2)) as face:
        face.flavor = None
        sfnt = io.BytesIO()
        face.save(sfnt)
    font = hb.Font(hb.Face(sfnt.getvalue()))
    rows = []
    for language in ('zh-Hans', 'ja'):
        buf = hb.Buffer()
        buf.add_str(LOCAL_FORMS)
        buf.guess_segment_properties()
        buf.language = language
        hb.shape(font, buf)
        rows.append([info.codepoint for info in buf.glyph_infos])
    assert len(rows[0]) == len(LOCAL_FORMS)
    assert all(a != b and min(a, b) > 0 for a, b in zip(*rows, strict=True))


def print_sizes(page):
    strokes = [m for m in page.get_drawings() if m['type'] == 's']
    mm = 25.4 / 72
    cards = []
    for marks in (m for m in strokes if len(m['items']) == 8):
        xs = sorted(set(round(a.x, 2) for op, a, b in marks['items'] if abs(a.x-b.x) < .01))
        ys = sorted(set(round(a.y, 2) for op, a, b in marks['items'] if abs(a.y-b.y) < .01))
        assert len(xs) == len(ys) == 2
        cards.append(((xs[1]-xs[0]) * mm, (ys[1]-ys[0]) * mm))
    assert len(cards) == 2 and all(abs(w-148) < .05 and abs(h-105) < .05 for w, h in cards)
    ruler, = [m['rect'].width * mm for m in strokes if m['rect'].height < 16]
    assert abs(ruler-50) < .05


def verify(doc, counts, extensions):
    toc = doc.get_toc()
    assert not doc.is_repaired and len(doc) == len(toc) == 24
    assert [row[2] for row in toc] == list(range(1, 25)) and len({row[1] for row in toc}) == 24
    assert [link['page'] for link in doc[1].get_links()] == list(range(2, 24))
    styles = ['BoatyTide-'+s for s in ('Light', 'Regular', 'Medium', 'SemiBold', 'Bold')]
    faces, min_pt = set(), 999
    for i, page in enumerate(doc):
        number = i+1
        assert page.rect == fitz.Rect(0, 0, 1080, 756)
        text = page.get_text()
        compact = ''.join(text.split())
        assert all(ch not in compact for ch in ('\ufffd', '\0', '@@')) and not page.get_images(), number
        for link in page.get_links():
            assert link['kind'] in (fitz.LINK_GOTO, fitz.LINK_NAMED) and page.rect.contains(link['from'])
        if i != 1:
            assert [link['page'] for link in page.get_links()] == [1], number
        faces.update(f[3].split('+')[-1] for f in page.get_fonts())
        spans = []
        for block in page.get_text('dict')['blocks']:
            for line in block.get('lines', []):
                for span in line['spans']:
                    if not span['text'].strip():
                        continue
                    rect = fitz.Rect(span['bbox'])
                    min_pt = min(min_pt, span['size'])
                    assert (page.rect + (-1, -1, 1, 1)).contains(rect), (number, span['text'], rect)
                    spans.append((span['text'], rect, span['size']))
        for (content, a, za), (other, b, zb) in itertools.combinations(spans, 2):
            overlap = a & b
            assert overlap.height <= min(za, zb)*.38 or overlap.width <= min(za, zb)*.28, (number, content, other)
        if number in (3, 7, 17):
            runs = (s['font'] for s in page.get_texttrace() if s['size'] > 54)
            assert [key for key, _ in itertools.groupby(runs)] == styles, number
        if number == 2:
            assert counts['CODES']+'每档码位' in compact and counts['GLYPHS']+'每档字形' in compact
            assert all(entry[1].replace(' ', '') in compact for entry in toc[2:])
        if number == 5:
            units = [int(s.split()[0]) for s, _, _ in spans if s.strip().endswith(' 单位')]
            assert len(units) == 5 and all(a > b > 0 for a, b in itertools.pairwise(units))
            marks = sorted((s['rect'] for s in page.get_drawings() if s['type'] == 's' and
                            s['color'][0] > .8 and s['rect'].width < .01), key=lambda r: r.x0)
            for mark, value, view in zip(marks, [x for x in units for _ in range(2)], [1000, 409]*5, strict=True):
                assert abs(mark.height*view / (236*.75) - value) < .25
        if number == 6:
            # The bounds of quadratic splines include off-curve points in some PDF readers.
            # Read back the calibrated measuring bars, each 60 font units high.
            marks = [s['rect'] for s in page.get_drawings() if s['type'] == 's' and s['color'][0] > .95]
            units = [int(s.split()[0]) for s, _, _ in spans if s.split()[1:] == ['单位']]
            assert len(units) == len(marks) == 3 and units[0] > units[1] > units[2] > 0
            for mark, value in zip(marks, units, strict=True):
                assert abs(mark.width * 60 / mark.height - value) <= .51
        if number == 7:
            assert compact.count('一人山水舟海琴徽囊矗') == 5 and '琴徽囊看「琴」' in compact
            rows = [(s['font'], chr(c)) for s in page.get_texttrace() if s['size'] > 60
                    for c, gid, *_ in s['chars'] if gid > 0 and chr(c) in '琴徽囊矗']
            assert rows == [(font, ch) for font in styles for ch in '琴徽囊矗'], rows
        if number == 8:
            sizes = [next(size for text, _, size in spans if text.startswith(prefix))
                     for prefix in ('海边放映', 'Cinema by the Sea', '白沙岛南岸', '黄昏时')]
            assert [round(x / sizes[-1], 2) for x in sizes] == [4, 2, 1.5, 1]
        if number == 9:
            assert all(k in compact for k in ('GRAD', '400', '−30', '+30', counts['MOVING']+'个字形',
                                              '8,105个规范汉字', counts['FIXED']+'个字形保留')), compact
        if number == 12:
            kerned, plain = [rect for text, rect, _ in spans if text == '「早班船」《海上来信》']
            assert abs(kerned.x0 - plain.x0) < .1 and kerned.width < plain.width
        if number == 13:
            for column in (('07:35', '11:00', '16:48'), ('08:10', '11:35', '17:23')):
                cells = [rect for text, rect, _ in spans if text in column]
                assert len(cells) == 3
                assert all(abs(a.x0 - b.x0) < .1 and abs(a.x1 - b.x1) < .1 for a, b in itertools.pairwise(cells))
        if number == 14:
            # The Japanese form of 令 can map back to compatibility U+F9A8 in a PDF glyph trace.
            pair = LOCAL_FORMS
            assert compact.count(pair) == 2 and all(k in compact for k in (
                'あかふしれんロコヨエニシツソン', 'ざぶざぶぽつぽつダイビング', 'フェリーの窓から、白い波が見えた。',
                'Biểnxanh', 'Київ', 'Ґанок', 'Θάλασσα', 'ㄓㄡ', 'ㄇㄚˊㄇㄚˇㄇㄚˋ', 'ￜ'
            )), compact
            forms = [(normalize('NFC', chr(c)), gid, s['font'], s['size'], origin[0])
                     for s in page.get_texttrace() for c, gid, origin, *_ in s['chars']
                     if normalize('NFC', chr(c)) in pair]
            assert ''.join(f[0] for f in forms) == pair * 2
            for a, b in zip(forms[:len(pair)], forms[len(pair):], strict=True):
                assert a[1] != b[1] and min(a[1], b[1]) > 0 and a[2:4] == b[2:4] and abs(a[4]-b[4]) < .1, (a, b)
        if number == 15:
            assert compact.count('bo\ue000tylab') == 2
        if number == 16:
            sample = ''.join(extensions.values())
            assert f'汉字扩展{next(iter(extensions))}至{next(reversed(extensions))}' in compact
            assert all(f'{key}{len(chars)}{chars}' in compact for key, chars in extensions.items())
            assert counts['EXTENSIONS']+'个扩展区汉字' in compact and counts['SUPPLEMENTARY']+'个在补充平面' in compact
            assert ''.join(c for c in text if c in sample) == sample
        if number == 17:
            cells = [(s['font'], chr(ch[0])) for s in page.get_texttrace() if s['size'] > 65 for ch in s['chars'] if ch[1] > 0]
            assert cells == [(font, c) for font in styles for c in '鲈䲠𩽾𩾌𫚭𬶋']
        if number == 21:
            print_sizes(page)
        if number == 23:
            assert all(k in compact for k in (counts['HAN']+'个统一汉字', counts['COMPAT']+'个兼容汉字',
                                             '8,105', 'WOFF2', 'TTF', 'lang="ja"', 'locl', 'vertical-rl', '全角假名'))
        if number == 24:
            assert 'BoatyTide'+counts['VERSION'] in compact and doc.metadata['creator'] == 'Boaty Tide '+counts['VERSION']
    assert faces == set(styles) and round(min_pt, 2) >= 19.5, (faces, min_pt)
    print(f'Verified {len(doc)} pages, {len(toc)} bookmarks, 22 contents links, 23 return links, '
          f'{len(faces)} embedded faces, {min_pt:.1f} pt minimum, {len(sample)} extension characters.')


if __name__ == '__main__':
    from build import ROOT, SITE, statistics
    check_local_forms((SITE / 'book-400.woff2').read_bytes())
    with TTFont(ROOT / 'fonts/ttf/BoatyTide-Regular.ttf') as font, TTFont(ROOT / 'fonts/grade/BoatyTide-Grade.ttf') as grade:
        counts, groups = statistics(font, grade)
    with fitz.open(SITE / 'BoatyTide.pdf') as document:
        verify(document, counts, groups)
