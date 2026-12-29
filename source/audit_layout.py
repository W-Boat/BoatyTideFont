"""Check five assembled TTFs with HarfBuzz, Skia PathOps and GEOS."""
import argparse
import json
from itertools import product
from pathlib import Path
from string import ascii_letters, digits, punctuation
import unicodedata as ud

import uharfbuzz as hb

from probe import Probe, STYLES, LATIN_MARKS, SRC, WEST, OPEN, CLOSE, STOPS


def check(ok, *details):
    if not ok:
        raise ValueError(details)


def alphabet(p):
    return [c for c in p.cmap if c.isalpha() and
            (c in ascii_letters or 0xc0 <= ord(c) <= 0x052f or 0x1e00 <= ord(c) <= 0x1eff)]


def pair_report(p):
    report = p.scan(p.groups(), 24)
    counts = report['counts']
    pairs = sum(n for k, n in counts.items() if not k.endswith(('_kern', '_contacts')))
    core = sum(counts[key] for key in ['latn', 'west', 'grek', 'cyrl', 'hani'])
    return dict(pairs=pairs, core_pairs=core, counts=counts, contacts=len(report['contacts']),
                contact_pairs=report['contacts'], closest=list(report['near'].items())[:12])


def mark_edges(p, item):
    g = p.glyf[item.name]
    return g.yMin + item.y, g.yMax + item.y


def stacks(p):
    # q has no precomposed equivalents for the 16 tested marks. All 256
    # ordered pairs should survive as two separately positioned glyphs.
    same_side = opposite = contacts = 0
    min_gap = 10000
    for a, b in product(LATIN_MARKS, repeat=2):
        text = 'q' + a + b
        shaped = p.shape(text)
        check(len(shaped) == 3 and all(m.advance == 0 for m in shaped[1:]), text, shaped)
        m1, m2 = shaped[1:]
        if (ord(a) < 0x320) == (ord(b) < 0x320):
            same_side += 1
            first, second = mark_edges(p, m1), mark_edges(p, m2)
            separation = max(first[0] - second[1], second[0] - first[1])
            if separation <= 0 and p.gap(m1, m2) <= 0:
                contacts += 1
            min_gap = min(min_gap, separation)
        else:
            opposite += 1
            check({m1, m2} == {p.shape('q'+a)[1], p.shape('q'+b)[1]}, text, shaped)
    return dict(same_side=same_side, opposite_side=opposite, same_side_contacts=contacts,
                minimum_same_side_bbox_gap=min_gap)


def neighbors(p):
    # Every combination, including precomposed output and marks resolving to
    # a single glyph. Only intersections *between* the two clusters count.
    letters = ascii_letters + punctuation + 'ſẛ’”‘“ĵǰĭǐịįıȷјіЇїιϊΐщцдΛκλ'
    bases = 'ijıȷlfIrtιϊїіјŗLḷḸīïį'
    checked = 0
    contacts = []
    for left, base, mark in product(letters, bases, LATIN_MARKS):
        for leading, text in [(True, left+base+mark), (False, base+mark+left)]:
            seq = p.shape(text)
            checked += 1
            if leading:
                collisions = any(p.gap(seq[0], b, 0) <= 0 for b in seq[1:])
            else:
                collisions = any(p.gap(a, seq[-1], 0) <= 0 for a in seq[:-1])
            if collisions:
                contacts.append(text)
    return dict(tested=checked, contacts=len(contacts), examples=contacts[:8])


def mark_contexts(p):
    # Force a single shaping run so that both sides of a mixed-script triplet
    # are actually visible to the contextual lookup.
    contacts = []
    checked = 0
    for s in ['ſϊ\u030b', 'ſι\u0304', 'ſι\u0306', 'ſї\u0304', 'ſr\u0303',
              'ſī\u0303', 'fj\u0306', 'fï\u0304', 'ſı\u0303T', 'Tj\u0303V',
              '/L\u0304', '(ḷ\u0303', 'fȷ\u0308', 'fī\u0304', 'Vj\u0308T']:
        shaped = p.shape(s)
        checked += 1
        if p.gap(shaped[0], shaped[2]) <= 0 or (len(shaped) == 4 and p.gap(shaped[2], shaped[3]) <= 0):
            contacts.append(s)
    iota_gaps = []
    for a, mark in product('ſẛ', '\u0303\u0304\u0306'):
        left, _, accent = p.shape(a + 'ι' + mark)
        iota_gaps.append(p.gap(left, accent))
    tittle_errors = [s for s in ('i\u0307\u0301', 'j\u0304', 'i\u0323\u0304', 'i\u0328\u0304',
                                 'і\u0304', 'ј\u0308')
                     if p.shape(s)[0].name != p.cmap['ı' if s[0] in 'iі' else 'ȷ']]
    return dict(additional_triplets=checked, contacts=contacts, tittle_errors=tittle_errors,
                iota_mark_tests=len(iota_gaps), minimum_iota_mark_gap=round(min(iota_gaps), 2))


def context(p):
    tags = {tag: sorted({r.FeatureTag for r in p.font[tag].table.FeatureList.FeatureRecord})
            for tag in ('GSUB', 'GPOS')}
    check({'ss01', 'ccmp', 'locl', 'calt'} <= set(tags['GSUB']), 'substitution features', tags)
    check({'kern', 'mark', 'mkmk'} <= set(tags['GPOS']) and 'GDEF' in p.font,
          'positioning features', tags)
    sail = p.cmap['\ue000']
    check(p.glyf[sail].numberOfContours > 0 and sail != p.cmap['a'], 'sail drawing')
    check(p.shape('\ue000')[0].name == sail and p.shape('\ue000') == p.shape('\ue000', ss01=True), 'PUA')
    allowed = 0
    for variant in ['boatylab', 'BoatyLab', 'Boatylab', 'boatyLab']:
        for script, opening, closing in [('latn', '', ''), ('latn', '“', '”'), ('latn', '(', ')'),
                                         ('hani', '舟', '潮'), ('hani', '「', '」'), (None, '舟', '。')]:
            text = opening + variant + closing
            patched = opening + variant[:2] + '\ue000' + variant[3:] + closing
            alt = p.shape(text, script, ss01=True)
            check(alt == p.shape(patched, script), 'PUA matching', text)
            check(sum(g.name == sail for g in alt) == 1, 'ss01', text)
            check(all(g.name != sail for g in p.shape(text, script)), 'ss01 default off', text)
            allowed += 1
    rejected = []
    for text in ['a boat bay', 'boat', 'boaty', 'xboatylab', 'myboatylabx', 'boatylabs', 'BoatyLab2',
                 '2BoatyLab', '_boatylab', 'boatyLab_', 'éboatylab', 'boatylabΓ', 'жboatylab',
                 'boatylab\u0326', 'boatylabboatylab', 'Ґboatylab', 'boatylabґ', 'Ђboatylab', 'boatylabЏ',
                 'əboatylab', 'boatylabέ', 'boatylab\u0324', 'ə\u0301boatylab', 'boatylabɔ\u0300']:
        if p.shape(text, ss01=True) != p.shape(text):
            rejected.append(text)
    counts = [sum(g.name == sail for g in p.shape('boatylab/BoatyLab', s, ss01=True))
              for s in ['hani', 'latn']]
    check(counts == [2, 2], 'repeated sail', counts)
    for script in ['latn', 'grek', 'cyrl']:
        for c in WEST:
            west = p.shape(c, script)
            east = p.shape(c, 'hani')
            check(west != east and p.shape(c, script, locl=False) == east, 'locl', script, c)
            check(east[0].advance == 1000 and west[0].advance < 1000, 'punctuation widths', c)
    for s in ['00:00', '7:01', '12:34:56', '1:2:3', '舟7:20']:
        plain = p.shape(s, None, calt=False)
        on = p.shape(s, None)
        check([i for i, pair in enumerate(zip(plain, on)) if pair[0] != pair[1]] ==
              [i for i, c in enumerate(s) if c == ':'], 'colon.time', s)
        check([g.advance for g in on] == [g.advance for g in plain], 'calt widths', s)
    for s in [':3', '3:', 'A:B', '7::30', '12：30', '12: 30', 'http://']:
        check(p.shape(s) == p.shape(s, calt=False), 'colon false trigger', s)
    return dict(features=tags, ss01_contexts=allowed, ss01_false_triggers=rejected, locl=True, calt=True,
                tone_advances={c: p.shape('舟'+c, 'hani')[-1].advance for c in '〮〯'})


def spacing(p):
    digits_run = p.shape(digits)
    check(len({g.advance for g in digits_run}) == 1 and digits_run == p.shape(digits, kern=False),
          'tabular figures', digits_run)
    deltas = {}
    av, ff = {300: (-77, 18), 400: (-77, 18), 500: (-72, 17),
              600: (-67, 15), 700: (-62, 14)}[p.weight]
    for s, expected in [('AV', av), ('ff', ff), ('。，', -433), ('。（', -505), ('（「', -432)]:
        script = 'latn' if s.isascii() else 'hani'
        plain, kerned = p.shape(s, script, kern=False), p.shape(s, script)
        delta = kerned[0].advance - plain[0].advance
        deltas[s] = delta
        check(delta == expected, 'kerning', s, delta, expected)
    # Repeated letters and marks exercise both incoming and outgoing kern.
    repeated = ascii_letters + digits + OPEN + CLOSE + STOPS + 'ſĭįĵȷχΛЩщУїј\ue000'
    for c in repeated:
        script = 'hani' if c in OPEN + CLOSE + STOPS else None
        run = p.shape(c*3, script)
        check(len(run) == 3 and run[1].x - run[0].x == run[2].x - run[1].x > 0,
              'repeated glyph spacing', c, run)
        check(all(p.gap(a, b, 0) > 0 for a, b in zip(run, run[1:])), 'repeat contact', c)
    seam = p.gap(*p.shape('__'))
    check(seam >= 0, 'underscore overlaps', seam)
    return dict(figure_width=digits_run[0].advance, kerning=deltas,
                repeated_triplets=len(repeated), underscore_seam=round(seam, 2))


def equivalence(p):
    test = [c for c in alphabet(p) if len(ud.normalize('NFD', c)) > 1]
    mismatch = [c for c in test if any(p.shape(c, script) != p.shape(ud.normalize('NFD', c), script)
                                        for script in ('latn', 'cyrl', 'grek'))]
    return dict(total=len(test), mismatches=mismatch)


def run(weight, target):
    new = Probe(weight, source=target)
    out = dict(weight=weight, style=STYLES[weight], sha256=new.sha256,
               version=new.font['name'].getDebugName(5))
    report = dict(contexts=context(new), spacing=spacing(new), decomposition=equivalence(new),
                  stacks=stacks(new), mark_neighbors=neighbors(new),
                  extra_mark_checks=mark_contexts(new), letter_and_punctuation_pairs=pair_report(new))
    out['revised'] = report
    pairs = report['letter_and_punctuation_pairs']
    print(weight, 'pairs', pairs['pairs'], 'contacts', pairs['contacts'],
          report['mark_neighbors']['contacts'], report['stacks']['same_side_contacts'],
          'NFD', report['decomposition'], flush=True)
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--target', type=Path, default=SRC)
    ap.add_argument('--report', type=Path, default=Path('build/校验/layout-final.json'))
    ap.add_argument('--weights', type=int, nargs='+', choices=STYLES, default=list(STYLES))
    opts = ap.parse_args()
    result = {'engine': 'HarfBuzz ' + hb.version_string(), 'units_per_em': 1000,
              'source': 'TTF', 'weights': [run(w, opts.target) for w in opts.weights]}
    dest = opts.report
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    for data in result['weights']:
        r = data['revised']
        check(not r['contexts']['ss01_false_triggers'], 'word boundary', data['weight'])
        check(set(r['contexts']['tone_advances'].values()) == {250}, 'tone marks', data['weight'])
        check(not r['decomposition']['mismatches'], 'NFD', data['weight'])
        check(not r['stacks']['same_side_contacts'], 'stack contacts', data['weight'])
        check(r['stacks']['minimum_same_side_bbox_gap'] >= 31, 'stacking', data['weight'])
        check(not r['extra_mark_checks']['contacts'], 'mixed narrow contexts', r['extra_mark_checks'])
        check(r['extra_mark_checks']['minimum_iota_mark_gap'] > 0, 'iota marks', data['weight'])
        check(not r['extra_mark_checks']['tittle_errors'], 'tittles', r['extra_mark_checks'])
        check(not r['mark_neighbors']['contacts'], 'neighbor contacts', r['mark_neighbors'])
        check(r['letter_and_punctuation_pairs']['core_pairs'] >= 299139, 'pair coverage', data['weight'])
        check(not r['letter_and_punctuation_pairs']['contacts'], 'pair contacts', data['weight'])
