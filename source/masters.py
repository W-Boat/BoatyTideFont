"""Access a UFO 3 ZIP and its default glyph layer without extracting files."""
from contextlib import contextmanager
import plistlib
from zipfile import ZipFile

from fontdata import MASTERS, STYLES


def master_path(weight):
    return MASTERS / f'BoatyTide-{STYLES[weight]}.ufoz'


class Master:
    def __init__(self, archive):
        self.archive = archive
        entries = archive.namelist()
        roots = {name.split('/', 1)[0] for name in entries if not name.startswith('__MACOSX/')}
        if len(roots) != 1 or len(set(entries)) != len(entries):
            raise ValueError('Expected one UFO package with distinct entries')
        self.root = roots.pop() + '/'
        if self.plist('metainfo')['formatVersion'] != 3:
            raise ValueError('Expected UFO format version 3')
        layer = dict(self.plist('layercontents'))['public.default']
        self.layer = self.root + layer + '/'
        self.info = self.plist('fontinfo')
        self.order = self.plist('lib')['public.glyphOrder']
        self.contents = self.plist(layer + '/contents')
        if (self.order[0] != '.notdef' or len(self.order) != len(self.contents)
                or set(self.order) != self.contents.keys()):
            raise ValueError('Incomplete or inconsistent public.glyphOrder')

    def plist(self, name):
        return plistlib.loads(self.archive.read(self.root + name + '.plist'))

    def filename(self, name):
        return self.layer + self.contents[name]

    def glif(self, name):
        return self.archive.read(self.filename(name))


@contextmanager
def open_master(weight):
    with ZipFile(master_path(weight)) as archive:
        yield Master(archive)
