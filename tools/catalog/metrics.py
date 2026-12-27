"""Shared release identity and repertoire checks for the website and printed proofs."""

import re
from collections import Counter
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.unicodedata import block

ROOT = Path(__file__).resolve().parents[2]
STYLES = {300: 'Light', 400: 'Regular', 500: 'Medium', 600: 'SemiBold', 700: 'Bold'}
HAN = 'CJK Unified Ideographs'
EXTENSION = HAN + ' Extension '
VERSION = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()
if not re.fullmatch(r'[1-9][0-9]*\.[0-9]{3}', VERSION) or int(VERSION.split('.')[0]) < 3:
    raise ValueError('Expected VERSION in the form 3.000 or higher')


def repertoire(font):
    cmap = font.getBestCmap()
    order = font.getGlyphOrder()
    if len(set(cmap.values())) != len(cmap) or len(order) != len(cmap) + 8:
        raise ValueError('Expected a distinct glyph per code point and eight unencoded glyphs')
    blocks = Counter(block(cp) for cp in sorted(cmap))
    han = sum(n for name, n in blocks.items() if name.startswith(HAN))
    extensions = {}
    for cp in sorted(cmap):
        group = block(cp)
        if group.startswith(EXTENSION):
            extensions.setdefault(group.removeprefix(EXTENSION), []).append(chr(cp))
    if VERSION in ('3.000', '3.001'):
        # 3.001 completes the basic range. Later versions may change coverage.
        basic_end = 0x9FEF if VERSION == '3.000' else 0x9FFF
        added = basic_end - 0x9FEF
        baseline = (len(cmap), len(order), len(blocks), han, sum(cp > 0xffff for cp in cmap),
                    {k: len(v) for k, v in extensions.items()})
        if (baseline != (23344+added, 23352+added, 38, 21249+added, 196, dict(A=77, B=36, C=44, D=8, E=108))
                or not all(cp in cmap for cp in range(0x4E00, basic_end+1))):
            raise ValueError(f'Unexpected {VERSION} repertoire: {baseline}')
    return han, {letter: ''.join(chars) for letter, chars in extensions.items()}


def check_fonts():
    """Fail before typesetting or packaging a mixture of releases."""
    license_text = (ROOT / 'OFL.txt').read_text(encoding='utf-8').strip()
    with TTFont(ROOT / 'fonts/ttf/BoatyTide-Regular.ttf') as regular:
        cmap, order = regular.getBestCmap(), regular.getGlyphOrder()
        han, _ = repertoire(regular)
    for weight, style in [*STYLES.items(), (400, 'Grade')]:
        for folder, extension in [('ttf', 'ttf'), ('web', 'woff2')]:
            path = ROOT / 'fonts' / ('grade' if style == 'Grade' else folder) / f'BoatyTide-{style}.{extension}'
            with TTFont(path) as font:
                if (font['name'].getDebugName(5) != f'Version {VERSION}' or
                        abs(font['head'].fontRevision - float(VERSION)) > 1 / 65536 or
                        font['name'].getDebugName(6) != path.stem or
                        font['name'].getDebugName(13).strip() != license_text or
                        font['OS/2'].usWeightClass != weight or font['head'].unitsPerEm != 1000 or
                        font.flavor != (None if extension == 'ttf' else 'woff2') or
                        ('fvar' in font) != (style == 'Grade') or
                        font.getBestCmap() != cmap or font.getGlyphOrder() != order):
                    raise ValueError(f'{path.name} does not match release {VERSION}')
    print(f'Checked 12 fonts for {VERSION}, {len(cmap):,} code points and {han:,} Han characters', flush=True)
    return han
