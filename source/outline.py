"""Geometry on simple TrueType outlines. Coordinates are in design units."""
import numpy as np
import shapely as geos

def metric(g,width):
    g.recalcBounds(None)
    return g,(int(width),g.xMin if g.numberOfContours else 0)

def lines(g):
    """Test all closed curves together, flattening within 0.20 design units."""
    if not g.numberOfContours:return True
    pts=np.frombuffer(g.coordinates._a,dtype=np.float64).reshape(-1,2)
    end=np.asarray(g.endPtsOfContours,dtype=np.int32)
    start=np.r_[0,end[:-1]+1];idx=np.arange(len(pts))
    if np.min(end-start)<2:return False
    prev=idx-1;prev[start]=end;succ=idx+1;succ[end]=start
    on=np.frombuffer(g.flags,dtype=np.uint8)&1!=0
    # Each on-curve point contributes one vertex. A quadratic contributes its
    # interior vertices and the implicit midpoints between consecutive controls.
    a=pts[prev];b=pts;c=pts[succ]
    m=~on[prev];a[m]=(a[m]+b[m])*.5
    m=~on[succ];c[m]=(c[m]+b[m])*.5
    q=a-2*b+c
    n=np.maximum(1,np.ceil(np.sqrt(np.hypot(q[:,0],q[:,1])*1.25)).astype(np.int32))
    counts=np.where(on,1,n-on[prev]);counts[end]+=1
    off=counts.cumsum()-counts
    rep=np.repeat(idx,counts);jj=np.arange(len(rep))-off[rep]
    closing=(jj==counts[rep]-1)&(succ[rep]<=rep)
    xy=b[rep];u=(~on[rep])&(~closing);r=rep[u]
    t=((jj[u]+on[prev[r]])/n[r])[:,None]
    xy[u]=a[r]+t*(2*(b[r]-a[r])+t*q[r])
    xy[closing]=xy[off[start]]
    lens=off[end]+counts[end]-off[start]
    if np.min(lens)<4:return False
    return geos.linestrings(xy,indices=np.repeat(np.arange(len(lens)),lens))

def clear(g):
    if not g.numberOfContours:return True
    rings=lines(g)
    return rings is not False and bool(geos.is_simple(geos.multilinestrings(rings)))
