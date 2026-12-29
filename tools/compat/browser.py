"""Render Boaty Tide in one isolated Playwright engine. No installed fonts required.

python -B -X utf8 browser.py --build build --browser chromium --report chromium.json
Requires playwright (+ the selected browser), Pillow, fonttools and brotli.
Exit 1 for missing input, delivery, coverage, unrelated fallback or rendering
failures. Report the actual file used by the two-source Grade stylesheet.
"""
import argparse
from base64 import b64encode
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import json
from pathlib import Path
import re
from shutil import copyfileobj
from threading import Thread

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright


WEIGHTS = {'Light': 300, 'Regular': 400, 'Medium': 500, 'SemiBold': 600, 'Bold': 700, 'Grade': 400}
SIZE, WIDTH, ROW = 64, 432, 104
CONTROL = '\U0010fffd'
SAMPLES = {
    'dense': '操体本慎黄',
    'han': '舟汐体潮鿿', 'kana': 'あアがガ𠮷', 'kanaNFD': 'あアか\u3099カ\u3099𠮷',
    'zh': '骨直令辻葛', 'ja': '骨直令辻葛',
    # These five IVSes request the same outlines as JAN locl, even under zh-Hans.
    'ivs': '骨\U000e0100直\U000e0100令\U000e0100辻\U000e0101葛\U000e0101',
    'ivsOther': '骨\U000e0100直\U000e0101令\U000e0100辻\U000e0100葛\U000e0100',
    'nfc': 'ǘ', 'nfd': 'u\u0308\u0301', 'base': 'q',
    'stack': 'q\u0301\u0308', 'noMark': 'q\u0301\u0308', 'noMkmk': 'q\u0301\u0308',
    'plain': 'boatylab', 'ss01': 'boatylab', 'sail': 'bo\ue000tylab',
    'plural': 'boatylabs', 'pluralAlt': 'boatylabs', 'control': CONTROL,
    'vertical': '「コーヒー」',
}
GRADES = {'minus': -30, 'zero': 0, 'plus': 30}
FEATURES = {'ss01': '"ss01" 1', 'pluralAlt': '"ss01" 1', 'vertical': '"vert" 1',
            'noMark': '"mark" 0, "mkmk" 0', 'noMkmk': '"mkmk" 0'}
CHARS = {ord(c) for text in SAMPLES.values() for c in text
         if c != CONTROL and not 0xe0100 <= ord(c) <= 0xe01ef}


def guard(name, left):
    """A second-choice face with a deliberately different bar for every character.

    Render each run twice at integer offsets. If even one cluster uses the guard,
    its pixels change. The uncovered control must change on every page.
    """
    font = FontBuilder(1000, isTTF=True)
    font.setupGlyphOrder(['.notdef', 'bar'])
    font.setupCharacterMap({cp: 'bar' for cp in CHARS | {ord(CONTROL)}})
    pen = TTGlyphPen(None)
    pen.moveTo((left, 0))
    for xy in ((left, 700), (left + 200, 700), (left + 200, 0)):
        pen.lineTo(xy)
    pen.closePath()
    font.setupGlyf({'.notdef': TTGlyphPen(None).glyph(), 'bar': pen.glyph()})
    font.setupHorizontalMetrics({'.notdef': (1000, 0), 'bar': (1000, left)})
    font.setupHorizontalHeader(ascent=880, descent=-120)
    font.setupNameTable({'familyName': name, 'styleName': 'Regular', 'psName': name})
    font.setupOS2(sTypoAscender=880, sTypoDescender=-120, usWinAscent=880, usWinDescent=120)
    font.setupPost()
    data = BytesIO()
    font.save(data)
    return 'data:font/ttf;base64,' + b64encode(data.getvalue()).decode('ascii')


def serve(files):
    # Only allow the 12 explicitly selected assets, never serve the build directory.
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == '/':
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.end_headers()
                self.wfile.write(b'<!doctype html><meta charset=utf-8><body>')
            elif self.path in files:
                path = files[self.path]
                with path.open('rb') as stream:
                    self.send_response(200)
                    self.send_header('Content-Type', 'font/' + path.suffix[1:])
                    self.send_header('Content-Length', str(path.stat().st_size))
                    self.end_headers()
                    copyfileobj(stream, self.wfile)
            else:
                self.send_error(404)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    return server


def grade_stylesheet():
    """Run the packaged CSS, including its conditional rules, in the real browser."""
    root = Path(__file__).resolve().parents[2]
    sheet = (root / 'fonts/grade/grade.css').read_text('utf8').split('.boaty-grade', 1)[0]
    site = (root / 'assets/site.css').read_text('utf8').split("@font-face{font-family:'Tide Lines'", 1)[0]
    sheet = sheet.replace('Boaty Tide Grade', 'Probe').replace('./BoatyTide-', '/BoatyTide-')
    site = site.replace('Tide Grade', 'Probe').replace('../fonts/grade/', '/').replace("'", '"')

    def normalize(css):
        return re.sub(r'\s+', '', re.sub(r'/\*.*?\*/', '', css, flags=re.S))

    if normalize(sheet) != normalize(site) or sheet.count('@font-face') != 2:
        raise ValueError('Website and package disagree on Grade delivery')
    return sheet


RENDER = '''async ({stylesheet, guards, samples, weight, size, width, row, features, grades}) => {
    const bounded = async (task, label) => {
        let timer
        try {
            return await Promise.race([task, new Promise((_, reject) => {
                timer = setTimeout(() => reject(new Error(label + ' timed out')), 25000)
            })])
        } finally { clearTimeout(timer) }
    }
    const style = document.createElement('style')
    style.textContent = stylesheet
    document.head.append(style)
    const faces = await bounded(document.fonts.load(`${weight} ${size}px Probe`, samples.han), 'CSS font load')
    if (faces.length !== 1 || faces[0].status !== 'loaded') throw new Error('Missing CSS face')
    for (const [family, src] of Object.entries(guards)) {
        const face = new FontFace(family, `url("${src}")`, {weight: String(weight)})
        document.fonts.add(await bounded(face.load(), family))
    }
    const advances = {}
    for (const [i, [key, text]] of Object.entries(samples).entries()) {
        const vertical = key === 'vertical'
        for (const [col, guard] of Object.keys(guards).entries()) {
            const node = document.createElement('span')
            node.textContent = text
            node.lang = ['ja', 'kana', 'kanaNFD', 'vertical'].includes(key) ? 'ja' : 'zh-Hans'
            Object.assign(node.style, {
                position: 'absolute', left: `${col * width + 16}px`, top: `${i * row + 16}px`,
                whiteSpace: 'pre', fontFamily: `Probe, ${guard}`, fontWeight: String(weight),
                fontSynthesis: 'none', fontSize: `${size}px`, lineHeight: '72px', fontKerning: 'none',
                fontFeatureSettings: features[key] || 'normal',
                fontVariationSettings: key in grades ? `"GRAD" ${grades[key]}` : 'normal',
                writingMode: vertical ? 'vertical-rl' : 'horizontal-tb', textOrientation: 'mixed'
            })
            document.body.append(node)
            const box = node.getBoundingClientRect()
            if (!col) advances[key] = vertical ? box.height : box.width
        }
    }
    await bounded(document.fonts.ready, 'Font layout')
    return advances
}'''


def render(browser, url, path, weight, grade, guards, result, version, out):
    with TTFont(path, lazy=True) as font:
        cmap = font.getBestCmap()
        missing = [f'U+{cp:04X}' for cp in sorted(CHARS) if cmap.get(cp, '.notdef') == '.notdef']
        result.update(version=font['name'].getDebugName(5), family=font['name'].getDebugName(1),
                      weight=font['OS/2'].usWeightClass, encoded=len(cmap))
        if missing or ord(CONTROL) in cmap:
            raise ValueError(f'Unexpected control mapping or missing code points {missing}')
        if (font['name'].getDebugName(3) != f'{version};BTYL;{path.stem}'
                or result['weight'] != weight or result['version'] != 'Version ' + version):
            raise ValueError(f'Expected {path.stem}, weight {weight}, version {version}')
        if grade:
            result['axes'] = {a.axisTag: [a.minValue, a.defaultValue, a.maxValue] for a in font['fvar'].axes}
            if result['axes'].get('GRAD') != [-30, 0, 30]:
                raise ValueError('Unexpected GRAD range')
        variants = {vs: dict(pairs) for t in font['cmap'].tables if t.format == 14
                    for vs, pairs in t.uvsDict.items() if vs in (0xe0100, 0xe0101)}
        for key in ('ivs', 'ivsOther'):
            text = SAMPLES[key]
            for base, selector in zip(text[::2], text[1::2]):
                if ord(base) not in variants.get(ord(selector), {}):
                    raise ValueError(f'Missing IVS {base} U+{ord(selector):X}')

    samples = {**({k: SAMPLES['han'] for k in GRADES} if grade else {}), **SAMPLES}
    height = ROW * (len(samples) - 1) + WIDTH
    page = browser.new_page(viewport={'width': WIDTH * 2, 'height': height}, device_scale_factor=1,
                            locale='zh-CN', color_scheme='light')
    web_grade = grade and path.suffix == '.woff2'
    requests = result['requests'] = []

    def record(response):
        if response.url.startswith(url + 'BoatyTide-'):
            requests.append([response.url.removeprefix(url), response.status])
            print('Font response', *requests[-1], flush=True)

    page.on('response', record)
    try:
        page.goto(url)
        stylesheet = grade_stylesheet() if web_grade else (
            f'@font-face {{font-family: Probe; font-weight: {weight}; '
            f'src: url("/{path.name}"); font-display: swap}}')
        print('CSS layout', path.name, flush=True)
        adv = page.evaluate(RENDER, dict(stylesheet=stylesheet, guards=guards, samples=samples,
                                        weight=weight, size=SIZE, width=WIDTH, row=ROW,
                                        features=FEATURES, grades=GRADES))
        expected = path.with_suffix('.ttf') if web_grade and browser.browser_type.name == 'webkit' else path
        if requests != [[expected.name, 200]]:
            raise ValueError(f'Unexpected requests: {requests}')
        result['delivered'] = requests[-1][0]
        print('Capture', result['delivered'], flush=True)
        raw = page.screenshot(timeout=25000)
        if out:
            (out / (path.name + '.png')).write_bytes(raw)
        sheet = ImageChops.invert(Image.open(BytesIO(raw)).convert('L'))
    finally:
        page.close()

    if web_grade:
        result['directLoad'] = 'loaded'
        if result['delivered'] != path.name:
            # Keep any failure cached by the individual font probe out of the CSS test.
            print('Diagnose standalone', path.name, flush=True)
            probe = browser.new_page()
            try:
                probe.goto(url)
                result['directLoad'] = probe.evaluate('''src => Promise.race([
                    new FontFace('DirectProbe', src).load().then(f => f.status, e => e.name),
                    new Promise(resolve => setTimeout(() => resolve('timeout'), 20000))
                ])''', 'url("/' + path.name + '")')
                print('Standalone', result['directLoad'], flush=True)
                if result['directLoad'] != 'loaded':
                    result['warnings'].append('Standalone Grade WOFF2: ' + result['directLoad'] + '. CSS uses Grade TTF.')
            finally:
                probe.close()

    errors, warnings = result['errors'], result['warnings']
    ink, pixels = {}, {}
    for i, key in enumerate(samples):
        y = i * ROW
        bottom = height if key == 'vertical' else y + ROW
        a, b = (sheet.crop((x, y, x + WIDTH, bottom)) for x in (0, WIDTH))
        changed = ImageChops.difference(a, b).getbbox() is not None
        if key == 'control':
            if not changed:
                errors.append('Fallback control is ineffective')
            continue
        if changed:
            errors.append(f'{key}: guard fallback or inconsistent paint')
        if not a.getbbox() or not 0 < adv[key] <= WIDTH - 16:
            errors.append(f'{key}: empty or clipped')
        pixels[key] = sha256(a.tobytes()).hexdigest()
        ink[key] = round(sum(v * n for v, n in enumerate(a.histogram())) / 255, 2)
        if key == 'vertical':
            # The prolonged sound mark in the third full-width cell must be upright.
            box = a.crop((0, 16 + SIZE * 2, ROW, 16 + SIZE * 3)).getbbox()
            result['prolongedMarkBox'] = box
            if not box or box[3] - box[1] <= box[2] - box[0] or abs(adv[key] - 6 * SIZE) > 1:
                warnings.append('vertical: check prolonged mark orientation or advances')
    for a, b, same in [('zh', 'ja', False), ('ja', 'ivs', True), ('ivs', 'ivsOther', False),
                       ('kana', 'kanaNFD', True), ('nfc', 'nfd', True), ('base', 'stack', False),
                       ('stack', 'noMark', False), ('stack', 'noMkmk', False), ('plain', 'ss01', False),
                       ('ss01', 'sail', True), ('plural', 'pluralAlt', True)]:
        if (pixels[a] == pixels[b]) != same:
            warnings.append(f'{a} vs {b}: expected ' + ('equal' if same else 'different') + ' pixels')
    if abs(adv['base'] - adv['stack']) > 0.1:
        warnings.append('Stacked marks changed advance')
    if grade:
        if not ink['minus'] < ink['zero'] < ink['plus'] or pixels['zero'] != pixels['han']:
            errors.append('GRAD: check variation support and ink response')
        if any(abs(adv[k] - adv['han']) > 0.1 for k in GRADES):
            errors.append('GRAD: advance changed')
    result.update(advances=adv, ink=ink, pixels=pixels)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, default=Path('build'))
    parser.add_argument('--browser', choices=['chromium', 'webkit', 'firefox'], default='chromium')
    parser.add_argument('--version', default=(Path(__file__).resolve().parents[2] / 'VERSION').read_text('ascii').strip())
    parser.add_argument('--report', type=Path)
    parser.add_argument('--screenshots', type=Path)
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(exist_ok=True, parents=True)
    guards = {'GuardA': guard('GuardA', 100), 'GuardB': guard('GuardB', 700)}
    paths = {}
    for style in WEIGHTS:
        for ext, folder in [('ttf', 'TTF'), ('woff2', 'Web')]:
            name = f'BoatyTide-{style}.{ext}'
            paths['/' + name] = args.build / ('Variable' if style == 'Grade' else folder) / name
    report = dict(engine=args.browser, sizePx=SIZE, samples=SAMPLES, grades=GRADES, files={})
    files = report['files']
    with serve(paths) as server, sync_playwright() as playwright:
        browser = getattr(playwright, args.browser).launch(headless=True)
        report['browserVersion'] = browser.version
        url = f'http://127.0.0.1:{server.server_port}/'
        try:
            for path in paths.values():
                style = path.stem.split('-')[1]
                files[path.name] = result = dict(errors=[], warnings=[])
                try:
                    result['sha256'] = sha256(path.read_bytes()).hexdigest()
                    render(browser, url, path, WEIGHTS[style], style == 'Grade', guards, result,
                           args.version, args.screenshots)
                    if style == 'Bold':
                        faces = [files[f'BoatyTide-{s}{path.suffix}'] for s in WEIGHTS if s != 'Grade']
                        if all('ink' in face for face in faces):
                            for key in ('han', 'dense'):
                                amounts = [face['ink'][key] for face in faces]
                                if not all(a < b for a, b in zip(amounts, amounts[1:])):
                                    result['errors'].append(f'Check {key} weight progression: {amounts}')
                    if path.suffix == '.woff2':
                        ref = files[path.with_suffix('.ttf').name]
                        if 'pixels' in ref:
                            diff = [k for k in ref['pixels'] if ref['pixels'][k] != result['pixels'][k]
                                    or ref['advances'][k] != result['advances'][k]]
                            alternate = result['delivered'] != path.name
                            result['pairedSourceDifferences' if alternate else 'formatDifferences'] = diff
                            if alternate and (diff or not result['ink']['minus'] < result['ink']['zero'] < result['ink']['plus']):
                                result['errors'].append('CSS alternate does not match Grade TTF or vary ink correctly')
                            if diff:
                                result['warnings'].append(f'TTF/WOFF2 rendering differs: {diff}')
                except Exception as exc:
                    result['errors'].append(str(exc))
                print(path.name, 'ERROR' if result['errors'] else 'WARN' if result['warnings'] else 'OK',
                      *result['errors'], *result['warnings'], flush=True)
                if args.report:
                    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
        finally:
            browser.close()
            server.shutdown()
    report['errors'] = sum(len(r['errors']) for r in files.values())
    report['warnings'] = sum(len(r['warnings']) for r in files.values())
    print(args.browser, report['browserVersion'], len(files), 'files,', report['errors'], 'errors,',
          report['warnings'], 'observations')
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    return int(bool(report['errors']))


if __name__ == '__main__':
    raise SystemExit(main())
