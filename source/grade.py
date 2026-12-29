"""Boaty Tide GRAD. Independent duplex ink adjustment around the Regular drawing."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from hashlib import sha256
import json
import time

import numpy as np
import shapely as geos
from fontTools.ttLib import TTFont
from fontTools.fontBuilder import FontBuilder
from fontTools.otlLib.builder import buildStatTable
from fontTools.ttLib.tables.TupleVariation import TupleVariation

from fontdata import STANDARD, is_han, set_metadata, webfont
from geometry import safe,ink,clean
from outline import clear, lines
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

def contact_normals(g, p, normal, *, conservative=False):
    """Hold both sides of narrow openings still, including within the same contour."""
    rings = lines(g)
    # Flatten to the same tolerance as the intersection test. An index on the
    # individual segments also finds a return stroke close to its own stem.
    xy, ring = geos.get_coordinates(rings, return_index=True)
    index = np.flatnonzero(ring[:-1] == ring[1:])
    start, end = xy[index], xy[index + 1]
    segments = geos.linestrings(np.stack([start, end], axis=1))
    i, j = geos.STRtree(segments).query(segments, predicate='dwithin', distance=12)
    arc = np.cumsum(np.r_[0., np.hypot(*np.diff(xy,axis=0).T)])
    # Ignore consecutive edges on the same side of a stroke. Measure along
    # the shorter of the two paths around a closed contour.
    a, b = index[i], index[j]
    gap = arc[b] - arc[a + 1]
    back = geos.length(rings)[ring[a]] - (arc[b + 1] - arc[a])
    threshold = 14 if conservative else 21
    use = (i < j) & ((ring[a] != ring[b]) | (np.minimum(gap, back) > threshold))
    if not use.any():
        return normal
    touched = np.unique(np.concatenate([i[use], j[use]]))
    # Include both end points of each long segment, even at a T junction.
    q = np.concatenate([start[touched], end[touched]])
    distance = np.min(np.sum((p[:,None,:]-q[None,:,:])**2, axis=2), axis=1)
    limit = 60 if conservative else 23
    return normal * np.clip((np.sqrt(distance)-limit)/42, 0, 1)[:,None]


def protect_rings(g, p, d):
    """Keep an entire contour still when a tight return survives local protection."""
    h = copy(g)
    h.coordinates = g.coordinates.copy()
    dest = np.frombuffer(h.coordinates._a, np.float64).reshape(-1, 2)
    ends = np.asarray(g.endPtsOfContours)
    keep = np.ones(len(ends), dtype=bool)
    i, j = np.triu_indices(len(ends), 1)
    for offset in (d, -d, np.floor(.5 + d/2), np.floor(.5 - d/2)):
        for scale in (1, 64):
            dest[:] = (p + offset) * scale
            rings = lines(h)
            contact = geos.intersects(rings[i], rings[j])
            keep[i[contact]] = keep[j[contact]] = False
            keep &= geos.is_simple(rings)
    d[~np.repeat(keep, np.diff(np.r_[-1, ends]))] = 0


def align_return(cp, p, d):
    # At the return into the vertical of 擨, different horizontal shifts
    # can pull a tiny loop across the stem near +30. Keep the original
    # two-unit tangent offset and move the join with the straight edge.
    if cp == 0x64E8 and np.array_equal(p[97:100], [(444,379),(442,394),(442,362)]):
        d[97:99,0] = d[99,0]


def local_grade(g, p, base_normal, cp, attempt=0):
    # Used only for Han forms which cannot safely move as a whole. Reduce
    # the travel at close joins and test fractional positions before accepting.
    normal = contact_normals(g, p, base_normal, conservative=attempt == 1)
    for level in (3, 2, 1):
        d = np.rint(normal * level).astype(int)
        if attempt == 2:
            protect_rings(g, p, d)
        align_return(cp, p, d)
        if not d.any() or not shift(g, p, d):
            continue
        h = copy(g)
        h.coordinates = g.coordinates.copy()
        dst = np.frombuffer(h.coordinates._a, np.float64).reshape(-1,2)
        masses = []
        for step in range(-4,5):
            dst[:] = (p * 4 + d * step) * 64
            if not clear(h):
                break
            masses.append(ink(h) / (256 ** 2))
        if len(masses) != 9 or any(a >= b for a, b in zip(masses, masses[1:])):
            continue
        lo, hi = masses[0]/masses[4], masses[8]/masses[4]
        if .79 < lo < .995 and 1.005 < hi < 1.21:
            return d, int(np.max(np.abs(d))), [round(lo,5),round(hi,5)]
    if attempt < 2:
        return local_grade(g, p, base_normal, cp, attempt + 1)
    return None


def graded(g,cp):
    p,normal=normals(g);budget=4 if len(p)<330 else 3
    if not (is_han(cp) or 0xf900 <= cp <= 0xfaff):budget=3
    for level in range(budget,0,-1):
        if level==budget-1:normal=collapse_near_contacts(g,p,normal)
        d=np.rint(normal*level).astype(int)
        align_return(cp, p, d)
        # Keep close neighbors at their existing distance on narrow characters.
        if cp<0x3400 or 0xff66<=cp<=0xff9f:
            d[:,0]=np.where((p[:,0]<g.xMin+10)|(p[:,0]>g.xMax-10),0,d[:,0])
        if not d.any() or not shift(g,p,d):continue
        base=ink(g);end=[]
        for s in (-1,1):
            h=copy(g);h.coordinates=g.coordinates.copy();np.frombuffer(h.coordinates._a,np.float64).reshape(-1,2)[:]=p+d*s
            end.append(ink(h))
        if 0<end[0]<base<end[1] and end[0]>.79*base and end[1]<1.21*base:
            return d,level,[round(end[0]/base,5),round(end[1]/base,5)]
    return local_grade(g, p, normal, cp) if is_han(cp) or 0x2f00 <= cp <= 0x2fd5 else None


def flexible(cp):
    # Preserve anchors, combining marks, tabular rulings, fixed-size icons and
    # punctuation. Latin kerning is frozen, so constrain the body of each letter.
    if cp in (0x02c6, 0x02ca, 0x02cb, 0x02dc):
        return False
    return (is_han(cp) or 0xf900 <= cp <= 0xfaff or (0x20 <= cp < 0x2460 and chr(cp).isalnum())
            or (0x3041 <= cp <= 0x312F and cp not in (0x3099,0x309a))
            or 0x31f0 <= cp <= 0x31ff or 0xff66 <= cp <= 0xff9f or 0x1b000 <= cp <= 0x1b16f)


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
