"""Quadratic outline measurements and cleanup on the final 1000 unit grid."""
from copy import copy
from fontTools.pens.areaPen import AreaPen
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from outline import clear, metric


def ink(g):
    if not g.numberOfContours:
        return 0.
    p = AreaPen(None)
    g.draw(p, None)
    return -p.value


def safe(g):
    if not g.numberOfContours:
        return True
    if not clear(g):
        return False
    g2 = copy(g)
    g2.coordinates = g.coordinates.copy()
    g2.coordinates.scale((64, 64))
    return clear(g2)


def clean(entry):
    g, (w, _) = entry
    if not g.numberOfContours:
        return entry
    pts, flags, ends = [], bytearray(), []
    start = 0
    for end in g.endPtsOfContours:
        a = len(pts)
        for i in range(start, end+1):
            j = i-1 if i > start else end
            if g.flags[i] & g.flags[j] & 1 and g.coordinates[i] == g.coordinates[j]:
                continue
            pts.append(g.coordinates[i]); flags.append(g.flags[i])
        if len(pts)-a >= 3:
            ends.append(len(pts)-1)
        else:
            del pts[a:]; del flags[a:]
        start = end + 1
    if len(pts) == len(g.coordinates):
        return entry
    out = copy(g)
    out.coordinates = GlyphCoordinates(pts)
    out.flags, out.endPtsOfContours = flags, ends
    out.numberOfContours = len(ends)
    return metric(out, w)
