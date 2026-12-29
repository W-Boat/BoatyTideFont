"""Full, read-only typeface audit. The output lives in the specified report directory."""
from pathlib import Path
from tempfile import TemporaryDirectory
from io import BytesIO
from hashlib import sha256
from string import digits
import argparse, csv, ctypes, json, unicodedata as ud, statistics
from copy import copy
from concurrent.futures import ProcessPoolExecutor
import freetype as ft
import uharfbuzz as hb
import ots
from fontTools.ttLib import TTFont
from outline import clear
from geometry import clean, ink
from build import read_glyph
from masters import open_master
from fontdata import STYLES, STANDARD, is_han as han_range, read_version
from locale302 import data as layout_data, variants

def is_compatibility(cp):
    return 0xF900 <= cp <= 0xFAFF or 0x2F800 <= cp <= 0x2FA1F

def is_han(cp):
    # Report both compatibility blocks separately from the unified blocks.
    return han_range(cp) and not is_compatibility(cp)

LOCAL={300:'细体',400:'常规',500:'中等',600:'半粗',700:'粗体'}
SIZES=(12,14,16,18,20,24,32,48,64,80,96)
def require(test,reason):
    if not test:raise ValueError(reason)

def equal(a,b):
    return a.numberOfContours==b.numberOfContours and (not a.numberOfContours or
           (a.coordinates==b.coordinates and a.flags==b.flags and a.endPtsOfContours==b.endPtsOfContours))

def desc(font,ch):return font['glyf'][font.getBestCmap()[ord(ch)]]

def shaping(data,wt):
    h=hb.Font(hb.Face(data));h.scale=1000,1000
    def shape(txt,script='latn',sail=False,kern=True,calt=True):
        buf=hb.Buffer();buf.add_str(txt);buf.guess_segment_properties();buf.script=script
        hb.shape(h,buf,{'ss01':sail,'kern':kern,'calt':calt})
        seq=[(i.codepoint,p.x_advance,p.x_offset,p.y_offset) for i,p in zip(buf.glyph_infos,buf.glyph_positions)]
        require(all(v[0] for v in seq),('missing',txt));return seq
    sail=shape('\ue000')[0];alt=shape('boatylab',sail=True)
    require(alt==shape('bo\ue000tylab') and alt[2][0]==sail[0],'sail offset')
    require([i for i,(a,b) in enumerate(zip(alt,shape('boatylab'))) if a[0]!=b[0]]==[2],'ss01')
    for txt in ('a boat bay','boat','boaty','BoatyLab','舟boatylab。'):
        require((sail[0] in [i[0] for i in shape(txt,sail=True)])==('boatylab' in txt.lower()),txt)
    for txt in ('ocean','AV'):require(shape(txt)!=shape(txt,kern=False),txt)
    require(shape('07:50')!=shape('07:50',calt=False),'calt')
    require(shape('”','hani')!=shape('”','latn'),'locl')
    require(shape('。”','hani')!=shape('。”','hani',kern=False),'punctuation spacing')
    for s,t in [('latn','ocean, café 2026 ǖǘǚǜ Tiếng Việt ē é ě è Å Ø İ Ñ Łódź'),('grek','κύματα Θάλασσα'),('cyrl','Море и ветер'),('kana','かなカナ ガラス'),('hani','舟汐体，潮来潮往……')]:
        require(shape(t,s)==shape(ud.normalize('NFD',t),s),('normalization',t))
    special={'word_boundary':shape('myboatylabx',sail=True)==shape('myboatylabx'),
        'spacing_tone':all(shape('舟'+c,'hani')[-1][1]==250 for c in '〮〯'),
        'stack_top':len(set(o[3] for o in shape('q\u0301\u0304\u0307')[1:]))==3,
        'stack_bottom':len(set(o[3] for o in shape('q\u0323\u0326')[1:]))==2}
    require(all(special.values()),(wt,special))
    return dict(sail_gid=sail[0],sail_advance=sail[1],sail_matches=True,kerning=True,locl=True,calt=True,nfc_nfd=True,**special)

def audit(args):
    root, report, wt = args
    with open_master(wt) as master:
        return audit_face(root, report, wt, master)


def audit_face(root, report, wt, master):
    version = read_version()
    stem='BoatyTide-'+STYLES[wt];ttf=root/'TTF'/(stem+'.ttf');woff=root/'Web'/(stem+'.woff2')
    data=ttf.read_bytes();f=TTFont(BytesIO(data),checkChecksums=2);cm=f.getBestCmap();order=f.getGlyphOrder()
    require(f['name'].getDebugName(3) == f'{version};BTYL;{stem}', 'unique identifier')
    require(f['name'].getDebugName(5)=='Version '+version and abs(f['head'].fontRevision-float(version))<.00002, 'version')
    require(f['OS/2'].usWeightClass==wt and bool(f['head'].macStyle&1)==(wt==700) and bool(f['OS/2'].fsSelection&32)==(wt==700),'weight')
    require((f['head'].unitsPerEm,f['OS/2'].sxHeight,f['OS/2'].sCapHeight)==(1000,544,720),'metrics')
    require(order == master.order and set(order)-set(cm.values()) == set(layout_data()['uncoded']), 'glyph inventory')
    require(STANDARD<=set(cm) and len(STANDARD)==8105,'standard characters')
    require((master.info['versionMajor'],master.info['versionMinor']) == tuple(map(int, version.split('.'))),
            'UFO version differs from release')
    bmp = {cp: name for cp, name in cm.items() if cp < 0xFFFF}
    tables = {(s.platformID, s.platEncID, s.format): s.cmap for s in f['cmap'].tables if s.format != 14}
    require(tables == {(0,3,4): bmp, (0,4,12): cm, (3,1,4): bmp, (3,10,12): cm}, 'cmap coverage')
    require([(s.platformID,s.platEncID,s.uvsDict) for s in f['cmap'].tables if s.format==14] == [(0,5,variants())], 'UVS')
    require(17 in f['OS/2'].getCodePageRanges() and 'vhea' in f and 'vmtx' in f, 'Japanese metrics')
    require('fvar' not in f and 'gvar' not in f,'static face')
    name=f['name'];linked=wt in (400,700)
    for lang,family,style,sub in [(0x409,'Boaty Tide',STYLES[wt],'Bold' if wt==700 else 'Regular'),
                                  (0x804,'舟汐体',LOCAL[wt],'粗体' if wt==700 else '常规')]:
        for index,expected in [(1,family if linked else family+' '+style),(2,sub),(16,family),(17,style)]:
            require(name.getName(index,3,1,lang).toUnicode()==expected,('name',lang,index,expected))
    require(name.getDebugName(6)==stem and f['OS/2'].fsType==0,'PostScript or licensing')
    require(name.getDebugName(13)==(root/'OFL.txt').read_text(encoding='utf-8'),'embedded license')
    require(len(set(cm.values()))==len(cm),'cmap aliases')
    han = {cp for cp in cm if is_han(cp)}
    compatibility = {cp for cp in cm if is_compatibility(cp)}
    require(not han & compatibility, 'Han categories overlap')
    gb={ord(s) for a in range(0xb0,0xf8) for b in range(0xa1,0xff) if (s:=bytes((a,b)).decode('gb2312','ignore'))}
    require(len(gb)==6763 and gb<=han and set(range(0x4E00,0xA000))<=han,'Han')
    require(all(f['hmtx'][cm[cp]][0]==f['vmtx'][cm[cp]][0]==1000 for cp in han | compatibility),'Han widths')
    require(set(range(0x100,0x180))<=set(cm),'Latin Extended A')
    for page in (1250,1251,1252,1253,1254,1257,1258):
        chars=bytes(range(32,256)).decode(f'cp{page}','ignore').replace('\x7f','')
        require(set(map(ord,chars))<=set(cm),('printable code page',page))
    require(all(f['hmtx'][cm[ord(c)]][0]==412 for c in 'ˉˊˇˋˆ˜'),'spacing accents')
    require(len({f['hmtx'][cm[ord(c)]][0] for c in digits})==1,'tabular figures')
    require(all(f['hmtx'][cm[ord(c)]][0]==1000 for c in '。，、；：！？”“《》『』〈〉（）【】—…‘’'),'CJK widths')
    for a,b in [('Å','Å'),('Ω','Ω')]:require(equal(desc(f,a),desc(f,b)),('equivalence',a,b))
    for c in '_—―﹏〰￣':
        g=desc(f,c);require(g.xMin==0 and g.xMax==f['hmtx'][cm[ord(c)]][0],('join',wt,c))
    with TemporaryDirectory() as tmp:
        dst=Path(tmp)/'decoded.ttf'
        for path in (ttf,woff):
            r=ots.sanitize(str(path),*([str(dst)] if path==woff else []),capture_output=True,check=False)
            require(r.returncode==0,(path,r.stderr,r.stdout))
        web=TTFont(BytesIO(dst.read_bytes()))
    require(web.getBestCmap()==cm and web.getGlyphOrder()==order and web['hmtx'].metrics==f['hmtx'].metrics,'decoded WOFF2 cmap/width')
    packed=TTFont(woff)
    require(packed.getBestCmap()==cm and packed['hmtx'].metrics==f['hmtx'].metrics,'WOFF2 advances')
    for tag in ('name','hhea','vhea','vmtx','OS/2','maxp','post','GSUB','GDEF','GPOS','gasp'):
        require(f.getTableData(tag)==packed.getTableData(tag),('WOFF2 table',tag))
    for att in ('unitsPerEm','xMin','xMax','yMin','yMax','fontRevision','macStyle'):
        require(getattr(f['head'],att)==getattr(packed['head'],att),att)
    print(wt,'OTS decoded both formats, starting full comparison',flush=True)
    tests=shaping(data,wt)
    face=ft.Face.from_bytes(data);require(face.num_glyphs==len(order),'FreeType count')
    rev = {n: c for c, n in cm.items()}
    gg, wg, mt = f['glyf'], web['glyf'], f['hmtx'].metrics
    flags=ft.FT_LOAD_NO_HINTING|ft.FT_LOAD_NO_BITMAP|ft.FT_LOAD_RENDER
    for cp in han | compatibility:
        require(face.get_char_index(cp)==f.getGlyphID(cm[cp]),('FreeType',hex(cp)))
    hf=hb.Font(hb.Face(data))
    text=''.join(map(chr,sorted(STANDARD)))
    expected=[f.getGlyphID(cm[cp]) for cp in sorted(STANDARD)]
    for lang in ('und','zh-Hans'):
        for direction, advance in [('ltr', (1000,0)), ('ttb', (0,-1000))]:
            buf=hb.Buffer();buf.add_str(text);buf.script='hani';buf.direction=direction;buf.language=lang
            hb.shape(hf,buf)
            require([x.codepoint for x in buf.glyph_infos]==expected, ('8105 mapping',lang,direction))
            require(all((p.x_advance,p.y_advance)==advance for p in buf.glyph_positions),
                    ('8105 spacing',lang,direction))
    cross, precise, empty, issues, rendered, data_rows = [], [], [], [], [], []
    for idx, n in enumerate(order):
        cp = rev.get(n)
        code = f'U+{cp:04X}' if cp is not None else n
        g = gg[n]
        adv, lsb = mt[n]
        drawing, metric, codes = read_glyph(master.glif(n), n)
        require(equal(g, wg[n]) and equal(g, drawing), ('UFO/TTF/WOFF2', wt, code))
        require(metric == mt[n] and codes == ([] if cp is None else [cp]), ('UFO metrics/cmap', wt, code))
        if g.numberOfContours:
            if not clear(g):
                cross.append(code)
            enlarged = copy(g)
            enlarged.coordinates = g.coordinates.copy()
            enlarged.coordinates.scale((64, 64))
            if not clear(enlarged):
                precise.append(code)
            if clean((g,mt[n]))[0] is not g:issues.append([code,'redundant point'])
            bounds=g.xMin,g.yMin,g.xMax,g.yMax
            if cp in han:
                require(0<=g.xMin<g.xMax<=1000 and -120<=g.yMin<g.yMax<=880,
                        ('Han cell',wt,code,bounds))
            if (lsb!=g.xMin or g.yMin< -f['OS/2'].usWinDescent or g.yMax>f['OS/2'].usWinAscent or
                g.xMin>=g.xMax or g.yMin>=g.yMax):issues.append([code,'bounds'])
            area=ink(g)
            if area<=0:issues.append([code,'direction'])
        else:
            empty.append(code);bounds=('','','','');area=0
            if not cp or not (chr(cp).isspace() or cp==0xffa0):issues.append([code,'blank'])
        data_rows.append([idx, code, adv, *bounds, g.numberOfContours, round(area, 2),
                          int(code in cross), int(code in precise)])
        del gg.glyphs[n], wg.glyphs[n]
        if (idx + 1) % 4000 == 0:
            print(wt, 'checked', idx + 1, 'glyphs in UFO, TTF and WOFF2', flush=True)
    print(wt, 'outlines', len(order), 'crossings', len(cross), cross[:40], flush=True)
    for size in SIZES:
        face.set_pixel_sizes(0,size);drawn=0
        for row in data_rows:
            face.load_glyph(row[0],flags);s=face.glyph.bitmap
            src=ctypes.string_at(s._FT_Bitmap.buffer,s.rows*abs(s.pitch)) if s.width and s.rows else b''
            mass=sum(src)
            if mass:drawn+=1
            if bool(mass)!=bool(row[7]):issues.append([row[1],'raster',size])
            row.append(round(mass/(255*size*size),6))
        rendered.append({'ppem':size,'ink':drawn,'all':len(order)})
    with (report/f'{wt}.csv').open('w',encoding='utf-8-sig',newline='') as out:
        w = csv.writer(out)
        w.writerow(['gid', 'code', 'advance', 'xmin', 'ymin', 'xmax', 'ymax', 'contours',
                    'ink_units2', 'crossing', 'crossing_precise'] + [f'ink_at_{s}px' for s in SIZES])
        w.writerows(data_rows)
    require(len(empty)==14,'blank character count')
    result=dict(weight=wt,encoded=len(cm),han=len(han),compatibility=len(compatibility),gb2312=len(gb),glyphs=len(order),nonempty=len(order)-len(empty),
        blank=empty,crossings=cross,crossings_precise=precise,issues=issues,ttf_woff2_equal_glyphs=len(order),
        ufo_equal_glyphs=len(order),standard=len(STANDARD),tabular=mt[cm[48]][0],ots=['ttf','woff2'],
        harfbuzz=tests,rendered=rendered,charset_sha256=sha256(''.join(map(chr,sorted(cm))).encode()).hexdigest(),
        sha256={ttf.name:sha256(data).hexdigest(),woff.name:sha256(woff.read_bytes()).hexdigest()})
    print(wt,'raster',rendered,'issues',issues[:15],'features',tests,flush=True)
    require(not issues,(wt,issues[:20]))
    require(not cross and not precise,(wt,cross,precise))
    require(f['OS/2'].yStrikeoutSize>0 and f['post'].underlineThickness>0,'decoration metrics')
    require(all(mt[n][0]==500 for cp,n in cm.items() if 0xffa0<=cp<=0xffdc),'halfwidth hangul')
    return result


def progression(report):
    tables=[]
    for w in STYLES:
        with (report/f'{w}.csv').open(encoding='utf-8-sig') as source:
            tables.append({row['code']:float(row['ink_units2'])for row in csv.DictReader(source)})
    groups=dict(positive=0,reversed=0,blank=0,joining=0,alternates=0,notdef=0)
    bad=[];han=[]
    for k in tables[0]:
        cp=int(k[2:],16) if k.startswith('U+') else -1
        a=[t[k] for t in tables]
        if is_han(cp):han.append(a)
        if k=='.notdef':group='notdef';ok=len(set(a))==1
        elif cp in range(0x2500,0x25a0):group='joining';ok=len(set(a))==1 and a[0]>0
        elif max(a)==0:group='blank';ok=cp>=0 and (chr(cp).isspace() or cp==0xffa0)
        elif cp==0x24ff or 0x24eb<=cp<=0x24f4 or 0x2776<=cp<=0x277f:group='reversed';ok=all(u>v for u,v in zip(a,a[1:]))
        else:group='alternates' if cp<0 else 'positive';ok=all(u<v for u,v in zip(a,a[1:]))
        if not ok:bad.append([k,a])
        groups[group]+=1
    require(not bad,('ink sequence',bad[:40]))
    unencoded = len(layout_data()['uncoded'])
    require(groups == dict(positive=len(tables[0])-195-unencoded, reversed=21, blank=14,
                           joining=160, alternates=unencoded-1, notdef=1), groups)
    return dict(groups=groups,han_median_area=[round(statistics.median(column),1)for column in zip(*han)],issues=bad)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root', type=Path)
    ap.add_argument('--report', type=Path)
    ap.add_argument('--jobs', type=int, default=2)
    ap.add_argument('--weights', type=int, nargs='+', choices=STYLES, default=list(STYLES))
    a = ap.parse_args()
    report = a.report or a.root / '校验'
    report.mkdir(exist_ok=True, parents=True)
    weights = sorted(set(a.weights))
    with ProcessPoolExecutor(max_workers=a.jobs) as pool:
        reports = list(pool.map(audit, [(a.root, report, w) for w in weights]))
    require(len({x['charset_sha256'] for x in reports}) == 1, 'character sets')
    full = {'version': read_version(), 'weights': reports}
    if weights == list(STYLES):
        full['progression'] = progression(report)
    dest = report / ('checks.json' if 'progression' in full else 'selected-weights.json')
    dest.write_text(json.dumps(full, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Audited', sum(x['glyphs'] for x in reports), 'glyphs')


if __name__ == '__main__':
    main()
