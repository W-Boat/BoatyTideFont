"""Shape the supplied TTFs and measure their actual quadratic outlines."""
import argparse
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from itertools import permutations, product
from math import ceil, hypot, sqrt
from pathlib import Path
from string import ascii_letters, punctuation, digits
import json
import unicodedata as ud

import pathops
import shapely
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
import uharfbuzz as hb
from fontdata import STYLES

SRC = Path('build/TTF')
# Test inputs are independent of the drawing and OpenType generators.
OPEN = '「『《〈【〔（［｛“‘'
CLOSE = '」』》〉】〕）］｝”’'
STOPS = '、。．，！？；：'
WEST = '“”‘’…·'
WEST_PUNCT = WEST + punctuation + '‹›«»‚„′″'
LATIN_MARKS = '\u0300\u0301\u0302\u0303\u0304\u0306\u0307\u0308\u0309\u030a\u030b\u030c\u0323\u0326\u0327\u0328'


class Lines(BasePen):
    """Max deviation from each quadratic span is <= 0.12 design units."""
    def __init__(self):
        super().__init__(None)
        self.rings = []

    def _moveTo(self, pt):
        self.rings.append([pt])

    def _lineTo(self, pt):
        self.rings[-1].append(pt)

    def _qCurveToOne(self, control, end):
        x, y = self.rings[-1][-1]
        u, v = control
        a, b = end
        p, q = x - 2*u + a, y - 2*v + b
        n = max(1, ceil(sqrt(hypot(p, q) / .48)))
        for j in range(1, n + 1):
            t = j / n
            self._lineTo((x + t*(2*(u - x) + t*p), y + t*(2*(v - y) + t*q)))

    def _closePath(self):
        if self.rings[-1][-1] != self.rings[-1][0]:
            self._lineTo(self.rings[-1][0])


@dataclass(frozen=True, slots=True)
class Placed:
    name: str
    advance: int
    x: int
    y: int


class Probe:
    def __init__(self, weight, source=SRC):
        self.weight = weight
        self.file = Path(source) / f'BoatyTide-{STYLES[weight]}.ttf'
        data = self.file.read_bytes()
        self.sha256 = sha256(data).hexdigest()
        self.font = TTFont(BytesIO(data))
        if self.font['OS/2'].usWeightClass != weight or self.font['head'].unitsPerEm != 1000:
            raise ValueError(f'Expected weight {weight} at 1000 units per em in {self.file}')
        self.hfont = hb.Font(hb.Face(data))
        self.hfont.scale = (1000, 1000)
        self.order = self.font.getGlyphOrder()
        self.cmap = {chr(k): v for k, v in self.font.getBestCmap().items()}
        self.glyf = self.font['glyf']
        self.metrics = self.font['hmtx'].metrics
        # Avoid global method caches keeping all five complete fonts in memory.
        self._paths = {}
        self._lines = {}

    def shape(self, text, script='latn', **features):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        if script:
            buf.script = script
        hb.shape(self.hfont, buf, features)
        result = []
        x = 0
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            if not info.codepoint:
                raise ValueError(f'Unexpected .notdef in {text!r} at weight {self.weight}')
            result.append(Placed(self.order[info.codepoint], pos.x_advance,
                                 x + pos.x_offset, pos.y_offset))
            x += pos.x_advance
        return result

    def path(self, name):
        if name not in self._paths:
            path = pathops.Path()
            self.glyf[name].draw(path.getPen(), None)
            self._paths[name] = path
        return self._paths[name]

    def shape_lines(self, name):
        if name not in self._lines:
            pen = Lines()
            self.glyf[name].draw(pen, None)
            self._lines[name] = shapely.MultiLineString(pen.rings)
        return self._lines[name]

    def gap(self, a, b, limit=None):
        """Negative values encode overlapping ink area, positive separation in UPM."""
        ga, gb = self.glyf[a.name], self.glyf[b.name]
        dx, dy = b.x - a.x, b.y - a.y
        xgap = max(dx + gb.xMin - ga.xMax, ga.xMin - dx - gb.xMax)
        ygap = max(dy + gb.yMin - ga.yMax, ga.yMin - dy - gb.yMax)
        if limit is not None and max(xgap, ygap) > limit:
            return limit + 1
        if max(xgap, ygap) <= 0:
            right = self.path(b.name).transform(1, 0, 0, 1, dx, dy)
            ink = pathops.op(self.path(a.name), right, pathops.PathOp.INTERSECTION)
            if abs(ink.area) > .01:
                return -abs(ink.area)
        right = shapely.transform(self.shape_lines(b.name), lambda a: a + [dx, dy])
        return self.shape_lines(a.name).distance(right)

    def scan(self, text_groups, limit=16):
        counter = Counter()
        near = {}
        contacts = []
        for group, script, pairs in text_groups:
            for text in pairs:
                left, right = self.shape(text, script)
                counter[group] += 1
                kern = left.advance - self.metrics[left.name][0]
                if kern:
                    counter[group+'_kern'] += 1
                gap = self.gap(left, right, limit)
                if gap <= limit:
                    near[text] = round(gap, 2), kern
                    if gap <= 0:
                        counter[group+'_contacts'] += 1
                        contacts.append(text)
        return {'counts': dict(counter), 'contacts': contacts,
                'near': dict(sorted(near.items(), key=lambda z: z[1]))}

    def groups(self):
        """All same-script pairs, plus punctuation, figures and mixed overhangs."""
        scripts = {'LATIN': 'latn', 'GREEK': 'grek', 'CYRILLIC': 'cyrl'}
        letters = {}
        for key, script in scripts.items():
            alpha = [c for c in self.cmap if ord(c) < 0x2000 and c.isalpha()
                     and ud.name(c, '').startswith(key+' ')]
            letters[script] = alpha
            yield script, script, (a+b for a, b in product(alpha, repeat=2))
            group = 'west' if script == 'latn' else script + '_punct'
            yield group, script, self._both(alpha, WEST_PUNCT)
        yield 'hani', 'hani', (a+b for a,b in product(OPEN + CLOSE + STOPS, repeat=2))
        half = '､｡｢｣･'
        yield 'halfwidth', 'kana', (a+b for a,b in product(half, repeat=2))
        yield 'halfwidth', 'hani', self._both(half, OPEN + CLOSE + STOPS + '·…—・')
        yield 'figures', 'latn', self._both(digits, ascii_letters + WEST_PUNCT)
        yield 'figures', 'latn', (a+b for a,b in product(digits, repeat=2))
        yield 'sail', 'latn', self._both('\ue000', ascii_letters + digits + WEST_PUNCT)
        # Consecutive underscores intentionally make a continuous rule. Its
        # seam is measured separately in the audit instead of counting it as
        # an accidental letter collision.
        yield 'punct', 'latn', (a+b for a,b in product(WEST_PUNCT, repeat=2) if a+b != '__')
        for first, second in permutations(letters, 2):
            yield 'mixed', first, self._overhangs(letters[first], letters[second])

    @staticmethod
    def _both(left, right):
        for a, b in product(left, right):
            yield a + b
            yield b + a

    def _overhangs(self, left, right):
        # Include every cross-script pair whose ink boxes approach within
        # 24 units before kerning. Keep diagonal capitals even farther out.
        bearings = [(b, self.glyf[self.cmap[b]].xMin) for b in right]
        for a in left:
            name = self.cmap[a]
            margin = self.metrics[name][0] - self.glyf[name].xMax
            limit = 112 if a in 'AVWFTLYΑΥΟΡΤАХТОР' else 24
            for b, bearing in bearings:
                if margin + bearing <= limit:
                    yield a + b


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--target', '--source', type=Path, default=SRC)
    parser.add_argument('--report-dir', type=Path, default=Path('build/校验/layout-pairs'))
    parser.add_argument('--limit', type=float, default=16.)
    parser.add_argument('--weights', type=int, nargs='+', choices=STYLES, default=list(STYLES))
    opts = parser.parse_args()
    opts.report_dir.mkdir(parents=True, exist_ok=True)
    for weight in opts.weights:
        probe = Probe(weight, opts.target)
        item = probe.scan(probe.groups(), opts.limit)
        print(weight, item['counts'], 'near',len(item['near']), list(item['near'].items())[:35], flush=True)
        (opts.report_dir / f'pairs-{weight}.json').write_text(
            json.dumps(item, ensure_ascii=False, indent=2), encoding='utf-8')
