"""Export or replace a GLIF by code point, Japanese form, or unencoded name."""
import argparse
from pathlib import Path
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from fontTools.agl import UV2AGL
from fontTools.ufoLib.glifLib import readGlyphFromString
from types import SimpleNamespace

from build import read_glyph
from fontdata import STYLES
from masters import Master, master_path, open_master
from locale302 import data as layout_data


def codepoint(value):
    if value.startswith('@') and len(value)>1:
        return value[1:]
    if len(value) == 1:
        return ord(value)
    cp = int(value.upper().removeprefix('U+'), 16)
    if not 0 <= cp <= 0x10FFFF or 0xD800 <= cp <= 0xDFFF:
        raise argparse.ArgumentTypeError('Expected a Unicode scalar value')
    return cp


def find_glyph(source, cp):
    if isinstance(cp, str):
        spec = layout_data()
        if cp.startswith('ja/'):
            return spec['locl'][find_glyph(source, codepoint(cp[3:]))]
        name = spec['alias'].get(cp, cp)
        if name not in source.contents or name not in spec['uncoded']:
            raise ValueError(f'Expected an unencoded glyph or an alias, got {cp}')
        return name
    # Fast paths for normal production names, with a lookup by the GLIF's
    # actual <unicode> value for special names, punctuation and alternate forms.
    preferred = [UV2AGL.get(cp), f'uni{cp:04X}', f'u{cp:04X}']
    for name in dict.fromkeys([*preferred, *source.order]):
        if name not in source.contents:
            continue
        meta = SimpleNamespace(unicodes=[])
        readGlyphFromString(source.glif(name), meta, formatVersions=[2])
        if cp in meta.unicodes:
            return name
    raise ValueError(f'No glyph for U+{cp:04X}')


def write_archive(source, destination, updates):
    """Use stable ZIP metadata and keep all untouched members byte-exact after inflation."""
    entries = dict.fromkeys([*source.archive.namelist(), *updates])
    with ZipFile(destination, 'w') as archive:
        for name in entries:
            data = updates[name] if name in updates else source.archive.read(name)
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)


def edit(weight, cp, path, replace):
    target = master_path(weight)
    description = '@' + cp if isinstance(cp, str) else f'U+{cp:04X}'
    if not replace:
        with open_master(weight) as source:
            data = source.glif(find_glyph(source, cp))
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as output:
            output.write(data)
        print('Exported', description, weight)
        return
    data = path.read_bytes()
    # Close the input archive on Windows before atomically replacing it.
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        pending = Path(tmp) / target.name
        with open_master(weight) as source:
            name = find_glyph(source, cp)
            if read_glyph(data, name)[2] != read_glyph(source.glif(name), name)[2]:
                raise ValueError(f'The replacement must preserve the encoding of {name}')
            if data == source.glif(name):
                print('No changes')
                return
            write_archive(source, pending, {source.filename(name): data})
        with ZipFile(pending) as archive:
            if archive.testzip() or Master(archive).glif(name) != data:
                raise ValueError('UFOZ verification failed')
        pending.replace(target)
    print('Replaced', description, weight)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('export', 'replace'))
    parser.add_argument('weight', type=int, choices=STYLES)
    parser.add_argument('code', type=codepoint, help='character, U+821F, @ja/骨, @glyphNNNNN or @alias')
    parser.add_argument('glif', type=Path)
    args = parser.parse_args()
    edit(args.weight, args.code, args.glif, args.action == 'replace')
