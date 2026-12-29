"""Test the newly compiled files before any tracked font is replaced."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from io import BytesIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import ots
import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'source'), str(ROOT/'tools')]
from geometry import safe
from locale302 import data, variants
from catalog.build import substitutions
from catalog.metrics import repertoire

VERSION = (ROOT / 'VERSION').read_text('ascii').strip()
STYLES = ['Light', 'Regular', 'Medium', 'SemiBold', 'Bold']
NEW = range(0x9FF0, 0xA000)
STANDARD = set(map(ord, (ROOT / 'tools/catalog/standard.txt').read_text('utf8').strip()))
GB2312 = {ord(ch) for a in range(0xB0, 0xF8) for b in range(0xA1, 0xFF)
          if (ch := bytes((a, b)).decode('gb2312', 'ignore'))}


def test_shaping(path, grade):
    font = hb.Font(hb.Face(path.read_bytes()))

    def shape(text, language='zh-Hans', direction='ltr', **features):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        buf.language, buf.direction = language, direction
        hb.shape(font, buf, features)
        result = [(g.codepoint, p.x_advance, p.x_offset, p.y_offset)
                  for g, p in zip(buf.glyph_infos, buf.glyph_positions)]
        assert all(g[0] for g in result), text
        return result

    assert len({g[1] for g in shape('0123456789')}) == 1
    assert shape('07:35') != shape('07:35', calt=False)
    assert shape('A:B') == shape('A:B', calt=False)
    assert shape('舟」《汐') != shape('舟」《汐', kern=False)
    assert shape('ǘ') == shape('u\u0308\u0301')
    assert shape('boatylab', ss01=True) == shape('bo\ue000tylab')
    assert shape('boatylabs', ss01=True) == shape('boatylabs')
    assert shape('海') != shape('海', language='ja')
    assert shape('海') == shape('海', language='und')
    assert shape('葛\U000e0100') != shape('葛\U000e0101')
    assert shape('ー')[0][0] != shape('ー', language='ja', direction='ttb')[0][0]
    assert len(shape('ㇷ\u309a', language='ja')) == 1
    sample = shape(''.join(map(chr, NEW)))
    assert len({row[0] for row in sample}) == 16 and all(row[1] == 1000 for row in sample)
    if grade:
        widths = [font.get_glyph_h_advance(i) for i in range(font.face.glyph_count)]
        for value in (-30, -20, -10, 0, 10, 20, 30):
            font.set_variations({'GRAD': value})
            assert all(font.get_glyph_h_advance(i) == width for i, width in enumerate(widths)), value


def check_pair(path, style):
    grade = style == 'Grade'
    stem = 'BoatyTide-' + style
    ttf = path / ('Variable' if grade else 'TTF') / (stem + '.ttf')
    web = path / ('Variable' if grade else 'Web') / (stem + '.woff2')
    ots.sanitize(str(ttf), check=True)
    # OTS already decodes the whole WOFF2. Reuse its SFNT for the outline
    # comparison instead of decompressing each large CJK font a second time.
    with TemporaryDirectory() as temp:
        decoded = Path(temp) / 'decoded.ttf'
        ots.sanitize(str(web), str(decoded), check=True)
        sfnt = BytesIO(decoded.read_bytes())
    test_shaping(ttf, grade)
    with TTFont(ttf) as desktop, TTFont(web) as browser, TTFont(sfnt) as unpacked:
        mapping = desktop.getBestCmap()
        assert mapping == browser.getBestCmap() == unpacked.getBestCmap()
        assert STANDARD | GB2312 <= mapping.keys()
        assert all(cp in mapping for cp in range(0x4E00, 0xA000))
        assert desktop.getGlyphOrder() == browser.getGlyphOrder() == unpacked.getGlyphOrder()
        assert desktop['hmtx'].metrics == browser['hmtx'].metrics == unpacked['hmtx'].metrics
        assert desktop['vmtx'].metrics == browser['vmtx'].metrics == unpacked['vmtx'].metrics
        repertoire(desktop)
        rules = substitutions(desktop)
        assert rules == substitutions(browser) == substitutions(unpacked)
        targets = {gid for group in rules.values() for gid in group.values()}
        unencoded = set(desktop.getGlyphOrder()) - set(mapping.values())
        assert unencoded == set(data()['uncoded'])
        assert {desktop.getGlyphID(n) for n in unencoded} - targets == {0}, stem
        for font in (desktop, browser):
            assert font['name'].getDebugName(3) == VERSION + ';BTYL;' + stem
            assert font['name'].getDebugName(5) == 'Version ' + VERSION
            functions = {r.FeatureTag for k in ('GSUB', 'GPOS') for r in font[k].table.FeatureList.FeatureRecord}
            assert {'calt', 'ccmp', 'locl', 'ss01', 'kern', 'mark', 'mkmk', 'vert', 'vrt2'} <= functions
            assert [t.uvsDict for t in font['cmap'].tables if t.format == 14] == [variants()]
        if grade:
            axes = desktop['fvar'].axes
            assert [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in axes] == [('GRAD', -30, 0, 30)]
            with TTFont(path/'TTF/BoatyTide-Regular.ttf') as base:
                assert desktop['hmtx'].metrics == base['hmtx'].metrics
        ga, gb = desktop['glyf'], unpacked['glyf']
        for name in desktop.getGlyphOrder():
            a, b = ga[name], gb[name]
            assert a.numberOfContours == b.numberOfContours, name
            if a.numberOfContours:
                assert a.coordinates == b.coordinates and a.endPtsOfContours == b.endPtsOfContours, name
                assert a.flags == b.flags, name
            del ga.glyphs[name], gb.glyphs[name]
        # Read the 16 new glyphs separately after releasing the full tables above.
    with TTFont(ttf) as font:
        ink = []
        for cp in NEW:
            glyph = font['glyf'][mapping[cp]]
            assert 0 <= glyph.xMin < glyph.xMax <= 1000 and -120 <= glyph.yMin < glyph.yMax <= 880, hex(cp)
            assert safe(glyph), hex(cp)
            pen = AreaPen(None)
            glyph.draw(pen, None)
            assert pen.value < 0, hex(cp)
            ink.append(-pen.value)
        print(f'{stem}: {len(mapping):,} code points, desktop and web outlines verified', flush=True)
        return ink


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, default=ROOT/'build')
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    if not __debug__ or len(STANDARD) != 8105 or len(GB2312) != 6763:
        raise RuntimeError('Use a complete inventory and enable assertions')
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        jobs = [pool.submit(check_pair, args.build, style) for style in [*STYLES, 'Grade']]
        *weights, grade = [job.result() for job in jobs]
    assert grade == weights[1]
    for cp, amounts in zip(NEW, zip(*weights), strict=True):
        assert all(a < b for a, b in zip(amounts, amounts[1:])), (hex(cp), amounts)
    print('Checked five weights, format equivalence, substitutions, variation sequences and GRAD advances.')


if __name__ == '__main__':
    main()
