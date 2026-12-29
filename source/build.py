"""Compile the Boaty Tide UFO masters and OpenType tables into TTF and WOFF2."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import shutil
from types import SimpleNamespace

from fontTools.pens.ttGlyphPen import TTGlyphPointPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools.ttLib.tables.otBase import USE_HARFBUZZ_REPACKER
from fontTools.ufoLib.glifLib import readGlyphFromString

from fontdata import HERE, MASTERS, ROOT, STANDARD, STYLES, read_version, set_metadata, webfont
from masters import open_master
from locale302 import apply_layout


class QuadraticPen(TTGlyphPointPen):
    """Accept the family's closed, integer quadratic contours without reordering."""

    def addPoint(self, pt, segmentType=None, **kwargs):
        if segmentType not in (None, 'line', 'qcurve'):
            raise ValueError('Expected closed quadratic outlines')
        if any(int(v) != v or not -32768 <= v < 32768 for v in pt):
            raise ValueError(f'Invalid TrueType coordinate {pt}')
        super().addPoint(pt, segmentType=segmentType, **kwargs)

    def addComponent(self, *args, **kwargs):
        raise ValueError('Decompose components before saving the master')


def read_glyph(data, name):
    meta = SimpleNamespace(width=0, unicodes=[])
    pen = QuadraticPen(None)
    try:
        readGlyphFromString(data, meta, pen, formatVersions=[2])
        glyph = pen.glyph()
        glyph.recalcBounds(None)
    except Exception as error:
        raise ValueError(f'Invalid outline for {name}') from error
    if meta.name != name or not (0 <= meta.width <= 65535 and int(meta.width) == meta.width):
        raise ValueError(f'Invalid name or advance for {name}')
    if len(meta.unicodes) > 1:
        raise ValueError(f'Expected a distinct glyph for each codepoint, found {name}')
    metric = int(meta.width), glyph.xMin if glyph.numberOfContours else 0
    return glyph, metric, meta.unicodes


def set_cmap(font, mapping):
    cmap = font['cmap'] = newTable('cmap')
    cmap.tableVersion = 0
    cmap.tables = []
    bmp = {cp: name for cp, name in mapping.items() if cp < 0xFFFF}
    for platform, encoding, fmt in ((0, 3, 4), (0, 4, 12), (3, 1, 4), (3, 10, 12)):
        entry = CmapSubtable.newSubtable(fmt)
        entry.platformID = platform
        entry.platEncID = encoding
        entry.language = 0
        entry.cmap = bmp if fmt == 4 else mapping
        cmap.tables.append(entry)
    font['OS/2'].recalcUnicodeRanges(font)


def compile_master(weight, version):
    stem = 'BoatyTide-' + STYLES[weight]
    font = TTFont(recalcTimestamp=False)
    # Require one deterministic layout packing algorithm across environments.
    font.cfg[USE_HARFBUZZ_REPACKER] = True
    with open_master(weight) as source:
        info = SimpleNamespace(**source.info)
        order = source.order
        font.setGlyphOrder(order)
        font.importXML(MASTERS / (stem + '.ttx'))
        if (info.openTypeOS2WeightClass != weight or info.unitsPerEm != 1000
                or font['OS/2'].usWeightClass != weight or font['head'].unitsPerEm != 1000
                or info.styleName != STYLES[weight] or info.postscriptFontName != stem):
            raise ValueError(f'Inconsistent UFO and TTX metadata for {stem}')
        glyf = font['glyf'] = newTable('glyf')
        glyf.glyphOrder = order
        glyf.glyphs = {}
        font['loca'] = newTable('loca')
        metrics = font['hmtx'] = newTable('hmtx')
        metrics.metrics = {}
        mapping = {}
        for index, name in enumerate(order):
            glyph, metric, codes = read_glyph(source.glif(name), name)
            glyf.glyphs[name] = glyph
            metrics.metrics[name] = metric
            for cp in codes:
                if cp in mapping or not 0 <= cp <= 0x10FFFF or 0xD800 <= cp <= 0xDFFF:
                    raise ValueError(f'Duplicate or invalid U+{cp:04X} in {stem}')
                mapping[cp] = name
            if (index + 1) % 8000 == 0:
                print(stem, index + 1, 'of', len(order), 'outlines', flush=True)
    if not STANDARD <= mapping.keys() or not set(range(0x4E00, 0xA000)) <= mapping.keys():
        raise ValueError(f'{stem} lacks standard characters or CJK unified ideographs')
    font['maxp'].numGlyphs = len(order)
    set_cmap(font, mapping)
    apply_layout(font, weight, mapping)
    set_metadata(font, version, stem)
    return font


def static(out, weight, version, web):
    stem = 'BoatyTide-' + STYLES[weight]
    ttf = out / 'TTF' / (stem + '.ttf')
    print('Compiling', stem, version, flush=True)
    with compile_master(weight, version) as font:
        cmap = font.getBestCmap()
        order = font.getGlyphOrder()
        font.save(ttf)
    print('Built', ttf.name, len(order), 'glyphs', len(cmap), 'encoded', flush=True)
    if web:
        webfont(ttf, out / 'Web' / (stem + '.woff2'))
    return len(order), len(cmap), sha256(json.dumps([order, sorted(cmap.items())]).encode()).hexdigest()


def build(out, jobs, weights=None, web=True, regular_with_grade=False):
    from grade import build_grade

    version = read_version()
    if out == ROOT or any(out.is_relative_to(folder) for folder in (HERE, ROOT / 'fonts')):
        raise ValueError('Use a separate build directory')
    for path in ('TTF', '校验'):
        (out / path).mkdir(parents=True, exist_ok=True)
    if web:
        (out / 'Web').mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / 'OFL.txt', out / 'OFL.txt')
    if regular_with_grade:
        # The Regular worker can start GRAD immediately without waiting for
        # other weights or for compression of the web font.
        static(out, 400, version, web and jobs == 1)
        if web and jobs > 1:
            with ProcessPoolExecutor(max_workers=1) as pool:
                compressed = pool.submit(webfont, out / 'TTF/BoatyTide-Regular.ttf',
                                         out / 'Web/BoatyTide-Regular.woff2')
                build_grade(out, version, web, jobs=jobs - 1)
                compressed.result()
        else:
            build_grade(out, version, web, jobs=jobs)
        return
    selected = list(dict.fromkeys(weights or STYLES))
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        if weights:
            results = [pool.submit(static, out, w, version, web) for w in selected]
            extra = []
        else:
            # GRAD consumes only the finished Regular TTF. Start that first,
            # then overlap grade generation with the remaining weights.
            results = [pool.submit(static, out, 400, version, False)]
            remaining = [w for w in selected if w != 400]
            split = min(jobs - 1, len(remaining))
            results.extend(pool.submit(static, out, w, version, web) for w in remaining[:split])
            results[0].result()
            extra = [pool.submit(build_grade, out, version, web)]
            results.extend(pool.submit(static, out, w, version, web) for w in remaining[split:])
            if web:
                extra.append(pool.submit(webfont, out / 'TTF/BoatyTide-Regular.ttf',
                                         out / 'Web/BoatyTide-Regular.woff2'))
        if len({result.result() for result in results}) != 1:
            raise ValueError('The masters disagree on glyph order or Unicode mapping')
        for result in extra:
            result.result()
    print('Finished Boaty Tide', version, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path('build'))
    parser.add_argument('--jobs', type=int, default=1, help='maximum parallel processes')
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--weights', nargs='+', type=int, choices=STYLES,
                           help='build only the specified static weights and skip GRAD')
    selection.add_argument('--regular-with-grade', action='store_true',
                           help='build Regular and use the available workers for GRAD')
    parser.add_argument('--ttf-only', action='store_true', help='skip WOFF2 compression')
    args = parser.parse_args()
    if args.jobs < 1 or not __debug__:
        parser.error('Use at least one worker and run Python without -O')
    build(args.out.resolve(), args.jobs, args.weights, not args.ttf_only, args.regular_with_grade)
