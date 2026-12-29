"""Shape Japanese in the desktop and OTS-decoded web fonts without fallback."""
import argparse
import gc
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unicodedata as ud

from fontTools.ttLib import TTFont
import ots
import uharfbuzz as hb

from fontdata import HERE, STYLES, read_version
from locale302 import data, variants


def load(name):
    return json.loads((HERE / 'data' / (name + '.json')).read_bytes())


def repertoire():
    sets = load('standards')
    sets['Unicode 17.0 Hiragana + Katakana'] = [chr(cp) for cp in load('kana17')]
    sets['Mathematics'] = [chr(cp) for cp in load('math')]
    counts = {'JIS X 0201': 158, 'JIS X 0208': 6879, 'JIS X 0212': 6067,
              'JIS X 0213:2004-1': 8797, 'JIS X 0213:2004-2': 2436, 'CP932': 7484,
              'kJoyoKanji': 2136, 'kJinmeiyoKanji': 863, 'Unicode 17.0 Hiragana + Katakana': 702,
              'Mathematics': 75}
    for name, count in counts.items():
        assert len(sets[name]) == len(set(sets[name])) == count, name
    return sets


def test(raw, label):
    f = TTFont(BytesIO(raw))
    assert f['name'].getDebugName(5) == 'Version ' + read_version()
    assert 17 in f['OS/2'].getCodePageRanges()
    cmap, order = f.getBestCmap(), f.getGlyphOrder()
    h = hb.Font(hb.Face(raw))
    h.scale = 1000, 1000
    spec = data()
    features = {r.FeatureTag for r in f['GSUB'].table.FeatureList.FeatureRecord}
    assert features >= {'vert', 'vrt2', 'ccmp', 'locl'}
    assert [s.uvsDict for s in f['cmap'].tables if s.format == 14] == [variants()]
    name_text = {n: chr(c) for c, n in cmap.items()}
    name_text.update({v: ''.join(name_text[n] for n in k.split()) for k, v in spec['ccmp'].items()})
    for ch in '！？：；':
        name_text[spec['alias'][f'side{ord(ch):04X}']] = ch + '\uFE00'
        name_text[spec['locl'][cmap[ord(ch)]]] = ch + '\uFE01'

    def shape(text, language='ja', direction='ltr', features=None):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        buf.language, buf.direction = language, direction
        hb.shape(h, buf, features)
        return [(order[i.codepoint], p.x_advance, p.y_advance, p.x_offset, p.y_offset)
                for i, p in zip(buf.glyph_infos, buf.glyph_positions)]

    def one(text, target, **kw):
        result = shape(text, **kw)
        assert len(result) == 1 and result[0][0] == target, (label, text, target, kw, result)
        return result[0]

    heads = repertoire()
    for cp in set(ord(c) for items in heads.values() for text in items for c in text):
        assert cp in cmap and h.get_nominal_glyph(cp) == f.getGlyphID(cmap[cp]) != 0, (label, hex(cp))
    doubles = [s for s in heads['JIS X 0213:2004-1'] if len(s) == 2]
    assert len(doubles) == 25
    for s in doubles:
        n = spec['ccmp'][' '.join(cmap[ord(c)] for c in s)]
        row = one(s, n)
        assert row[1] > 0 and (ord(s[0]) < 0x3000 or row[1] == 1000), (s, row)
    for base, target in spec['locl'].items():
        s = name_text[base]
        one(s, target)
        one(s, base, language='zh-Hans')
        one(s, base, language='und')
    for target in spec['ccmp'].values():
        s = name_text[target]
        one(s, target)
        if ord(s[0]) >= 0x3000:
            v = one(s, spec['vert'].get(target, target), direction='ttb')
            assert v[1:3] == (0, -1000), (label, s, v)
    composed = [chr(c) for c in range(0x3040, 0x3100) if len(ud.normalize('NFD', chr(c))) == 2]
    for s in composed:
        for direction in ('ltr', 'ttb'):
            assert shape(s, direction=direction) == shape(ud.normalize('NFD', s), direction=direction), (s, direction)
    for base, target in spec['vert'].items():
        s = name_text[base]
        v = one(s, target, direction='ttb')
        assert v[1:3] == (0, -1000), (label, s, v)
        one(s, target, direction='ltr', features={'vrt2': True})
    vs_count = ivs_count = 0
    for vs, items in variants().items():
        for cp, n in items:
            target = n or cmap[cp]
            assert h.get_variation_glyph(cp, vs) == f.getGlyphID(target), (cp, vs, n)
            s = chr(cp) + chr(vs)
            for language in ('ja', 'zh-Hans'):
                one(s, target, language=language)
            vs_count += 1
            ivs_count += vs >= 0xE0100
    assert (vs_count, ivs_count) == (14787, 14682)
    assert all(f['vmtx'][n][0] == (1000 if f['hmtx'][n][0] else 0) for n in order)
    for text in ('「コーヒーを、もう一杯。」', '東京都葛飾区、辻と髙﨑', 'ゟヿ〻㌬㋿㍿㊿ㇷ゚', '𛀀𛀁𛄟𛅧𠮷𠮟🈀'):
        run = shape(text, direction='ttb')
        assert all(t[0] != '.notdef' and t[1:3] == (0, -1000) for t in run), (text, run)
    grades = []
    if 'fvar' in f:
        examples = ['葛\U000E0100辻\U000E0101骨令直', '舟汐体の「ページ」㌔ㇷ゚', 'A≒B、∫∑√∞']
        def sample():
            return [[(n, a, b) for n, a, b, x, y in shape(text, direction=d)]
                    for text in examples for d in ('ltr', 'ttb')]
        baseline = sample()
        for grade in (-30, 0, 30):
            h.set_variations({'GRAD': grade})
            assert sample() == baseline, grade
            grades.append(grade)
    out = dict(encoded=len(cmap), glyphs=len(order), coverage={k:len(v) for k,v in heads.items()},
               missing=[], regional=len(spec['locl']), combinations=len(spec['ccmp']), jis_pairs=len(doubles),
               kana_composed=len(composed), vertical=len(spec['vert']), uvs=vs_count, ideographic_vs=ivs_count,
               grade_samples=grades, issues=[])
    print(label, out['encoded'], out['regional'], out['uvs'], 'OK', flush=True)
    f.close()
    return out


def main(root):
    result = {'version': read_version(), 'harfbuzz': hb.version_string(), 'files': {}}
    stems = ['BoatyTide-' + style for style in STYLES.values()] + ['BoatyTide-Grade']
    with TemporaryDirectory() as tmp:
        for stem in stems:
            for ext, subdir in (('ttf','TTF'), ('woff2','Web')):
                p = root / ('Variable' if stem.endswith('-Grade') else subdir) / (stem + '.' + ext)
                decoded = p
                if ext == 'woff2':
                    decoded = Path(tmp) / 'font.ttf'
                    ots.sanitize(str(p), str(decoded), capture_output=True, check=True)
                rec = test(decoded.read_bytes(), p.name)
                if ext == 'ttf':
                    reference = rec
                else:
                    assert rec == reference, p.name
                result['files'][p.name] = dict(sha256=sha256(p.read_bytes()).hexdigest(), **rec)
                gc.collect()
    (root / '校验/japanese.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    main(parser.parse_args().root)
