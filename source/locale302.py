"""Compile regional substitutions, variation sequences and vertical metrics from UFO glyph names."""
from copy import deepcopy
from functools import lru_cache
import json
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools.ttLib.tables import otTables as ot
from fontTools.otlLib import builder as otb
from fontTools.unicodedata import script as unicode_script
from fontdata import HERE

@lru_cache(None)
def data():
    return json.loads((HERE / 'data' / 'layout.json').read_bytes())

def variants():
    return {int(vs): [(c, n) for c, n in row] for vs, row in data()['uvs'].items()}

def add_lookup(table, lookup):
    index = len(table.LookupList.Lookup)
    table.LookupList.Lookup.append(lookup)
    table.LookupList.LookupCount = index + 1
    return index

def feature(table, tag, indices):
    records = table.FeatureList.FeatureRecord
    item = ot.FeatureRecord()
    item.FeatureTag = tag
    item.Feature = ot.Feature()
    item.Feature.FeatureParams = None
    item.Feature.LookupListIndex = indices
    item.Feature.LookupCount = len(indices)
    records.append(item)
    table.FeatureList.FeatureCount = len(records)
    return len(records)-1

def sort_features(table):
    records = table.FeatureList.FeatureRecord
    order = sorted(range(len(records)), key=lambda i: records[i].FeatureTag)
    remap = {old: i for i, old in enumerate(order)}
    records[:] = [records[i] for i in order]
    for item in table.ScriptList.ScriptRecord:
        script = item.Script
        for lang in [script.DefaultLangSys] + [s.LangSys for s in script.LangSysRecord]:
            if not lang:
                continue
            lang.FeatureIndex = sorted({remap[k] for k in lang.FeatureIndex})
            lang.FeatureCount = len(lang.FeatureIndex)
            if lang.ReqFeatureIndex != 65535:
                lang.ReqFeatureIndex = remap[lang.ReqFeatureIndex]

def word_boundaries(font, mapping, spec):
    # ss01 uses two ignore rules around the wordmark. Include new letters,
    # combining marks and the phonetic ligatures produced earlier by ccmp.
    sub = font['GSUB'].table
    feature, = [r.Feature for r in sub.FeatureList.FeatureRecord if r.FeatureTag == 'ss01']
    index, = feature.LookupListIndex
    left, right, _ = sub.LookupList.Lookup[index].SubTable
    before, after = left.BacktrackCoverage[-1], right.LookAheadCoverage[-1]
    assert left.Format == right.Format == 3 and before.glyphs == after.glyphs
    edges = set(before.glyphs)
    for cp, name in mapping.items():
        if (0x0300 <= cp <= 0x036f or 0x02c6 <= cp <= 0x02cb or cp == 0x02dc or
                (chr(cp).isalpha() and unicode_script(chr(cp)) in ('Latn', 'Grek', 'Cyrl'))):
            edges.add(name)
    edges.update(n for source, n in spec['ccmp'].items() if set(source.split()) <= edges)
    before.glyphs = sorted(edges, key=font.getGlyphID)
    after.glyphs = before.glyphs.copy()


def regional(font, spec):
    sub = font['GSUB'].table
    loc = spec['locl']
    comp = {tuple(keys.split(' ')): n for keys,n in spec['ccmp'].items()}
    vertical = spec['vert']
    assert not set(vertical).intersection(vertical.values()), 'vertical substitutions must be idempotent'
    # Build all lookups in execution order. Split the single substitutions to
    # leave space in each 16-bit coverage offset, even with sparse glyph IDs.
    liga = add_lookup(sub, otb.buildLookup([otb.buildLigatureSubstSubtable(comp)]))
    ccmp, = [r.Feature for r in sub.FeatureList.FeatureRecord if r.FeatureTag == 'ccmp']
    ccmp.LookupListIndex.append(liga)
    ccmp.LookupCount = len(ccmp.LookupListIndex)
    items = sorted(loc.items(), key=lambda x:font.getGlyphID(x[0]))
    local = add_lookup(sub, otb.buildLookup([otb.buildSingleSubstSubtable(dict(items[k:k+2900]))
                                           for k in range(0, len(items), 2900)], table='GSUB', extension=True))
    vertical_index = add_lookup(sub, otb.buildLookup([otb.buildSingleSubstSubtable(vertical)]))
    vert = feature(sub, 'vert', [vertical_index])
    vrt2 = feature(sub, 'vrt2', [vertical_index])
    jan = feature(sub, 'locl', [local])
    for script_record in sub.ScriptList.ScriptRecord:
        script = script_record.Script
        script.DefaultLangSys.FeatureIndex.extend([vert, vrt2])
        language = ot.LangSysRecord()
        language.LangSysTag = 'JAN '
        language.LangSys = deepcopy(script.DefaultLangSys)
        language.LangSys.FeatureIndex.append(jan)
        script.LangSysRecord.append(language)
        script.LangSysCount = len(script.LangSysRecord)
    sort_features(sub)

def diacritics(font, weight, mapping):
    # The first three classes retain the original anchor positions. The final
    # classes cover the right edge, the midline and the second half of tie bars.
    anchors = json.loads((HERE / 'data' / f'anchors-{weight}.json').read_bytes())
    # New independent spacing accents share the caron's attachment classes.
    # Ґ and ґ inherit the stem and advance of Г and г but have a raised arm.
    for cp, model in ((0x02ca, 0x02c7), (0x02cb, 0x02c7), (0x02c6, 0x02c7),
                      (0x02dc, 0x02c7), (0x0490, 0x0413), (0x0491, 0x0433)):
        name = mapping[cp]
        row = deepcopy(anchors['bases'][mapping[model]])
        glyph = font['glyf'][name]
        row[0][1] = glyph.yMax + 52
        row[1][1] = glyph.yMin - 59
        row[2][1] = glyph.yMin + 27
        row[3] = [glyph.xMax - 34, glyph.yMax + 46]
        row[5][1] = max(row[5][1], glyph.yMax + 49)
        anchors['bases'][name] = row
    bases = {n: {i:otb.buildAnchor(*a) for i,a in enumerate(row) if a is not None}
             for n,row in anchors['bases'].items()}
    marks = {n: (i,otb.buildAnchor(x,y)) for n,(i,x,y,_,_) in anchors['marks'].items()}
    gdef = font['GDEF'].table
    gm = font.getReverseGlyphMap()
    classes = gdef.GlyphClassDef.classDefs
    for name in bases:
        classes[name] = 1
    for name in set(marks) | {mapping[i] for i in [0x3099,0x309a,0x302a,0x302b,0x302c,0x302d]}:
        classes[name] = 3
    gpos = font['GPOS'].table
    lookups = gpos.LookupList.Lookup
    features = {r.FeatureTag: r.Feature.LookupListIndex for r in gpos.FeatureList.FeatureRecord}
    main, = features['mark']
    stacked = features['mkmk']
    assert [lookups[i].LookupType for i in [main, *stacked]] == [4,6,6]
    orig = lookups[main].SubTable[0]
    assert set(orig.BaseCoverage.glyphs) <= set(bases) and set(orig.MarkCoverage.glyphs) <= set(marks)
    lookups[main].SubTable[0] = otb.buildMarkBasePosSubtable(marks, bases, gm)
    for index, groups in enumerate(((0,), (1,2))):
        mark = {n:(groups.index(i),a) for n,(i,a) in marks.items() if i in groups}
        coverage = otb.buildCoverage(mark, gm)
        lookup = lookups[stacked[index]]
        gdef.MarkGlyphSetsDef.Coverage[lookup.MarkFilteringSet] = coverage
        table = lookup.SubTable[0]
        table.Mark1Coverage = table.Mark2Coverage = coverage
        table.Mark1Array = otb.buildMarkArray(mark, gm)
        table.Mark2Array = ot.Mark2Array()
        table.Mark2Array.Mark2Record = [otb.buildMark2Record(
            [otb.buildAnchor(*anchors['marks'][n][3:]) for _ in groups]) for n in coverage.glyphs]
        table.Mark2Array.Mark2Count = len(coverage.glyphs)

def apply_layout(font, weight, mapping):
    spec = data()
    table = CmapSubtable.newSubtable(14)
    table.platformID,table.platEncID,table.language = 0,5,0xff
    table.cmap = {}
    table.uvsDict = variants()
    font['cmap'].tables.append(table)
    font['OS/2'].ulCodePageRange1 |= 1 << 17
    word_boundaries(font, mapping, spec)
    regional(font, spec)
    diacritics(font, weight, mapping)
    fb = FontBuilder(font=font)
    fb.setupVerticalHeader(ascent=500, descent=-500, lineGap=0)
    metrics = {}
    for name in font.getGlyphOrder():
        glyph = font['glyf'][name]
        adv = 1000 if font['hmtx'][name][0] else 0
        top = glyph.yMax if glyph.numberOfContours else 0
        metrics[name] = (adv, 880 - top)
    fb.setupVerticalMetrics(metrics)
