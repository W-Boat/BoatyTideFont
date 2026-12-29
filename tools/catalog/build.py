"""Build the standalone glyph catalogue with `python tools/catalog/build.py`.

Requires Python 3.10+ and fontTools. Both the .ttf files and the complete
《通用规范汉字表》 character list are resolved relative to this script.
"""

import json
import unicodedata
from contextlib import ExitStack
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.unicodedata import block

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STYLES = ('Light', 'Regular', 'Medium', 'SemiBold', 'Bold')
PUNCTUATION = {':': '时间冒号', '·': '西文间隔号', '‘': '西文左单引号', '’': '西文右单引号',
               '“': '西文左双引号', '”': '西文右双引号', '…': '西文省略号'}
FORMS = {'ccmp': '组合字形', 'locl': '日文字形', 'vert': '竖排字形', 'uvs': '变体字形'}
HAN = 'CJK Unified Ideographs'
LABELS = {
    'Basic Latin': '基础拉丁', 'Latin-1 Supplement': '拉丁补充',
    'Latin Extended-A': '拉丁扩展 A', 'Latin Extended-B': '拉丁扩展 B',
    'Latin Extended Additional': '拉丁增补', 'Spacing Modifier Letters': '修饰符号',
    'Combining Diacritical Marks': '组合附标', 'Greek and Coptic': '希腊字母',
    'Cyrillic': '西里尔字母', 'General Punctuation': '常用标点',
    'Superscripts and Subscripts': '上下标', 'Currency Symbols': '货币符号',
    'Letterlike Symbols': '类字母符号', 'Number Forms': '数字形式', 'Arrows': '箭头',
    'Mathematical Operators': '数学运算', 'Miscellaneous Technical': '技术符号',
    'Enclosed Alphanumerics': '带圈及带括号的英数', 'Box Drawing': '制表线',
    'Block Elements': '方块元素', 'Geometric Shapes': '几何图形',
    'Miscellaneous Symbols': '其他符号', 'Kangxi Radicals': '康熙部首',
    'CJK Symbols and Punctuation': '中日韩符号与标点', 'Hiragana': '平假名',
    'Katakana': '片假名', 'Bopomofo': '注音',
    'Enclosed CJK Letters and Months': '带括号的汉字', HAN: '中日韩统一表意文字',
    'Private Use Area': '私用区', 'Vertical Forms': '竖排标点字符',
    'CJK Compatibility Forms': '中日韩兼容形式', 'Halfwidth and Fullwidth Forms': '半角与全角形式',
    'IPA Extensions': '国际音标扩展', 'Greek Extended': '希腊扩展', 'Control Pictures': '控制符图形',
    'Dingbats': '装饰符号', 'Miscellaneous Mathematical Symbols-B': '其他数学符号 B',
    'Supplemental Arrows-B': '补充箭头 B', 'CJK Radicals Supplement': '中日韩部首补充',
    'Kanbun': '汉文训点', 'Katakana Phonetic Extensions': '片假名语音扩展',
    'CJK Compatibility': '中日韩兼容符号', 'CJK Compatibility Ideographs': '兼容汉字',
    'CJK Compatibility Ideographs Supplement': '兼容汉字补充',
    'Kana Supplement': '假名补充', 'Kana Extended-A': '假名扩展 A', 'Kana Extended-B': '假名扩展 B',
    'Small Kana Extension': '小假名扩展', 'Enclosed Ideographic Supplement': '带圈表意文字补充',
    **{f'{HAN} Extension {letter}': f'汉字扩展 {letter}' for letter in 'ABCDEFG'},
}


def outlines(sets, glyph):
    result = []
    for glyph_set in sets:
        pen = SVGPathPen(glyph_set)
        glyph_set[glyph].draw(pen)
        result.append(pen.getCommands())
    return result


def substitutions(font):
    """Keep every input, including aliases and default UVS entries, indexed by text."""
    cmap = font.getBestCmap()
    chars = {name: chr(cp) for cp, name in cmap.items()}
    gsub = font['GSUB'].table
    lookups = gsub.LookupList.Lookup
    features = gsub.FeatureList.FeatureRecord
    rules = {tag: {} for tag in (*FORMS, 'legacy')}

    def add(tag, text, name):
        if text in rules[tag]:
            raise ValueError(f'Duplicate {tag} input {text!r}')
        rules[tag][text] = font.getGlyphID(name)

    def subtables(indices, tag):
        for index in indices:
            feature = features[index]
            if feature.FeatureTag == tag:
                for n in feature.Feature.LookupListIndex:
                    for table in lookups[n].SubTable:
                        yield getattr(table, 'ExtSubTable', table)

    # The Western punctuation and time colon need surrounding text to shape.
    vertical = {n for feature in features if feature.FeatureTag in ('vert', 'vrt2')
                for n in feature.Feature.LookupListIndex}
    for index, lookup in enumerate(lookups):
        if lookup.LookupType == 1 and index not in vertical:
            for table in lookup.SubTable:
                for src, dst in table.mapping.items():
                    if chars.get(src) in PUNCTUATION and dst not in chars:
                        add('legacy', chars[src], dst)

    japanese = [i for script in gsub.ScriptList.ScriptRecord if script.ScriptTag == 'hani'
                for lang in script.Script.LangSysRecord if lang.LangSysTag == 'JAN '
                for i in lang.LangSys.FeatureIndex]
    for table in subtables(japanese, 'locl'):
        for src, dst in table.mapping.items():
            add('locl', chars[src], dst)

    # Some vertical substitutions start at a combined kana or a punctuation UVS.
    sources = chars.copy()
    for table in font['cmap'].tables:
        if table.format == 14:
            for selector, pairs in table.uvsDict.items():
                for cp, name in pairs:
                    text = chr(cp) + chr(selector)
                    add('uvs', text, name or cmap[cp])
                    if name:
                        sources.setdefault(name, text)
    indices = range(len(features))
    for table in subtables(indices, 'ccmp'):
        for first, ligatures in getattr(table, 'ligatures', {}).items():
            for lig in ligatures:
                if lig.LigGlyph not in chars:
                    text = ''.join(chars[n] for n in [first, *lig.Component])
                    add('ccmp', text, lig.LigGlyph)
                    sources[lig.LigGlyph] = text
    for table in subtables(indices, 'vert'):
        for src, dst in table.mapping.items():
            add('vert', sources[src], dst)

    if set(rules['legacy']) != PUNCTUATION.keys():
        raise ValueError('Incomplete contextual punctuation')
    counts = {tag: len(rules[tag]) for tag in FORMS}
    version = font['name'].getDebugName(5)
    if version in ('Version 3.002', 'Version 3.003') and counts != dict(ccmp=227, locl=8762, vert=290, uvs=14787):
        raise ValueError(f'Unexpected {version.removeprefix("Version ")} substitutions: {counts}')
    return rules


def catalogue(fonts):
    regular = fonts[1]
    cmap = regular.getBestCmap()
    order = regular.getGlyphOrder()
    rules = substitutions(regular)
    for style, font in zip(STYLES, fonts, strict=True):
        if (font.getBestCmap() != cmap or font.getGlyphOrder() != order or
                font['name'].getDebugName(5) != regular['name'].getDebugName(5) or
                (font is not regular and substitutions(font) != rules)):
            raise ValueError(f'{style} has inconsistent release, mappings or glyph IDs')
        if font['head'].unitsPerEm != 1000:
            raise ValueError(f'{style} must have 1000 units per em')

    standard = ''.join((HERE / 'standard.txt').read_text(encoding='utf-8').split())
    if len(standard) != 8105 or len(set(standard)) != 8105 or set(map(ord, standard)) - cmap.keys():
        raise ValueError('Expected 8105 unique, mapped standard characters')

    metrics = [f['hmtx'] for f in fonts]
    sets = [f.getGlyphSet() for f in fonts]
    blocks, properties = {}, {}
    for cp, glyph in sorted(cmap.items()):
        char = chr(cp)
        group = block(cp)
        blocks.setdefault(group, []).append(char)
        widths = [table[glyph][0] for table in metrics]
        # The Han entries share the same advance and algorithmic Unicode names.
        if group.startswith(HAN):
            if set(widths) != {1000}:
                raise ValueError(f'Unexpected Han width at U+{cp:04X}')
            continue

        name = 'SAIL' if cp == 0xE000 else unicodedata.name(char)
        entry = [name, widths if len(set(widths)) > 1 else widths[0]]
        category = unicodedata.category(char)
        if category == 'Zs' or cp == 0xFFA0:
            entry.append('space')
        # Shape these directly. Browsers can hide the soft hyphen or silently
        # attach an isolated combining mark to a fallback dotted circle.
        elif category in ('Mn', 'Mc', 'Cf'):
            entry.extend(['mark' if category != 'Cf' else 'soft', outlines(sets, glyph)])
        properties[cp] = entry

    groups = []
    for key, chars in blocks.items():
        item = {'label': LABELS[key], 'chars': ''.join(chars)}
        if key.startswith(HAN):
            item['han'] = 'basic' if key == HAN else 'extension'
        groups.append(item)

    # One row per glyph in the atlas. Several rules may lead to that same row,
    # or to a glyph that already has a Unicode code point.
    forms = {0: ('legacy', '')}
    for tag, inputs in rules.items():
        for text, gid in inputs.items():
            forms.setdefault(gid, (tag, text))
    encoded = set(cmap.values())
    extras = []
    for gid, name in enumerate(order):
        if name in encoded:
            continue
        if gid not in forms:
            raise ValueError(f'No rendering rule for GID {gid}')
        tag, text = forms[gid]
        label = FORMS[tag] if tag != 'legacy' else PUNCTUATION.get(text, '.notdef')
        entry = {'gid': gid, 'label': label, 'kind': tag, 'text': text,
                 'widths': [table[name][0] for table in metrics]}
        if tag == 'legacy':
            entry['paths'] = outlines(sets, name)
        extras.append(entry)
    gids = [regular.getGlyphID(cmap[cp]) for cp in sorted(cmap)]
    return {'blocks': groups, 'properties': properties, 'standard': standard,
            'extras': extras, 'gids': gids, 'rules': rules}


def main():
    with ExitStack() as stack:
        fonts = [stack.enter_context(TTFont(ROOT / 'fonts' / 'ttf' / f'BoatyTide-{style}.ttf'))
                 for style in STYLES]
        data = catalogue(fonts)
    target = ROOT / 'glyphs' / 'catalog.js'
    target.parent.mkdir(exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    target.write_text('// Generated by tools/catalog/build.py\nwindow.BoatyTideCatalog = '
                      + payload + ';\n', encoding='utf-8', newline='\n')
    chars = sum(len(group['chars']) for group in data['blocks'])
    print(f"{target.name}: {chars:,} code points in {len(data['blocks'])} blocks, "
          f"{len(data['extras'])} unencoded glyphs, {target.stat().st_size:,} bytes")


if __name__ == '__main__':
    main()
