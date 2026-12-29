"""Inspect fractional GRAD outlines on a finer grid directly from the gvar deltas."""
from pathlib import Path
from copy import copy
from hashlib import sha256
import numpy as np,json,sys
from fontTools.ttLib import TTFont
from outline import clear
def run(root):
    src=root/'Variable/BoatyTide-Grade.ttf';font=TTFont(src);gly=font['glyf'];dv=font['gvar'].variations
    pts=(-.75,-.5,-.25,.25,.5,.75);count=0;issues=[];rev={n:c for c,n in font.getBestCmap().items()}
    for n in font.getGlyphOrder():
        if n not in dv or not dv[n]:continue
        info=dv[n];g=gly[n];a,b=info;assert a.axes['GRAD'][1]==-1 and b.axes['GRAD'][1]==1
        assert all(x==(0,0)for x in b.coordinates[-4:])
        step=np.array(b.coordinates[:-4]);assert np.array_equal(step,-np.array(a.coordinates[:-4]))
        h=copy(g);h.coordinates=g.coordinates.copy();dest=np.frombuffer(h.coordinates._a,np.float64).reshape(-1,2);p=dest.copy();count+=1
        for x in pts:
            dest[:]=(p+step*x)*4
            if not clear(h):
                dest[:]=(p+step*x)*64
                if not clear(h):issues.append([n,rev.get(n),x*30])
        del gly.glyphs[n];del dv[n]
    report=dict(sha256=sha256(src.read_bytes()).hexdigest(),variable_glyphs=count,grades=[v*30 for v in pts],interior_shapes_tested=count*len(pts),issues=issues)
    (root/'校验/grade-intermediate.json').write_text(json.dumps(report,indent=2),'utf8');print(count,len(issues),issues[:10]);assert not issues
if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run Python without -O')
    run(Path(sys.argv[1]))
