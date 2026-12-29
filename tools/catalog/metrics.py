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
COMPATIBILITY = 'CJK Compatibility Ideographs'
VERSION = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()
if not re.fullmatch(r'[1-9][0-9]*\.[0-9]{3}', VERSION) or int(VERSION.split('.')[0]) < 3:
    raise ValueError('Expected VERSION in the form 3.000 or higher')


def compatibility_count(font):
    """Count both compatibility ideograph blocks, separately from unified Han."""
    return sum(block(cp).startswith(COMPATIBILITY) for cp in font.getBestCmap())


def expected_repertoire(version):
    """Each edition keeps the counts of the last checked edition or its change."""
    if version in ('3.000', '3.001'):
        added = 0 if version == '3.000' else 0x9FFF - 0x9FEF
        return (23344 + added, 23352 + added, 38, 21249 + added, 196,
                dict(A=77, B=36, C=44, D=8, E=108), 0)
    if version in ('3.002', '3.003'):
        added = 6 if version == '3.003' else 0
        return (25517 + added, 35761 + added, 57, 21876, 1001,
                dict(A=309, B=383, C=45, D=33, E=108, F=4, G=2), 421)
    return None


def repertoire(font):
    cmap = font.getBestCmap()
    order = font.getGlyphOrder()
    encoded = set(cmap.values())
    if len(encoded) != len(cmap) or not encoded.issubset(order) or len(set(order)) != len(order):
        raise ValueError('Expected a distinct glyph per code point in the default cmap')
    blocks = Counter(block(cp) for cp in sorted(cmap))
    han = sum(n for name, n in blocks.items() if name.startswith(HAN))
    extensions = {}
    for cp in sorted(cmap):
        group = block(cp)
        if group.startswith(EXTENSION):
            extensions.setdefault(group.removeprefix(EXTENSION), []).append(chr(cp))
    baseline = (len(cmap), len(order), len(blocks), han, sum(cp > 0xffff for cp in cmap),
                {k: len(v) for k, v in extensions.items()}, compatibility_count(font))
    expected = expected_repertoire(VERSION)
    if expected is not None:
        basic_end = 0x9FEF if VERSION == '3.000' else 0x9FFF
        if baseline != expected or not all(cp in cmap for cp in range(0x4E00, basic_end+1)):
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
