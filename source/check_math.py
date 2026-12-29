"""Redraw each operator and compare its points against the five assembled fonts."""
from pathlib import Path
import argparse, json
from fontTools.ttLib import TTFont
from fontdata import HERE, STYLES
from geometry import clean, ink, safe
from math302 import CHARS, NEW, glyph


def check(root):
    assert sorted(map(ord, CHARS)) == json.loads((HERE / 'data/math.json').read_bytes())
    report = dict(redrawn=len(CHARS) - len(NEW), new=NEW, symbols=CHARS, weights=[], issues=[])
    masses = {ch:[] for ch in CHARS}
    for weight, style in STYLES.items():
        with TTFont(root / 'TTF' / ('BoatyTide-' + style + '.ttf')) as font:
            cmap = font.getBestCmap()
            for ch in CHARS:
                name = cmap[ord(ch)]
                actual = font['glyf'][name]
                width, left = font['hmtx'][name]
                g = glyph(weight, ch, width)
                assert g.coordinates == actual.coordinates and g.flags == actual.flags, (weight, ch)
                assert g.endPtsOfContours == actual.endPtsOfContours and g.xMin == left, (weight, ch)
                assert 0 <= left < g.xMax <= width and safe(g) and clean((g, (width, left)))[0] is g
                masses[ch].append(ink(g))
            report['weights'].append(dict(weight=weight, regenerated=len(CHARS)))
    for ch, values in masses.items():
        assert all(0 < a < b for a,b in zip(values, values[1:])), ch
    (root / '校验/math.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(len(CHARS) * len(STYLES), 'regenerated operator outlines matched')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    check(parser.parse_args().root)
