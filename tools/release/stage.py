"""Install fresh binaries, typeset the specimens, and stage only public build outputs."""
import argparse
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

import fitz
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
from catalog.metrics import STYLES, VERSION, repertoire

PACKAGES = [f'downloads/BoatyTide-{kind}.zip' for kind in ('TTF', 'Web', 'Grade', 'Offline')]
if VERSION in ('3.002', '3.003'):
    PACKAGES.append('downloads/BoatyTide-Update.zip')
ATTACHMENTS = [*PACKAGES, 'specimens/Atlas.pdf', 'specimens/Ferry.docx']


def install(build):
    pairs = [(d, 'fonts/' + dest + '/BoatyTide-' + name + ext)
             for name in STYLES.values()
             for d, dest, ext in [('TTF', 'ttf', '.ttf'), ('Web', 'web', '.woff2')]]
    pairs.extend(('Variable', 'fonts/grade/BoatyTide-Grade.' + ext) for ext in ('ttf', 'woff2'))
    for folder, rel in pairs:
        source = build / folder / Path(rel).name
        if not source.is_file() or source.is_symlink():
            raise FileNotFoundError(source)
        (ROOT/rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, ROOT/rel)


def update(path, rules):
    doc = path.read_text('utf8')
    for pattern, value, matches in rules:
        doc, count = re.subn(pattern, value, doc)
        if count != matches:
            raise ValueError(f'{path.name}: expected {matches} matches for {pattern}, got {count}')
    path.write_text(doc, encoding='utf8', newline='\n')


def descriptions():
    def mb(path):
        return f'{(ROOT / path).stat().st_size / 1_000_000:.2f}'
    with TTFont(ROOT/'fonts/grade/BoatyTide-Grade.ttf') as f:
        han, extensions = repertoire(f)
        basic = sum(0x4E00 <= cp <= 0x9FFF for cp in f.getBestCmap())
        points = len(f.getBestCmap())
        extra = sum(map(len, extensions.values()))
        moving = sum(bool(v) for v in f['gvar'].variations.values())
        fixed = len(f.getGlyphOrder()) - moving
    with fitz.open(ROOT/'specimens/Atlas.pdf') as atlas:
        pages = len(atlas)
    readme = (ROOT/'README.md').read_text('utf8')
    for name, label in [('version', f'版本 v{VERSION}'), ('han', f'汉字 {han:,}')]:
        src = f'tools/site/badges/{name}.svg'
        if readme.count(f'src="{src}"') != 1 or f'aria-label="{label}"' not in (ROOT/src).read_text('utf8'):
            raise ValueError(f'Check the local README badge and its value: {name}')
    update(ROOT/'README.md', [
        (r'(?<=BoatyTideFont/releases)(?:/tag/v\d+\.\d{3})?(?="><img alt="当前版本 )', f'/tag/v{VERSION}', 1),
        (r'(?<=alt="当前版本 v)\d+\.\d{3}(?=")', VERSION, 1),
        (r'(?<=当前字体版本为 \*\*)\d+\.\d{3}(?=\*\*)', VERSION, 1),
        (r'(?<=收录 )[\d,]+(?= 个汉字)', f'{han:,}', 1),
        (r'(?<=其中有 \*\*)[\d,]+(?= 个汉字)', f'{han:,}', 1),
        (r'[\d,]+(?= 个 Unicode 码位)', f'{points:,}', 1),
        (r'(?<=每档共 )[\d,]+(?= 个字形)', f'{moving+fixed:,}', 1),
        (r'(?<=常规 WOFF2 为 )\d+\.\d+(?= MB)', mb('fonts/web/BoatyTide-Regular.woff2'), 1),
        (r'[\d,]+(?= 字来自统一汉字基本区)', f'{basic:,}', 1),
        (r'[\d,]+(?= 字选自\[扩展)', f'{extra:,}', 1),
        (r'[\d,]+(?= 页全字谱)', f'{pages:,}', 1),
    ])
    update(ROOT/'fonts/README.md', [
        (r'[\d,]+(?= 个字形随轴变化)', f'{moving:,}', 1),
        (r'[\d,]+(?= 个字形保留原轮廓)', f'{fixed:,}', 1),
        (r'\d+\.\d+(?= MB 的 WOFF2)', mb('fonts/grade/BoatyTide-Grade.woff2'), 1),
        (r'\d+\.\d+(?= MB 的同版 TTF)', mb('fonts/grade/BoatyTide-Grade.ttf'), 1),
    ])


def manifest():
    rows = []
    for rel in ATTACHMENTS:
        with (ROOT/rel).open('rb') as fp:
            rows.append(f"{hashlib.file_digest(fp, 'sha256').hexdigest()}  {Path(rel).name}\n")
    (ROOT/'downloads/SHA256SUMS.txt').write_text(''.join(rows), encoding='ascii', newline='\n')


def collect():
    # The compiler runs in a read-only-token job. Send its generated files to
    # the publishing job without the source tree or any temporary reports.
    dist = ROOT/'dist'
    dist.mkdir(exist_ok=False)
    files = ['README.md', 'index.html', 'glyphs/catalog.js', 'fonts/README.md', 'manual/index.html',
             'manual/BoatyTide.pdf', 'manual/inside.webp', 'downloads/SHA256SUMS.txt', *PACKAGES]
    for pattern in ('fonts/ttf/*.ttf', 'fonts/web/*.woff2', 'fonts/grade/*.ttf', 'fonts/grade/*.woff2',
                    'assets/*.png', 'assets/*.svg', 'assets/*.woff2', 'assets/coverage.js', 'assets/outlines.js',
                    'manual/book-*.woff2', 'specimens/*.pdf', 'specimens/*.docx', 'specimens/*.svg',
                    'tools/site/badges/*.svg', 'tools/site/buttons/*.svg'):
        files.extend(p.relative_to(ROOT).as_posix() for p in ROOT.glob(pattern))
    for rel in sorted(set(files)):
        target = dist / rel
        source = ROOT / rel
        if source.is_symlink() or not source.resolve().is_relative_to(ROOT) or not source.is_file():
            raise ValueError(f'Unexpected file {rel}')
        if not 0 < source.stat().st_size < 100 * 1024**2:
            raise ValueError(f'Empty or too large for GitHub: {rel}')
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(source, target)
    print(f'Staged {len(set(files))} files for Boaty Tide {VERSION}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, default=ROOT/'build')
    args = parser.parse_args()
    if not __debug__ or (ROOT/'dist').exists():
        parser.error('Use a fresh staging directory and run without -O')
    install(args.build.resolve())
    subprocess.run([sys.executable, '-B', str(ROOT/'tools/site/distribute.py')], cwd=ROOT, check=True)
    descriptions()
    manifest()
    collect()
