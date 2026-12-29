"""舟汐体 3.002 数学字稿。以符号中心作原点，单位为 1/1000 em，y 向上。"""
from dataclasses import dataclass
from math import asin, cos, hypot, pi, sin, sqrt

import pathops as po
from fontTools.pens.ttGlyphPen import TTGlyphPen


ROWS = (
    '+−×÷=<>±∓', '＋－＝＜＞', '≠≈≡≢≒∼∽', '≤≥≦≧≪≫≮≯',
    '∞∝∫∮∬∭∂', '∏∑√∆∇∠∟⊥∣∥∦', '∈∉∋⊂⊃⊄⊅⊆⊇∩∪',
    '∀∃⇐⇒⇔∧∨', '∴∵∶∷', '⊕⊖⊗⊘⊙∅',
)
CHARS = ''.join(ROWS)
NEW = '≒∼'
assert len(CHARS) == len(set(CHARS)) == 75


@dataclass(frozen=True)
class Style:
    # 横、竖、斜、密排横、外圆角、内圆角、半角横长之半、全角横长之半、等号半距
    h: int
    v: int
    d: int
    slim: int
    edge: int
    join: int
    half: int
    full: int
    pitch: int


STYLES = {
    300: Style(56, 62, 58, 52, 15, 10, 239, 327,  97),
    400: Style(76, 84, 78, 69, 21,  9, 246, 337, 104),
    500: Style(92, 102, 95, 83, 26, 9, 252, 345, 111),
    600: Style(107, 120, 111, 96, 30, 8, 259, 353, 118),
    700: Style(122, 138, 127, 109, 34, 7, 266, 361, 125),
}


def curve(first, *edges):
    """Each segment is an endpoint or a sequence of quadratic controls and endpoint."""
    path = po.Path()
    pen = path.getPen()
    pen.moveTo(first)
    for edge in edges:
        if isinstance(edge[0], tuple):
            pen.qCurveTo(*edge)
        else:
            pen.lineTo(edge)
    pen.closePath()
    return path


def polygon(points, radii):
    # Set back each corner on the two incident edges. Adjacent fillets never meet.
    if isinstance(radii, (float, int)):
        radii = [radii] * len(points)
    assert len(points) == len(radii)
    def step(a, b, distance):
        dx, dy = b[0]-a[0], b[1]-a[1]
        t = min(.45, distance / hypot(dx, dy))
        return a[0]+dx*t, a[1]+dy*t
    seg = []
    for i, (v, r) in enumerate(zip(points, radii)):
        seg.extend([step(v, points[i-1], r), (v, step(v, points[(i+1)%len(points)], r))])
    return curve(*seg)


def bar(a, b, thickness, edge):
    dx, dy = b[0]-a[0], b[1]-a[1]
    scale = thickness/(2*hypot(dx, dy))
    x, y = -dy*scale, dx*scale
    return polygon([(a[0]+x, a[1]+y), (b[0]+x, b[1]+y),
                    (b[0]-x, b[1]-y), (a[0]-x, a[1]-y)], edge)


def rule(y, reach, t, r):
    return bar((-reach, y), (reach, y), t, r)


def move(p, x=0, y=0):
    return p.transform(translateX=x, translateY=y)


def mirror(p, x=-1, y=1):
    return p.transform(x, 0, 0, y)


def union(*paths):
    out = paths[0]
    for other in paths[1:]:
        out = po.op(out, other, po.PathOp.UNION, clockwise=True)
    return out


def cut(outline, counter):
    return po.op(outline, counter, po.PathOp.DIFFERENCE, clockwise=True)


def oval(rx, ry):
    # Three tangent quadratics per quadrant, extrema exactly on the axes.
    a, b, c = .26794919, .73205081, .86602540
    quarter = [(1, a, c, .5), (b, b, .5, c), (a, 1, 0, 1)]
    edges = []
    for _ in range(4):
        edges.extend([((x*rx, y*ry), (u*rx, v*ry)) for x,y,u,v in quarter])
        quarter = [(-y,x,-v,u) for x,y,u,v in quarter]
    return curve((rx, 0), *edges)


def cross(x, y, h, v, r, j):
    a,b = h/2,v/2
    return polygon([(-x,a),(-b,a),(-b,y),(b,y),(b,a),(x,a),
                    (x,-a),(b,-a),(b,-y),(-b,-y),(-b,-a),(-x,-a)], [r,j,r]*4)


def less(reach, rise, d, r, j):
    # The vertical nose carries the weight of the two diagonals. Its inner join
    # needs a separate setback in shallow (double-underlined) relations.
    tangent = rise/(2*reach)
    neck = d*hypot(1, tangent)/2
    inset = min(neck/tangent, reach*.64)
    dx = d*tangent/(2*hypot(1,tangent))
    dy = d/(2*hypot(1,tangent))
    return polygon([(-reach,-neck),(-reach,neck),(reach-dx,rise+dy),
                    (reach+dx,rise-dy),(-reach+inset,0),
                    (reach+dx,-rise+dy),(reach-dx,-rise-dy)], [r,r,r,r,j,r,r])


def wave(a, rise, t, r):
    # Smooth, low-slope midsection with an angled end cut at either end.
    b, h = a*.49, t/2
    x,y = h*.65,h*.76
    u,w = r*.76,r*.65
    shift = .31*h
    top = [((-a-x+(rise+h-y)*1.16,rise+h),(-b,rise+h)),
           ((shift-b*.5,rise+h),(shift+b*.5,h-rise),(b,h-rise)),
           ((a-x-(rise-h+y)*1.16,h-rise),(a-x-u,y-w)),
           ((a-x,y),(a-x+w,y-u)), (a+x-w,u-y), ((a+x,-y),(a+x-u,-y-w))]
    bottom = [tuple((-i,-j) for i,j in p) if isinstance(p[0],tuple) else (-p[0],-p[1]) for p in top]
    return curve((-a-x+u,y+w), *top, *bottom)


def infinity(s, proportional):
    # Upper and lower strain at the crossing traded against counter size.
    h,v = s.slim, s.v*.93
    a,b = 443+s.edge*.55, 234
    y = 196+.32*h
    k = .73*h
    t = y-h
    outside = [(0,k), ((111,y),(b,y)), ((a,y),(a,0)),
               ((a,-y),(b,-y)), ((111,-y),(0,-k)),
               ((-111,-y),(-b,-y)), ((-a,-y),(-a,0)),
               ((-a,y),(-b,y)), ((-111,y),(0,k))]
    if proportional:
        outside = [(0,k), ((102,y),(247,y)), ((319,y),(374,y-42)),
                   ((388,y-52),(379,y-64)), (384-.62*h,y-58-.7*h),
                   ((372-.62*h,y-71-.7*h),(361-.62*h,y-63-.7*h)),
                   ((291,t),(244,t)), ((164,t),(h*.70,0)),
                   ((164,-t),(244,-t)), ((291,-t),(361-.62*h,-y+63+.7*h)),
                   ((372-.62*h,-y+71+.7*h),(384-.62*h,-y+58+.7*h)),
                   (379,-y+64), ((388,-y+52),(374,-y+42)),
                   ((319,-y),(247,-y)), ((102,-y),(0,-k))] + outside[-4:]
    hole = curve((h*.70,0), ((162,t),(b+1,t)), ((a-v,t),(a-v,0)),
                 ((a-v,-t),(b+1,-t)), ((162,-t),(h*.70,0)))
    out = cut(curve(*outside), mirror(hole))
    return move(out, 32) if proportional else cut(out, hole)


def reversed_tilde(s):
    # Open both lobes of the sideways S, in keeping with the JIS form of U+223D.
    v,h = s.v*.94, s.slim
    y, x = 195+.31*h, 443+s.edge*.55
    t = y-h
    def side(sign):
        edges = [((121,y),(239,y)), ((x,y),(x,0)), ((x,-y),(247,-y)),
                 ((191,-y),(149,-y+20)), ((135,-y+26),(142,-y+41)),
                 (135+.41*h,-y+11+h), ((140+.41*h,-y+26+h),(156+.41*h,-y+19+h)),
                 ((205,-t),(246,-t)), ((x-v,-t),(x-v,0)), ((x-v,t),(239,t)),
                 ((164,t),(0,-.75*h))]
        return [tuple((-a,-b) for a,b in e) if isinstance(e[0],tuple) else (-e[0],-e[1])
                for e in edges] if sign<0 else edges
    return curve((0,.75*h), *side(1), *side(-1))


def integral(s, count):
    # Opposite hooks have matching tension. Shorter shoulders make space in ∭.
    v = s.v * (1.08, .96, .84)[count-1]
    h = s.h * (1, .94, .82)[count-1]
    dx = (46, 40, 34)[count-1]
    tip = (223, 212, 178)[count-1] + .14*v
    b = tip-(74,64,52)[count-1]
    y = 445 + s.edge*.35
    a = dx - v/2
    e = dx + v/2
    r = s.edge*.72
    slope = 2*dx/(242+222)
    top = [(a,242), ((a+slope*(y-242),y),(b,y)), ((tip-27,y),(tip,y-16)),
           ((tip+r*.55,y-19),(tip+r*.32,y-19-r*.83)),
           (tip-.28*h,y-12-h+r*.64),
           ((tip-.28*h-r*.20,y-12-h),(tip-.28*h-r,y-9-h)),
           ((b+15,y-h),(b+3,y-h)), ((e+slope*(y-h-222),y-h),(e,222))]
    bottom = [tuple((-u,-w) for u,w in p) if isinstance(p[0],tuple) else (-p[0],-p[1]) for p in top]
    stem = curve(bottom[-1][-1], *top, *bottom)
    pitch = (0,336,250)[count-1]+.22*v
    return union(*(move(stem, (n-(count-1)/2)*pitch) for n in range(count)))


def partial(s):
    # Right edge describes one continuous turn into the foot. Give the spur a
    # diagonal shoulder and narrow the heavier cuts at the bowl's upper joint.
    v,h,r = s.v, s.h, s.edge
    x = 287+.23*v
    y = 381+.15*h
    t = 100+.17*h
    return cut(curve((-223, 288), ((-120,y),(38,y)), ((x,y),(x,127)),
                     ((x,-111),(92,-y),(-77,-y)), ((-x,-y),(-x,-180)),
                     ((-x,-59),(-152,t),(-27,t)), ((115,t),(x-v-27,-6+.34*h)),
                     ((x-v,53),(x-v,127)), ((x-v,y-h),(27,y-h)),
                     ((-85,y-h),(-211+h*.58,287-h*.72)),
                     ((-222+h*.58,275-h*.72),(-232+h*.58,287-h*.72)),
                     (-223,288-r), ((-232,280),(-223,288))),
               curve((-x+v,-173), ((-x+v,t-h),(-34,t-h)),
                     ((73,t-h),(x-v-35,-110)),
                     ((70,-y+h),(-65,-y+h)), ((-x+v,-y+h),(-x+v,-173))))


def subset(s, member=False, under=False):
    # At the opening, curved returns are extended by true straight shoulders.
    a,b = 346+s.edge*.55, (235 if under else 290)+s.edge*.7
    t = s.slim if under else s.h
    r, v = s.edge, s.v
    cx = -a+b+12
    p = curve((a-r,b), ((a,b),(a,b-r)), (a,b-t+r), ((a,b-t),(a-r,b-t)),
              (cx,b-t), ((-a+v,b-t),(-a+v,0)), ((-a+v,t-b),(cx,t-b)),
              (a-r,t-b), ((a,t-b),(a,t-b-r)), (a,r-b), ((a,-b),(a-r,-b)),
              (cx,-b), ((-a,-b),(-a,0)), ((-a,b),(cx,b)))
    if member:
        p = union(p, bar((-a+v*.53,0),(a-14,0),s.slim,r))
    if under:
        base = 356+s.edge*.5
        p = union(move(p,0,base-b), rule(-base+t/2,a,t,r))
    return p


def cup(s):
    a,b = 295+s.edge*.83, 348+s.edge*.69
    r,v,h = s.edge,s.v,s.h
    u = a-b-5
    return curve((-a,b-r), ((-a,b),(-a+r,b)), (-a+v-r,b), ((v-a,b),(v-a,b-r)),
                 (v-a,u), ((v-a,h-b),(0,h-b)), ((a-v,h-b),(a-v,u)),
                 (a-v,b-r), ((a-v,b),(a-v+r,b)), (a-r,b), ((a,b),(a,b-r)),
                 (a,u), ((a,-b),(0,-b)), ((-a,-b),(-a,u)))


def arrow(s, both):
    r,j,t = s.edge*.78,s.join,s.slim*.9
    a,p = 433+s.edge*.6, 95+t*.32
    d = t*.72
    y = (258 if both else 280)+.22*t
    base = a-y-d
    # The two shafts flow directly into each chevron, including its counter.
    u = a-2*d
    q = p-t/2
    pts = [(u-p-t/2,p+t/2), (base-d/2,y-d/2), (base+d/2,y+d/2), (a,0),
           (base+d/2,-y-d/2), (base-d/2,-y+d/2), (u-p-t/2,-p-t/2)]
    radii = [j,r,r,r,r,r,j]
    if both:
        outside = polygon(pts+[(-x,-y) for x,y in pts],radii*2)
        return cut(outside,polygon([(u,0),(u-q,q),(q-u,q),(-u,0),(q-u,-q),(u-q,-q)],j))
    return polygon(pts+[(-a,-p-t/2),(-a,-q),(u-q,-q),(u,0),(u-q,q),(-a,q),(-a,p+t/2)],
                   radii+[r,r,j,j,j,r,r])


def circled(s,c):
    # The four counters of ⊕ and ⊗ meet the ring with fillets. ⊘ ends on its
    # inner boundary, while ∅ has an elongated, projecting diagonal.
    r = 348+s.edge*.85
    h,v = s.slim*.88, s.v*.80
    if c == '∅':
        a,b = r-14,r+3
        ring = cut(oval(a,b), oval(a-s.v*.88,b-s.h*.91))
        return union(ring,bar((-a*.91,-b*.96),(a*.91,b*.96),s.slim,s.edge*.78))
    if c in '⊕⊗':
        radius = r-(v+h)/2
        half = s.slim*.49
        j = s.join
        x = sqrt(radius**2-half**2)
        angle = asin((half+j)/radius)
        span = (pi/2-2*angle)/3
        def point(u, scale=1):
            return radius*scale*cos(u), radius*scale*sin(u)
        arc = [(point(angle+span*(i+.5),1/cos(span/2)),point(angle+span*(i+1))) for i in range(3)]
        hole = curve((half+j,half), (x-j,half), ((x,half),point(angle)), *arc,
                     ((half,x),(half,x-j)), (half,half+j), ((half,half),(half+j,half)))
        q = union(*(mirror(hole,i,k) for i in (-1,1) for k in (-1,1)))
        if c=='⊗':
            k = sqrt(.5)
            q = q.transform(k,k,-k,k)
        return cut(oval(r,r),q)
    ring = cut(oval(r,r),oval(r-v,r-h))
    if c=='⊙':
        return union(ring, oval(47+s.v*.47,47+s.v*.47))
    if c=='⊖':
        return union(ring,rule(0,r-v/2,s.slim,s.join))
    a = (r-(h+v)*.24)*sqrt(.5)
    return union(ring,bar((-a,-a),(a,a),s.slim,s.join))


def design(s,c):
    h,v,d,t,r,j = s.h,s.v,s.d,s.slim,s.edge,s.join
    a = s.half if c in '+−×÷=<>±∓' else s.full
    if c in '+＋':
        return cross(a, a-2 if c=='+' else a-16, h,v,r,j)
    if c in '−－':
        return rule(0,a,h,r)
    if c == '×':
        k = sqrt(.5)
        l = 273+.52*r
        return cross(l,l,d,d,r*.9,j).transform(k,k,-k,k)
    if c == '÷':
        b = 31+.38*v
        p = 178+.34*h
        return union(rule(0,a,h,r), move(oval(b,b),0,p),move(oval(b,b),0,-p))
    if c in '=＝≠≒':
        p = s.pitch if c=='=' else s.pitch+14
        g = union(rule(p,a,h,r),rule(-p,a,h,r))
        if c=='≠':
            g = union(g,bar((-206,-354),(206,354),d*.92,r*.8))
        if c=='≒':
            b = 31+.37*v
            offset = p + h/2 + b + 61
            g = union(g,move(oval(b,b),-a+92,offset),move(oval(b,b),a-92,-offset))
        return g
    if c in '<>＜＞≮≯':
        g = less(a-11, a*.82 if c in '<>' else a*.76,d,r,j)
        if c in '>＞≯':
            g = mirror(g)
        if c in '≮≯':
            g = union(g,bar((-179,-390),(179,390),t,r*.78))
        return g
    if c in '±∓':
        b = 304+.63*r
        l = 219+.24*r
        g = union(cross(a,l,h,v,r,j).transform(translateY=b-l),rule(-b+h/2,a,h,r))
        return g if c=='±' else mirror(g,1,-1)
    if c in '≡≢':
        p = 156+.46*h
        g = union(*(rule(y,a,t,r) for y in (-p,0,p)))
        return g if c=='≡' else union(g,bar((-206,-367),(206,367),t,r*.78))
    if c in '≤≥≦≧':
        twin = c in '≦≧'
        b = (361 if twin else 337)+r*.75
        rise = (159-.21*t) if twin else (226-.21*t)
        g = move(less(a-8,rise,t,r*.85,16 if twin else j),0,b-rise-.5*t)
        g = union(g,rule(-b+t/2,a,t,r*.86))
        if twin:
            g = union(g,rule(-b+t/2+145+.38*t,a,t,r*.86))
        return g if c in '≤≦' else mirror(g)
    if c in '≪≫':
        g = less(183,241+r,t,r*.83,j)
        g = union(move(g,-192),move(g,192))
        return g if c=='≪' else mirror(g)
    if c == '∼':
        return wave(a,88,d,r*.75)
    if c == '≈':
        g = wave(a,66,t,r*.75)
        p = 94+.41*t
        return union(move(g,0,p),move(g,0,-p))
    if c == '∽':
        return reversed_tilde(s)
    if c in '∞∝':
        return infinity(s,c=='∝')
    if c in '∫∮∬∭':
        g = integral(s,{'∬':2,'∭':3}.get(c,1))
        if c=='∮':
            b = 152+.47*t
            g = union(g,cut(oval(b,b),oval(b-.68*t,b-.64*t)))
        return g
    if c == '∂':
        return partial(s)
    if c == '∏':
        b,u = 375+r*.63, a-62
        return polygon([(-a,b),(a,b),(a,b-h),(u,b-h),(u,-b),(u-v,-b),(u-v,b-h),
                        (v-u,b-h),(v-u,-b),(-u,-b),(-u,b-h),(-a,b-h)], [r,r,r,j,r,r,j,j,r,r,j,r])
    if c == '∑':
        b,u = 376+r*.65, 46+.5*d
        a -= 24
        return polygon([(-a,b),(a,b),(a,b-h),(d*1.38-a,b-h),(u,9),(d*1.33-a,h-b),
                        (a,h-b),(a,-b),(-a,-b),(-a,h-b),(u-1.48*d,6),(-a,b-h)],
                       [r,r,r,j,r,j,r,r,r,j,j,j])
    if c == '√':
        b = 441+.3*r
        return polygon([(-466,-7),(-281,77),(-153,-b+2.25*d),(75,b),(500,b),(500,b-t),
                        (75+.83*d,b-t),(-140+.55*d,-b),(-147-.53*d,-b),
                        (-286-.68*d,64-1.27*d),(-466+.36*d,-7-.9*d)],
                       [r,r,j,r,6,6,j,r,r,j,r])
    if c in '∆∇∀∧∨':
        b = 360 if c=='∆' else 358+.49*r
        a = 292+.30*r if c=='∆' else 344+.67*r
        cap = d*.56
        inside = a-d*1.08
        if c in '∆∇':
            g = cut(polygon([(-a,-b),(-cap,b),(cap,b),(a,-b)],[r,r*.83,r*.83,r]),
                    polygon([(-inside+h*.39,h-b),(0,b-d*1.31),(inside-h*.39,h-b)],j))
        else:
            g = polygon([(-a,-b),(-cap,b),(cap,b),(a,-b),(inside,-b),
                         (0,b-1.42*d),(-inside,-b)], [r,r,r,r,r,j,r])
            if c=='∀':
                y = .16*b
                g = union(g,rule(-y, .54*a,t,j))
        return g if c in '∆∧' else mirror(g,1,-1)
    if c == '∃':
        b = 350+r*.6
        a -= 42
        return polygon([(-a,b),(a,b),(a,-b),(-a,-b),(-a,h-b),(a-v,h-b),(a-v,-t/2),
                        (-a+46,-t/2),(-a+46,t/2),(a-v,t/2),(a-v,b-h),(-a,b-h)],
                       [r,r,r,r,r,j,j,r,r,j,j,r])
    if c in '∠∟⊥':
        a,b = a+33,324+r*.83
        if c=='⊥':
            return polygon([(-a,-b),(a,-b),(a,h-b),(v/2,h-b),(v/2,b),
                            (-v/2,b),(-v/2,h-b),(-a,h-b)],[r,r,r,j,r,r,j,r])
        if c=='∟':
            return polygon([(-a,b),(v-a,b),(v-a,h-b),(a,h-b),(a,-b),(-a,-b)], [r,r,j,r,r,r])
        return polygon([(-a,-b),(-a,h*.82-b),(a-130,b),(a-130+.7*d,b-.72*d),
                        (1.68*d-a,h-b),(a,h-b),(a,-b)],[r,r,r,r,j,r,r])
    if c in '∣∥∦':
        b = 360+.67*r
        g = bar((0,-b),(0,b),v,r)
        if c=='∣':
            return g
        g = union(move(g,-152),move(g,152))
        return g if c=='∥' else union(g,bar((-337,-300),(337,300),t,r*.8))
    if c in '∈∉∋⊂⊃⊄⊅⊆⊇':
        g = subset(s,c in '∈∉∋',c in '⊆⊇')
        if c in '⊃⊅⊇∋':
            g = mirror(g)
        return union(g,bar((-188,-416),(188,416),t,r*.8)) if c in '∉⊄⊅' else g
    if c in '∩∪':
        g = cup(s)
        return g if c=='∪' else mirror(g,1,-1)
    if c in '⇒⇐⇔':
        g = arrow(s,c=='⇔')
        return mirror(g) if c=='⇐' else g
    if c in '∴∵∶∷':
        b = 36+.41*v
        p = 191+.29*v
        dot = oval(b,b)
        if c in '∶∷':
            pair = union(move(dot,0,p),move(dot,0,-p))
            return pair if c=='∶' else union(move(pair,-p),move(pair,p))
        g = union(move(dot,0,p+12),move(dot,-257,-p-12),move(dot,257,-p-12))
        return g if c=='∴' else mirror(g,1,-1)
    if c in '⊕⊖⊗⊘⊙∅':
        return circled(s,c)
    raise ValueError(c)


def glyph(weight, c, width):
    axis = 380 if width==1000 else 360
    raw = move(design(STYLES[weight],c),width*.5,axis)
    outline = po.simplify(raw,clockwise=True)
    pen = TTGlyphPen(None)
    outline.draw(pen)
    g = pen.glyph()
    g.recalcBounds(None)
    return g
