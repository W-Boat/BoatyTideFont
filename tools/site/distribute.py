"""Rebuild the public assets in a staging copy after installing the twelve release fonts."""

import argparse
import re
import subprocess
import sys
from pathlib import Path

import fitz

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
from catalog.metrics import ROOT, VERSION, check_fonts
from package import main as package


def update_homepage(han):
    with fitz.open(ROOT / 'specimens/Atlas.pdf') as atlas:
        pages = len(atlas)
    target = ROOT / 'index.html'
    html = target.read_text(encoding='utf-8')
    for pattern, count in [(r'(?<=收录 )[\d,]+(?= 个汉字)', han),
                           (r'(?<=收录 <strong>)[\d,]+(?=</strong> 个汉字)', han),
                           (r'(?<=全字谱 · )[\d,]+(?= 页)', pages)]:
        html, n = re.subn(pattern, f'{count:,}', html)
        if n != 1:
            raise ValueError(f'Expected one homepage match for {pattern}, got {n}')
    target.write_text(html, encoding='utf-8', newline='\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release-links', action='store_true',
                        help='Use GitHub Release assets even for the original 3.000 edition')
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError('Run without Python optimization so all proof checks are enabled')
    han = check_fonts()
    (ROOT / 'specimens').mkdir(exist_ok=True)
    def run(script):
        print(f'\nBuilding {VERSION} · {script}', flush=True)
        subprocess.run([sys.executable, '-B', str(TOOLS / script)], cwd=ROOT, check=True)

    for script in ('catalog/build.py', 'book/build.py', 'book/check.py', 'proofs/atlas.py',
                   'proofs/office30.py', 'proofs/pressproof.py', 'proofs/card.py'):
        run(script)
    update_homepage(han)
    for script in ('site/lettering.py', 'site/covers.py', 'site/poem.py'):
        run(script)
    package(release_links=args.release_links)


if __name__ == '__main__':
    main()
