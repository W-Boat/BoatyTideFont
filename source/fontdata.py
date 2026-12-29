"""Shared sources and metadata for the static and GRAD fonts."""
from pathlib import Path
import re

from fontTools.ttLib import woff2


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MASTERS = HERE / 'masters'
STYLES = {300: 'Light', 400: 'Regular', 500: 'Medium', 600: 'SemiBold', 700: 'Bold'}
STANDARD = frozenset(map(ord, (ROOT / 'tools/catalog/standard.txt').read_text('utf-8-sig').strip()))
if len(STANDARD) != 8105:
    raise ValueError('Incomplete standard character inventory')


def read_version():
    value = (ROOT / 'VERSION').read_text('utf-8-sig').strip()
    if not re.fullmatch(r'[0-9]+\.[0-9]{3}', value) or not 0 < float(value) < 32768:
        raise ValueError('Expected a positive OpenType version with three decimal places')
    return value


def is_han(cp):
    return (0x4E00 <= cp <= 0x9FFF or 0x3400 <= cp <= 0x4DBF or 0xF900 <= cp <= 0xFAFF
            or 0x20000 <= cp <= 0x323AF)


def set_metadata(font, version, stem, *, variable=False):
    # FontTools rounds fontRevision to a 16.16 number. Preserve all three
    # decimal places in the textual version and unique identifier.
    font['head'].fontRevision = float(version)
    if variable:
        description = ('Boaty Tide. Optical grade for Chinese and Japanese. '
                       'Same advances as Regular. GRAD -30 to +30. Japanese forms via JAN.')
    else:
        display = version[:-2] if version.endswith('00') else version
        description = (f'Boaty Tide {display}. Simplified Chinese with all 8105 standard characters, '
                       'Japanese (JAN, IVS, vertical forms), Latin, Greek, Cyrillic, Bopomofo and symbols. '
                       'Sail at U+E000 and in boatylab (ss01). Based on Noto Sans CJK SC and JP 2.004.')
    names = font['name']
    copyright_text = (ROOT / 'OFL.txt').read_text('utf-8').split('This Font Software')[0].strip()
    for index, text in {
        0: copyright_text,
        3: f'{version};BTYL;{stem}', 5: f'Version {version}', 6: stem, 10: description,
        13: (ROOT / 'OFL.txt').read_text('utf-8'),
    }.items():
        names.setName(text, index, 3, 1, 0x409)


def webfont(ttf, target):
    # FontTools 4.61.1 appends small bytes objects to seven streams for every
    # glyph. Mutable buffers avoid quadratic copying in large CJK fonts. Only
    # the current worker process sees the change, and only during compression.
    original = woff2.WOFF2GlyfTable._encodeGlyph

    def buffered(self, gid):
        if gid == 0:
            for name in self.subStreams:
                setattr(self, name, bytearray(getattr(self, name)))
        original(self, gid)
        if gid == self.numGlyphs - 1:
            for name in self.subStreams:
                setattr(self, name, bytes(getattr(self, name)))

    woff2.WOFF2GlyfTable._encodeGlyph = buffered
    try:
        woff2.compress(ttf, target)
    finally:
        woff2.WOFF2GlyfTable._encodeGlyph = original
    print('Built', target.name, flush=True)
