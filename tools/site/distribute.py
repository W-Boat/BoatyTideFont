"""Rebuild the public assets in a staging copy after installing the twelve release fonts."""

import argparse
from concurrent.futures import ThreadPoolExecutor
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
    def run(*scripts):
        for script in scripts:
            print(f'\nBuilding {VERSION} · {script}', flush=True)
            subprocess.run([sys.executable, '-B', str(TOOLS / script)], cwd=ROOT, check=True)

    # Each chain writes separate outputs. The homepage needs the atlas page
    # count, and its font subsets read the completed reader and catalogue.
    with ThreadPoolExecutor(max_workers=4) as pool:
        tasks = [pool.submit(run, 'proofs/atlas.py'),
                 pool.submit(run, 'book/build.py', 'book/check.py', 'proofs/card.py'),
                 pool.submit(run, 'proofs/office30.py', 'proofs/pressproof.py'),
                 pool.submit(run, 'catalog/build.py', 'site/poem.py')]
        for task in tasks:
            task.result()
    update_homepage(han)
    run('site/lettering.py', 'site/covers.py')
    package(release_links=args.release_links)


if __name__ == '__main__':
    main()
