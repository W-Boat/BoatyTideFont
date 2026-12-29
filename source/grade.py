"""Boaty Tide GRAD. Independent duplex ink adjustment around the Regular drawing."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from hashlib import sha256
import json
import time

import numpy as np
from fontTools.ttLib import TTFont
from fontTools.fontBuilder import FontBuilder
from fontTools.otlLib.builder import buildStatTable
from fontTools.ttLib.tables.TupleVariation import TupleVariation

from fontdata import STANDARD, is_han, set_metadata, webfont
from geometry import safe,ink,clean
from outline import clear
from locale302 import data as layout_data

def normals(g):
    # In a clockwise outline the left normal points out. Work in the control
    # polygon, with shorter edges receiving the tangent of their longer neighbor.
    p=np.frombuffer(g.coordinates._a,np.float64).reshape(-1,2)
    tail=np.asarray(g.endPtsOfContours);head=np.r_[0,tail[:-1]+1]
    i=np.arange(len(p));prev=i-1;nxt=i+1;prev[head]=tail;nxt[tail]=head
    e=p[nxt]-p;length=np.hypot(e[:,0],e[:,1]);n=np.column_stack((-e[:,1],e[:,0]))/np.maximum(length,1)[:,None]
    proposal=n[prev]+n;proposal/=np.maximum(.98,.5*np.sum(proposal**2,axis=1))[:,None]
    d=np.minimum(length,length[prev]);blend=np.clip((22-d)/21,0,.95)[:,None]
    for _ in range(3):
        v=proposal[prev];w=proposal[nxt];a=np.clip(1-length/32,0,1)[:,None]
        proposal=proposal*(1-blend)+blend*(proposal+a[prev]*v+a*w)/(1+a+a[prev])
    return p,np.clip(proposal,-1,1)

def shift(g,pts,vec):
    # Test both masters plus the intermediate rounded positions. Keep each
    # point at its original index, including implicit quadratic midpoints.
    h=copy(g);h.coordinates=g.coordinates.copy();data=np.frombuffer(h.coordinates._a,np.float64).reshape(-1,2)
    for sign in (-1,1):
        data[:]=pts+sign*vec
        if not safe(h) or clean((h,(1000,0)))[0] is not h:return False
        data[:]=pts+np.floor(.5+sign*.5*vec)
        if not clear(h):return False
    return True

def collapse_near_contacts(g,p,normal):
    # Freeze neighborhoods with very short joins, including near-coincident
    # off-curve points, and fade smoothly back into the normal stroke.
    tail=np.array(g.endPtsOfContours);idx=np.arange(len(p))+1;idx[tail]=np.r_[0,tail[:-1]+1]
    e=p-p[idx];tiny=np.sum(e*e,axis=1)<100
    if not tiny.any():return normal
    q=p[tiny];diff=p[:,None,:]-q[None,:,:];m=np.min(np.sum(diff**2,axis=2),axis=1)
    return normal*np.clip((np.sqrt(m)-16)/38,0,1)[:,None]

def graded(g,cp):
    p,normal=normals(g);budget=4 if len(p)<330 else 3
    if not (is_han(cp) or 0xf900 <= cp <= 0xfaff):budget=3
    for level in range(budget,0,-1):
        if level==budget-1:normal=collapse_near_contacts(g,p,normal)
        d=np.rint(normal*level).astype(int)
        # Keep close neighbors at their existing distance on narrow characters.
        if cp<0x3400:
            d[:,0]=np.where((p[:,0]<g.xMin+10)|(p[:,0]>g.xMax-10),0,d[:,0])
        if not d.any() or not shift(g,p,d):continue
        base=ink(g);end=[]
        for s in (-1,1):
            h=copy(g);h.coordinates=g.coordinates.copy();np.frombuffer(h.coordinates._a,np.float64).reshape(-1,2)[:]=p+d*s
            end.append(ink(h))
        if 0<end[0]<base<end[1] and end[0]>.79*base and end[1]<1.21*base:
            return d,level,[round(end[0]/base,5),round(end[1]/base,5)]
    return None


def flexible(cp):
    # Preserve anchors, combining marks, tabular rulings, fixed-size icons and
    # punctuation. Latin kerning is frozen, so constrain the body of each letter.
    return (is_han(cp) or 0xf900 <= cp <= 0xfaff or (0x20 <= cp < 0x2460 and chr(cp).isalnum())
            or (0x3041 <= cp <= 0x312F and cp not in (0x3099,0x309a))
            or 0x31f0 <= cp <= 0x31ff or 0x1b000 <= cp <= 0x1b16f)


def setup_axis(font, version, variations):
    for lang, family, style in [(0x804, '舟汐体', '墨色可调'), (0x409, 'Boaty Tide', 'Grade')]:
        for index, value in ((4, family + ' ' + style), (17, style)):
            font['name'].setName(value, index, 3, 1, lang)
    set_metadata(font, version, 'BoatyTide-Grade', variable=True)
    font['name'].setName('BoatyTideGrade', 25, 3, 1, 0x409)
    builder = FontBuilder(font=font)
    title = {'en': 'Ink grade', 'zh': '墨色'}
    samples = [(-30, {'en': 'Light ink', 'zh': '淡墨'}),
               (0, {'en': 'Regular', 'zh': '常规'}),
               (30, {'en': 'Dark ink', 'zh': '浓墨'})]
    instances = [dict(location={'GRAD': x}, stylename=name) for x, name in samples]
    builder.setupFvar([('GRAD', -30, 0, 30, title)], instances)
    values = [dict(value=x, name=name, flags=2 if x == 0 else 0) for x, name in samples]
    buildStatTable(font, [dict(tag='GRAD', name=title, values=values)], macNames=False)
    assert font['fvar'].axes[0].axisNameID >= 256
    builder.setupGvar(variations)


def grade_one(cp, glyph):
    return graded(glyph, cp) if glyph.numberOfContours else None


def grade_glyphs(font, jobs):
    # Deliver results in code point order regardless of worker completion order.
    glyphs = font['glyf']
    items = [(cp, name) for cp, name in sorted(font.getBestCmap().items()) if flexible(cp)]
    items.extend((cp,name) for name,cp in layout_data()['grade'].items())
    assert len({n for _,n in items})==len(items)
    if jobs == 1:
        for cp, name in items:
            yield cp, name, grade_one(cp, glyphs[name])
        return
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        results = pool.map(grade_one, (cp for cp, _ in items),
                           (glyphs[name] for _, name in items), chunksize=64)
        for (cp, name), result in zip(items, results, strict=True):
            yield cp, name, result


def build_grade(root, version, web=True, jobs=1):
    regular = root / 'TTF/BoatyTide-Regular.ttf'
    out = root / 'Variable/BoatyTide-Grade.ttf'
    out.parent.mkdir(exist_ok=True, parents=True)
    start = time.monotonic()
    variations = {}
    counts = Counter()
    keep = []
    fractions = []
    standard_moving = 0
    # Share the small set of distinct displacements across the entire font.
    lut = {(x, y): (x, y) for x in range(-5, 6) for y in range(-5, 6)}
    with TTFont(regular, recalcTimestamp=False) as font:
        total = len(font.getGlyphOrder())
        for cp, name, result in grade_glyphs(font, jobs):
            if not result:
                keep.append(chr(cp))
                continue
            delta, level, ratio = result
            fractions.append(ratio)
            counts[level] += 1
            points = delta.tolist()
            # Four unchanged phantom points preserve all advances.
            variations[name] = [TupleVariation(
                {'GRAD': (min(0, s), s, max(0, s))},
                [lut[x*s, y*s] for x, y in points] + [(0, 0)] * 4,
            ) for s in (-1, 1)]
            standard_moving += cp in STANDARD and name not in layout_data()['grade']
            if len(variations) % 4000 == 0:
                print('GRAD', len(variations), round(time.monotonic() - start, 2), 'seconds', flush=True)
        setup_axis(font, version, variations)
        font.save(out)
    info = dict(version=version, base=sha256(regular.read_bytes()).hexdigest(), axis='GRAD',
                minimum=-30, default=0, maximum=30, moving=len(variations),
                standard_moving=standard_moving, by_max_displacement=dict(counts),
                median_ratio=np.median(fractions, axis=0).tolist(), unchanged=total-len(variations),
                protected=''.join(keep), ttf=sha256(out.read_bytes()).hexdigest())
    print('Built', out.name, len(variations), 'variable glyphs', flush=True)
    if web:
        target = out.with_suffix('.woff2')
        webfont(out, target)
        info['woff2'] = sha256(target.read_bytes()).hexdigest()
    (root / '校验/grade.json').write_text(json.dumps(info, ensure_ascii=False, indent=2),
                                         encoding='utf-8', newline='\n')
