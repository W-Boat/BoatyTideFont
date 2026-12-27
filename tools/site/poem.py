"""Typeset the GitHub quotation and navigation directly from the distributed TTFs."""
from functools import lru_cache
from html import escape
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[2]
STYLES = {300: 'Light', 400: 'Regular', 500: 'Medium', 600: 'SemiBold', 700: 'Bold'}
INK, BLUE, PAPER, RED = '#0a1c41', '#174dec', '#f8f8f2', '#f35531'
TITLE = '欧阳修《采桑子·轻舟短棹西湖好》'
TEXT = ('轻舟短棹西湖好，绿水逶迤。', '芳草长堤，隐隐笙歌处处随。',
        '无风水面琉璃滑，不觉船移。', '微动涟漪，惊起沙禽掠岸飞。')


@lru_cache(maxsize=None)
def face(weight):
    src = ROOT / 'fonts/ttf' / f'BoatyTide-{STYLES[weight]}.ttf'
    tt = TTFont(src)
    assert tt['OS/2'].usWeightClass == weight
    return tt, tt.getGlyphSet(), hb.Font(hb.Face(src.read_bytes()))


@lru_cache(maxsize=None)
def outline(weight, gid):
    tt, glyphs, _ = face(weight)
    name = tt.getGlyphName(gid)
    pen = SVGPathPen(glyphs)
    glyphs[name].draw(pen)
    g = tt['glyf'][name]
    return pen.getCommands(), (g.xMin, g.yMin, g.xMax, g.yMax)


class Sheet:
    def __init__(self, width, height, title, bg, radius=0, description=''):
        self.width, self.height = width, height
        self.items = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">',
                      f'<title>{escape(title)}</title>']
        if description:
            self.items.append(f'<desc>{escape(description)}</desc>')
        self.items.append(f'<rect width="{width}" height="{height}" rx="{radius}" fill="{bg}"/>')

    def line(self, x, y, runs, anchor='start'):
        """Align the line by its visible ink, including hanging punctuation."""
        cursor, parts, bounds = 0, [], []
        for text, weight, size, color in runs:
            tt, _, font = face(weight)
            buf = hb.Buffer()
            buf.add_str(text)
            buf.direction, buf.script, buf.language = 'ltr', 'Hani', 'zh-Hans'
            hb.shape(font, buf)
            scale = size / tt['head'].unitsPerEm
            start = cursor
            parts.append(f'<g data-weight="{weight}" fill="{color}" transform="translate({start:g} 0) scale({scale:g} {-scale:g})">')
            for info, offset in zip(buf.glyph_infos, buf.glyph_positions):
                if not info.codepoint:
                    raise ValueError(f'Missing character in {weight}: {text}')
                char = text[info.cluster]
                d, (left, bottom, right, top) = outline(weight, info.codepoint)
                dx = (cursor-start)/scale + offset.x_offset
                dy = offset.y_offset
                bounds.append((start+(dx+left)*scale, -(dy+top)*scale,
                               start+(dx+right)*scale, -(dy+bottom)*scale))
                parts.append(f'<path transform="translate({dx:g} {dy})" d="{d}"/>')
                cursor += offset.x_advance*scale
                # Keep the comma close to its phrase, leaving a short pause before the next.
                if char == '，':
                    cursor -= .36*size
            parts.append('</g>')
        lefts, tops, rights, bottoms = zip(*bounds)
        x0, y0, x1, y1 = min(lefts), min(tops), max(rights), max(bottoms)
        left = x - {'start': x0, 'middle': (x0+x1)/2, 'end': x1}[anchor]
        baseline = y - (y0+y1)/2
        assert 0 <= x0+left < x1+left <= self.width, (x, x0+left, x1+left)
        assert 0 <= y0+baseline < y1+baseline <= self.height
        self.items.append(f'<g transform="translate({left:.3f} {baseline:.3f})">')
        self.items.extend(parts)
        self.items.append('</g>')

    def save(self, path):
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text('\n'.join([*self.items, '</svg>', '']), encoding='utf8', newline='\n')


def verse(n, size):
    first, second = TEXT[n][:-1].split('，')
    w1, w2 = [(400, 400), (400, 400), (300, 300), (400, 500)][n]
    return [(first, w1, size, INK), ('，', 500, size, BLUE),
            (second, w2, size, INK), ('。', 500, size, BLUE)]


def title(size):
    return [('《', 400, size, BLUE), ('采桑子', 700, size, INK), ('》', 400, size, BLUE)]


def author(size):
    return [('北宋', 400, size, BLUE), ('·', 700, size, RED), ('欧阳修', 600, size, BLUE)]


def poem(compact):
    if compact:
        sheet = Sheet(432, 344, TITLE, PAPER, description='\n'.join(TEXT))
        sheet.line(48, 52, title(36))
        sheet.line(383, 55, author(20), 'end')
        for n, y in enumerate([118, 168, 235, 285]):
            sheet.line(216, y, verse(n, 28), 'middle')
    else:
        sheet = Sheet(900, 294, TITLE, PAPER, description='\n'.join(TEXT))
        sheet.line(201, 121, title(56), 'middle')
        sheet.line(201, 189, author(24), 'middle')
        for n, y in enumerate([59, 111, 183, 235]):
            sheet.line(409, y, verse(n, 34))
    return sheet


def navigation():
    for name, label, short in [('download', '下载字体', '下载'), ('try', '在线试排', '试排'),
                               ('glyphs', '查字', '查字'), ('manual', '设计手册', '手册')]:
        primary = name == 'download'
        for suffix, text, width, height in [('', label, 98 if len(label) == 4 else 70, 38),
                                             ('-small', short, 58, 36)]:
            button = Sheet(width, height, label, BLUE if primary else '#ebf0ff', 7)
            button.line(width/2, height/2, [(text, 600, 16, '#fff' if primary else '#123fbf')], 'middle')
            button.save(ROOT / 'tools/site/buttons' / f'{name}{suffix}.svg')


if __name__ == '__main__':
    poem(False).save(ROOT / 'specimens/Caisangzi.svg')
    poem(True).save(ROOT / 'specimens/Caisangzi-small.svg')
    navigation()
