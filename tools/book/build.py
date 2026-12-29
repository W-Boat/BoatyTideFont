"""Typeset the handbook and publish both the print edition and the web reader."""

import io
import json
import re
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path

import fitz
from fontTools import subset
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image
from playwright.sync_api import sync_playwright

SOURCE = Path(__file__).resolve().parent
sys.path.insert(0, str(SOURCE.parent))
from catalog.metrics import ROOT, STYLES, VERSION, compatibility_count, repertoire

SITE = ROOT / 'manual'


def outline(glyphs, name):
    pen = SVGPathPen(glyphs)
    glyphs[name].draw(pen)
    return pen.getCommands()


def water_samples(font):
    """Locate the rising stroke geometrically, independent of glyph contour order."""
    glyphs = font.getGlyphSet()
    rows = []
    for ch in '汐海漪':
        name = font.getBestCmap()[ord(ch)]
        pen = DecomposingRecordingPen(glyphs)
        glyphs[name].draw(pen)
        strokes = []
        for method, args in pen.value:
            if method == 'moveTo':
                bounds, path = BoundsPen(None), SVGPathPen(None)
            for target in (bounds, path):
                getattr(target, method)(*args)
            if method == 'closePath':
                left, bottom, right, top = bounds.bounds
                if right < 350 and bottom < 50 and 200 < top < 380:
                    strokes.append((left, right, path.getCommands()))
        if len(strokes) != 1:
            raise ValueError(f'Expected one rising stroke in {ch}, found {len(strokes)}')
        left, right, stroke = strokes[0]
        span = round(right-left)
        rows.append(f'<figure><svg viewBox="0 0 1000 1070" role="img" aria-label="{ch}">'
                    f'<g transform="translate(0 880) scale(1 -1)"><path d="{outline(glyphs, name)}"/>'
                    f'<path class="rise" d="{stroke}"/></g>'
                    f'<path class="width-mark" d="M{left} 980v60m0-30H{right}m0-30v60"/></svg>'
                    f'<figcaption>{ch}<b>{span} 单位</b></figcaption></figure>')
    return ''.join(rows)


def sea(mode):
    """Interpolate the four cubic profiles of the tide. Keep a circular sun on each spread."""
    paper, ink = {
        'cover': ('#f8f6ef', '#164bf0'),
        'back': ('#091c42', '#649aff'),
        'leaf': ('#164bf0', '#e3f2ff'),
    }[mode]
    curves = [
        [-60, 749, 213, 694, 403, 836, 710, 667, 1036, 488, 1090, 300, 1391, 388, 1503, 421, 1582, 468, 1700, 453],
        [-60, 799, 261, 665, 367, 892, 733, 738, 1099, 584, 1177, 346, 1451, 453, 1555, 493, 1625, 512, 1700, 479],
        [-60, 827, 235, 768, 594, 834, 883, 776, 1172, 718, 1276, 459, 1505, 515, 1597, 538, 1649, 584, 1700, 590],
        [-60, 897, 302, 864, 532, 918, 883, 883, 1234, 848, 1482, 795, 1580, 845, 1629, 870, 1664, 879, 1700, 868],
    ]
    lines = ['<svg viewBox="0 0 1600 876" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" preserveAspectRatio="none">',
             f'<circle cx="1240" cy="348" r="{177 if mode == "cover" else 141}" fill="#ff572f"/>']
    for i in range(50):
        t, u = i / 49, 1-i / 49
        pts = [u**3*a + 3*u*u*t*b + 3*u*t*t*c + t**3*d for a, b, c, d in zip(*curves)]
        path = f'M{pts[0]:.2f} {pts[1]:.2f}C' + ' '.join(f'{n:.2f}' for n in pts[2:])
        if not i:
            lines.append(f'<path fill="{paper}" d="{path}V925H-100Z"/>')
        lines.append(f'<path fill="none" stroke="{ink}" stroke-width="{1.98+4.18*t**1.44:.2f}" d="{path}"/>')
    return ''.join(lines) + '</svg>'


def grade_samples(font):
    axis, = font['fvar'].axes
    if (axis.axisTag, axis.minValue, axis.defaultValue, axis.maxValue) != ('GRAD', -30, 0, 30):
        raise ValueError('Unexpected grade axis')
    # These letters and ideographs take the full range. No synthetic emboldening.
    text = '海上潮生 ocean'
    names = [font.getBestCmap()[ord(ch)] for ch in text]
    rows = []
    widths = set()
    for value, label in ((-30, '−30'), (0, '0'), (30, '+30')):
        glyphs = font.getGlyphSet(location={'GRAD': value})
        paths, x = [], 0
        for name in names:
            d = outline(glyphs, name)
            if d:
                paths.append(f'<path transform="translate({x} 0)" d="{d}"/>')
            x += int(glyphs[name].width)
        widths.add(x)
        rows.append(f'<figure><figcaption>{label}</figcaption>'
                    f'<svg viewBox="0 0 {x} 1000" role="img" aria-label="{text}">'
                    f'<g transform="translate(0 880) scale(1 -1)">{"".join(paths)}</g></svg></figure>')
    if len(widths) != 1:
        raise ValueError('Mismatched grade advances')
    return '\n'.join(rows)


def statistics(regular, grade):
    han, extensions = repertoire(regular)
    if grade.getBestCmap() != regular.getBestCmap() or grade.getGlyphOrder() != regular.getGlyphOrder():
        raise ValueError('Mismatched grade character or glyph list')
    variations = grade['gvar'].variations
    standard = set((SOURCE.parent / 'catalog/standard.txt').read_text('utf-8-sig').strip())
    cmap = grade.getBestCmap()
    if len(standard) != 8105 or not all(variations.get(cmap[ord(c)]) for c in standard):
        raise ValueError('Incomplete grade coverage for standard Chinese')
    moving = sum(bool(x) for x in variations.values())
    glyphs = len(regular.getGlyphOrder())
    fixed = glyphs - moving
    if not 0 < moving < glyphs or (VERSION == '3.000' and (moving, fixed) != (21495, 1857)):
        raise ValueError('Unexpected grade counts')
    chars = ''.join(extensions.values())
    counts = dict(CODES=len(regular.getBestCmap()), GLYPHS=glyphs, HAN=han, COMPAT=compatibility_count(regular),
                  MOVING=moving, FIXED=fixed, EXTENSIONS=len(chars),
                  SUPPLEMENTARY=sum(ord(c) > 0xffff for c in chars))
    return {key: f'{value:,}' for key, value in counts.items()} | {'VERSION': VERSION}, extensions


def context(fonts, grade):
    cm = fonts[400].getBestCmap()
    data, extensions = statistics(fonts[400], grade)
    data.update(WAVE=sea('cover'), BLUE=sea('leaf'), NIGHT=sea('back'), GRADES=grade_samples(grade),
                WATER=water_samples(fonts[700]),
                RANGE=f'{next(iter(extensions))} 至 {next(reversed(extensions))}')
    for weight, font in fonts.items():
        if font.getBestCmap() != cm:
            raise ValueError(f'Mismatched cmap at {weight}')
        glyphs = font.getGlyphSet()
        for ch in '舟，':
            data[f'PATH{ord(ch):04X}_{weight}'] = outline(glyphs, cm[ord(ch)])
        if weight == 700:
            for ch in '舟汐oce':
                data[f'PATH{ord(ch):04X}'] = outline(glyphs, cm[ord(ch)])
    return data, extensions


def print_source(data, extensions):
    def render(path):
        source = (SOURCE / path).read_text('utf-8')
        return re.sub(r'@@([A-Z0-9_]+)@@', lambda m: data[m[1]], source)

    # Use the full static files for the print master and independent web subsets for the reader.
    faces = '\n'.join(f'@font-face{{font-family:"Tide Book";font-weight:{wt};src:url("{(ROOT / "fonts/ttf" / ("BoatyTide-"+style+".ttf")).as_uri()}")}}'
                      for wt, style in STYLES.items())
    script = render('typeset.js').replace('/* GROUPS */{}', json.dumps(extensions, ensure_ascii=False))
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>舟汐体 · 字体设计手册</title>
<style>@page{{size:1440px 1008px;margin:0}}html,body{{margin:0;padding:0;width:1440px}}
{faces}
{(SITE / 'pages.css').read_text('utf-8')}</style></head>
<body><div class="book">{render('pages.html')}</div><script>{script}</script></body></html>'''


def typeset(html):
    with tempfile.TemporaryDirectory(dir=SITE) as temp, sync_playwright() as playwright:
        draft = Path(temp) / 'print.html'
        draft.write_text(html, encoding='utf-8')
        browser = playwright.chromium.launch()
        page = browser.new_page(offline=True, viewport={'width': 1440, 'height': 1008})
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.emulate_media(media='print')
        page.goto(draft.as_uri())
        page.evaluate('''async () => {
            await Promise.all([...document.fonts].map(f => f.load()));
            await document.fonts.ready;
            measureFigures();
        }''')
        if errors:
            raise ValueError(errors)
        result = page.evaluate((SOURCE / 'measure.js').read_text('utf-8'))
        if result['overflow']:
            raise ValueError(result['overflow'])
        result['pdf'] = page.pdf(prefer_css_page_size=True, print_background=True, tagged=True)
        browser.close()
        return result


def pdf_bytes(result):
    with fitz.open(stream=result['pdf'], filetype='pdf') as pdf:
        pages = result['pages']
        if len(pdf) != len(pages) or len(pdf) != 24:
            raise ValueError('Unexpected pagination')
        pdf.set_toc([[1, p['title'], i+1] for i, p in enumerate(pages)])
        pdf.set_metadata({'title': '舟汐体 · 字体设计手册', 'author': 'boatylab',
                          'subject': '字形与内白、五档字重、墨色轴 GRAD 及排印实例',
                          'creator': f'Boaty Tide {VERSION}', 'keywords': 'Boaty Tide, 舟汐体, OpenType, GRAD'})
        for i, page in enumerate(pdf):
            if i == 1:
                continue
            box = fitz.Rect(*[n * .75 for n in pages[i]['link']])
            page.insert_link({'kind': fitz.LINK_GOTO, 'from': box, 'page': 1, 'to': fitz.Point(0, 0)})
        return pdf.tobytes(garbage=4, deflate=True, no_new_id=True)


def subsets(fonts, text):
    """Retain the license, bearings, kerning and substitutions of all printed runs."""
    for weight, font in fonts.items():
        opt = subset.Options()
        opt.name_IDs = ['*']
        opt.name_languages = ['*']
        opt.layout_features = ['*']
        opt.recalc_timestamp = False
        sub = subset.Subsetter(options=opt)
        chars = text[str(weight)]
        missing = set(map(ord, chars)).difference(font.getBestCmap())
        if missing:
            raise ValueError(f'Missing glyphs at {weight}: {missing}')
        sub.populate(text=chars)
        sub.subset(font)
        font.flavor = 'woff2'
        buf = io.BytesIO()
        font.save(buf)
        yield f'book-{weight}.woff2', buf.getvalue()


def main():
    from check import check_local_forms, verify

    with ExitStack() as stack:
        def open_font(name):
            return stack.enter_context(TTFont(ROOT / 'fonts' / name, recalcTimestamp=False))
        fonts = {wt: open_font(f'ttf/BoatyTide-{style}.ttf') for wt, style in STYLES.items()}
        grade = open_font('grade/BoatyTide-Grade.ttf')
        data, extensions = context(fonts, grade)
        result = typeset(print_source(data, extensions))
        pdf = pdf_bytes(result)
        with fitz.open(stream=pdf, filetype='pdf') as doc:
            verify(doc, data, extensions)
            pix = doc[0].get_pixmap(matrix=fitz.Matrix(4/3, 4/3), alpha=False)
            image = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
        reader = (SOURCE / 'reader.html').read_text('utf-8').replace('<!-- PAGES -->', result['html'])
        # Load the layout belonging to this edition even when an earlier stylesheet is cached.
        for name in ('pages.css', 'narrow.css'):
            reader = reader.replace(f'href="{name}"', f'href="{name}?v={VERSION}"')
        output = dict(subsets(fonts, result['text']))
        check_local_forms(output['book-400.woff2'])
        output['BoatyTide.pdf'] = pdf
        output['index.html'] = reader.encode('utf-8')
        for name, blob in output.items():
            (SITE / name).write_bytes(blob)
            print(f'{name:<22} {len(blob):,} bytes')
        image.save(SITE / 'inside.webp', lossless=True, method=6)


if __name__ == '__main__':
    main()
