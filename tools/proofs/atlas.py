"""Print every encoded glyph and the unencoded outlines at all five weights.
The PDF retains each TTF, uses CID == GID and supplies a UTF-16BE ToUnicode CMap.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from math import ceil
from struct import unpack_from
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from fontTools.unicodedata import block
import argparse, fitz, json, re, sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from catalog.build import catalogue
from catalog.metrics import ROOT, STYLES, VERSION, EXTENSION, repertoire

W,H=1190,842
PAPER='0.97 0.97 0.95';NAVY='0.035 0.11 0.26';BLUE='0.085 0.285 0.93';OCHRE='1 .34 .19'
FAINT='.799 .827 .856';GRAY='.27 .34 .44';ICE='.896 .942 .99';WHITE='1 1 1'
COLS,ROWS=6,12
PER_PAGE=COLS*ROWS
LEFT=48; CW=(W-LEFT*2)/COLS; TOP=82; CH=(H-TOP-43)/ROWS
LABEL=19.5; SAMPLE=26.5; BASELINE=27.8; LABEL_Y=52.5
WEIGHTS={300:'细体',400:'常规',500:'中等',600:'半粗',700:'粗体'}
SLOT=CW/len(WEIGHTS)
TITLE=f'舟汐体 {VERSION} / 全字谱'
FILE='Atlas.pdf'

def unicode_map(gid):
    # MuPDF 1.26 writes supplementary scalars as five hex digits. PDF requires
    # two big-endian UTF-16 code units. Use single-CID entries for every scalar
    # so a range can never cross a surrogate boundary or a hole in the cmap.
    result=['/CIDInit /ProcSet findresource begin','12 dict begin','begincmap',
            '/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def',
            '/CMapName /BoatyTide-UCS def','/CMapType 2 def','1 begincodespacerange',
            '<0000> <FFFF>','endcodespacerange']
    entries=sorted((g,chr(cp).encode('utf-16-be').hex().upper()) for cp,g in gid.items())
    for i in range(0,len(entries),100):
        batch=entries[i:i+100];result.append(f'{len(batch)} beginbfchar')
        result.extend(f'<{g:04X}> <{code}>' for g,code in batch)
        result.append('endbfchar')
    result.extend(['endcmap','CMapName currentdict /CMap defineresource pop','end','end',''])
    return '\n'.join(result).encode('ascii')

def open_faces(root):
    assert list(WEIGHTS)==list(STYLES)
    files={w:root/'fonts/ttf'/f'BoatyTide-{s}.ttf' for w,s in STYLES.items()}
    fonts={w:TTFont(path) for w,path in files.items()}
    data=catalogue(list(fonts.values()))
    han,extensions=repertoire(fonts[400])
    blocks=[];records=[]
    for i,group in enumerate(data['blocks']):
        codes=list(map(ord,group['chars']))
        blocks.append((block(codes[0]),group['label'],codes[0],codes[-1],len(codes)))
        records.extend((cp,i) for cp in codes)
    index={'records':records,'blocks':blocks,'extras':data['extras'],
           'standard':data['standard'],'added':''.join(extensions.values())}
    cm=fonts[400].getBestCmap();order=fonts[400].getGlyphOrder()
    assert [cp for cp,_ in records]==sorted(cm) and len(index['extras'])==len(order)-len(cm)==8
    assert len(index['standard'])==8105
    assert sum(b[4] for b in blocks if b[0].startswith('CJK Unified Ideographs'))==han
    assert ''.join(chr(cp) for cp,idx,*_ in index['records'] if index['blocks'][idx][0].startswith(EXTENSION))==index['added']
    for w,f in fonts.items():
        assert f.getBestCmap()==cm and f.getGlyphOrder()==order
        assert f['name'].getDebugName(5)==f'Version {VERSION}' and f['name'].getDebugName(6)==files[w].stem
        assert f['OS/2'].usWeightClass==w and f['head'].unitsPerEm==1000
        assert any(t.format==12 and t.cmap==cm for t in f['cmap'].tables)
    return files,fonts,index,{cp:fonts[400].getGlyphID(n) for cp,n in cm.items()}

def destinations(index):
    # Several blocks begin on page 324. Distinguish them by the actual row.
    positions={}
    for i,r in enumerate(index['records']):
        positions.setdefault(r[1],(i//PER_PAGE+1,TOP+i%PER_PAGE//COLS*CH-3))
    total=ceil(len(index['records'])/PER_PAGE)+2
    toc=[[1,'全字谱 · 索引',1]]
    for i,(_,name,cp,_,_) in enumerate(index['blocks']):
        page,y=positions[i];toc.append([1,f'{name}　U+{cp:04X}',page+1,
                                       {'kind':fitz.LINK_GOTO,'page':page,'to':fitz.Point(0,y)}])
    toc.append([1,'未编码字形',total])
    return positions,toc

def bounds(font,name):
    # Read the TrueType header without expanding all five sets of contours.
    glyph=font['glyf'].glyphs[name]
    if hasattr(glyph,'data'):
        return unpack_from('>hhhh',glyph.data,2) if glyph.data else None
    if glyph.numberOfContours:return glyph.xMin,glyph.yMin,glyph.xMax,glyph.yMax

class Outlines(BasePen):
    def __init__(self,out,x,y,fsize):
        super().__init__(None);self.out=out;self.x=x;self.y=H-y;self.scale=fsize/1000
    def xy(self,p):return f'{self.x+p[0]*self.scale:.3f} {self.y+p[1]*self.scale:.3f}'
    def _moveTo(self,p):self.out.append(self.xy(p)+' m')
    def _lineTo(self,p):self.out.append(self.xy(p)+' l')
    def _curveToOne(self,a,b,c):self.out.append(f'{self.xy(a)} {self.xy(b)} {self.xy(c)} c')
    def _closePath(self):self.out.append('h')

def build(root,out,report):
    out.mkdir(parents=True,exist_ok=True)
    nstyles=len(STYLES)
    faces,tt,index,gid=open_faces(root)
    seq=index['records'];blocks=index['blocks'];count=ceil(len(seq)/PER_PAGE)
    start,toc=destinations(index);total=count+2;cm=tt[400].getBestCmap()
    width={w:{cp:t['hmtx'][n][0] for cp,n in cm.items()} for w,t in tt.items()}
    contents=[];links=[];doc=fitz.open();res=None
    def box(x,y,a,b,ink):contents.append(f'{ink} rg {x:.2f} {H-y-b:.2f} {a:.2f} {b:.2f} re f')
    def rule(x,y,u,v,ink=FAINT,t=.55):contents.append(f'{ink} RG {t} w {x:.2f} {H-y:.2f} m {u:.2f} {H-v:.2f} l S')
    def disk(x,y,r,ink):
        k=r*.55228475;y=H-y
        contents.append(f'{ink} rg {x+r} {y} m {x+r} {y+k} {x+k} {y+r} {x} {y+r} c {x-k} {y+r} {x-r} {y+k} {x-r} {y} c {x-r} {y-k} {x-k} {y-r} {x} {y-r} c {x+k} {y-r} {x+r} {y-k} {x+r} {y} c f')
    def text(x,y,label,sz=LABEL,w=400,ink=NAVY,anchor=0):
        assert sz>=19.5
        codes=[ord(c)for c in label]
        advance=sum(width[w][cp] for cp in codes)*sz/1000;x-=advance*anchor
        if x<0 or x+advance>W or y>H:raise ValueError((label,x,y,advance))
        raw=''.join('%04X'%gid[cp] for cp in codes)
        contents.append(f'BT {ink} rg /T{w} {sz} Tf 1 0 0 1 {x:.3f} {H-y:.3f} Tm <{raw}> Tj ET')
        return advance
    def start_page():
        nonlocal res
        contents.clear();page=doc.new_page(width=W,height=H)
        if res is None:
            mapping=doc.get_new_xref();doc.update_object(mapping,'<<>>');doc.update_stream(mapping,unicode_map(gid))
            for w,p in faces.items():
                ref=page.insert_font(fontname=f'T{w}',fontfile=str(p))
                doc.xref_set_key(ref,'ToUnicode',f'{mapping} 0 R')
            res=doc.xref_get_key(page.xref,'Resources')[1]
        else:doc.xref_set_key(page.xref,'Resources',res)
        box(0,0,W,H,PAPER)
        return page
    def finish(page):
        x=doc.get_new_xref();doc.update_object(x,'<<>>');doc.update_stream(x,'\n'.join(contents).encode('ascii'));page.set_contents(x)
    def heading(page,title,subtitle):
        tw=text(LEFT,54,title,26,700,NAVY)
        sw=text(LEFT+tw+25,53,subtitle,20,400,GRAY)
        # Two aligned lines leave room for long names on multi-block pages.
        col=63;legend=W-LEFT-col*nstyles-64
        assert LEFT+tw+25+sw+20<legend,(title,subtitle,tw,sw)
        for k,(wt,zh) in enumerate(WEIGHTS.items()):
            x=legend+(k+.5)*col
            text(x,36,str(wt),20,wt,NAVY,.5)
            text(x,63,zh,20,wt,NAVY,.5)
        text(W-LEFT,53,str(page.number+1),22,700,BLUE,1)
        links.append((page.number,(LEFT-5,17,LEFT+tw+5,70),0,0))
    front=start_page();box(0,0,W,200,BLUE);disk(1038,104,65,OCHRE)
    contents.append(f'q 0 {H-200} {W} 200 re W n')
    for t in range(18):
        y=H-113-t*3.9
        contents.append(f'1 1 1 RG {1.5+t*.04:.2f} w 695 {y-65:.1f} m 836 {y-76+t*1.8:.1f} 940 {y+50-t*2.5:.1f} 1196 {y-6:.1f} c S')
    contents.append('Q');text(LEFT-3,113,'舟汐体全字谱',67,700,WHITE)
    text(477,111,f'Boaty Tide {VERSION}',30,400,WHITE)
    text(LEFT,162,f'{len(seq):,} 个码位　　{len(blocks)} 个区段　　{nstyles} 个静态字重　　{len(index["extras"])} 个未编码字形',23,400,WHITE)
    text(LEFT,248,'点击区段名跳到首字所在行，蓝色码位标出区段起点。点击页内标题返回索引。',21,400,NAVY)
    text(W-LEFT,248,'区段　/　码位数　/　起始页',20,400,GRAY,1)
    colwidth=(W-LEFT*2+36)/3
    for i,(_,zh,a,b,n) in enumerate([*blocks,('', '未编码字形',0,0,None)]):
        x=LEFT+colwidth*(i//13);y=272+(i%13)*40;right=x+colwidth-36
        dest,at=start.get(i,(total-1,0))
        rule(x,y,right,y);tw=text(x,y+27,zh,21,400)
        nw=text(right-65,y+27,f'{n:,}' if n else '—',20,400,GRAY,1)
        assert x+tw+8<right-65-nw,(zh,tw,nw)
        text(right,y+27,str(dest+1),20,700,BLUE,1)
        links.append((0,(x,y,right,y+39),dest,at))
    finish(front)
    for j in range(count):
        page=start_page();group=seq[j*PER_PAGE:(j+1)*PER_PAGE];a=group[0];z=group[-1];name=blocks[a[1]][1]
        if a[1]!=z[1]:
            here=blocks[a[1]:z[1]+1]
            if all(b[0].startswith(EXTENSION) for b in here):
                name='汉字扩展 '+' / '.join(b[0][-1] for b in here)
            else:name+=('  /  ' if len(here)==2 else ' … ')+blocks[z[1]][1]
        heading(page,name,f'U+{a[0]:04X}  –  U+{z[0]:04X}')
        used=ceil(len(group)/COLS)
        for r in range(0,used,2):box(LEFT,TOP+CH*r,CW*COLS,CH,WHITE)
        for c in range(1,COLS):rule(LEFT+CW*c,TOP,LEFT+CW*c,TOP+CH*used,'.866 .879 .896',.42)
        rule(LEFT,TOP,W-LEFT,TOP,NAVY,.93)
        for b,r in enumerate(group):
            x=LEFT+(b%COLS)*CW;y=TOP+(b//COLS)*CH;cp=r[0]
            first=cp==blocks[r[1]][2]
            text(x+CW/2,y+LABEL_Y,f'U+{cp:04X}',LABEL,400,BLUE if first else GRAY,.5)
            for t,wt in enumerate(STYLES):text(x+(t+.5)*SLOT,y+BASELINE,chr(cp),SAMPLE,wt,NAVY,.5)
        if len(group)<PER_PAGE:
            bottom=TOP+CH*used
            rule(LEFT,bottom,W-LEFT,bottom)
            # Keep the closing specimen clear of the last row as the repertoire grows.
            top=bottom+24;room=H-LEFT-top
            if room>=65:
                box(LEFT,top,W-2*LEFT,room,ICE)
                if room>=290:
                    line=top+(room-290)/2+55
                    for k,wt in enumerate(STYLES):
                        x=LEFT+(k+.5)*(W-2*LEFT)/nstyles
                        text(x,line,'舟汐体',59,wt,NAVY,.5)
                        text(x,line+66,'Boaty Tide',32,wt,NAVY,.5)
                        text(x,line+136,f'{wt}   {STYLES[wt]}',21,wt,GRAY,.5)
                    y=line+235
                else:y=top+room/2+8
                text(W/2,y,f'继续查看 {len(index["extras"])} 个未编码字形',22,700,BLUE,.5)
                links.append((j+1,(W/2-145,y-31,W/2+145,y+14),total-1,0))
        finish(page)
    page=start_page();heading(page,'未编码字形','按字形编号排列，无法单独复制')
    for i,extra in enumerate(index['extras']):
        g,label=extra['gid'],extra['label']
        x=LEFT+(i%2)*555;y=TOP+(i//2)*179
        rule(x,y,x+538,y,NAVY,.85);text(x+269,y+35,f'GID {g}　/　{label}',21,700,BLUE,.5)
        for a,(w,font) in enumerate(tt.items()):
            n=font.getGlyphOrder()[g];width_em=font['hmtx'][n][0];cx=x+(a+.5)*538/nstyles
            contents.append(NAVY+' rg');font['glyf'][n].draw(Outlines(contents,cx-width_em*.047,y+139,94),None);contents.append('f')
    finish(page)
    for src,r,dest,y in links:doc[src].insert_link({'kind':fitz.LINK_GOTO,'from':fitz.Rect(*r),'page':dest,'to':fitz.Point(0,y)})
    doc.set_toc(toc);doc.set_metadata({'title':TITLE,'author':'boatylab','subject':'五档静态字重逐字对照','creator':f'Boaty Tide {VERSION}'})
    target=out/FILE;doc.save(target,garbage=3,deflate=True,deflate_fonts=True,no_new_id=True);doc.close()
    for font in tt.values():font.close()
    del tt
    verify(root,out,report)

def verify(root,out,report):
    target=out/FILE;faces,tt,index,gid=open_faces(root)
    seq=index['records'];blocks=index['blocks'];nstyles=len(STYLES)
    total=ceil(len(seq)/PER_PAGE)+2;cm=tt[400].getBestCmap()
    start,toc=destinations(index);extra=set(map(ord,index['added']));pages={}
    if VERSION=='3.000':assert total==327
    # Re-open and check the actual text trace, including blank and zero-advance cells.
    with fitz.open(target) as d:
        assert not d.is_repaired and len(d[0].get_fonts())==len(faces)
        assert d.metadata['title']==TITLE and d.metadata['creator']==f'Boaty Tide {VERSION}'
        for xref,ext,kind,ps,resource,encoding in d[0].get_fonts():
            assert d.extract_font(xref)[3]==faces[int(resource[1:])].read_bytes(),ps
            ref=int(d.xref_get_key(xref,'ToUnicode')[1].split()[0])
            pairs=re.findall(rb'^<([0-9A-F]{4})> <([0-9A-F]{4}(?:[0-9A-F]{4})?)>$',d.xref_stream(ref),re.M)
            raw={int(k,16):ord(bytes.fromhex(v.decode()).decode('utf-16-be')) for k,v in pairs if int(k,16)}
            assert len(pairs)==len(cm)+1 and raw=={g:cp for cp,g in gid.items()},ps
        links=d[0].get_links();bookmarks=d.get_toc(simple=False)
        assert len(d)==total and len(links)==len(blocks)+1 and d.get_toc()==[b[:3] for b in toc]
        assert [l['page'] for l in links]==[v[0] for v in start.values()]+[total-1]
        for i,(dest,y) in start.items():
            assert abs(bookmarks[i+1][3]['to'].y-y)<.01 and abs(links[i]['to'].y-y)<.01,i
            assert links[i]['kind']==fitz.LINK_GOTO and d[0].rect.contains(links[i]['from'])
            cell=d[0].get_textbox(links[i]['from']).splitlines()
            assert cell==[blocks[i][1],f'{blocks[i][4]:,}',str(dest+1)],(i,cell)
        assert d[0].get_textbox(links[-1]['from']).splitlines()==['未编码字形','—',str(total)]
        assert d[total-1].get_links()[0]['page']==0
        traces=Counter();seen=[];names=[p.stem for p in faces.values()];different=[]
        weights=list(STYLES);gap=CH;min_pt=1000
        label_top=LABEL_Y-LABEL*max(bounds(tt[400],cm[ord(c)])[3] for c in 'U+0123456789ABCDEF')/1000
        outlines=[p['rect'] for p in d[-1].get_drawings() if p['type']=='f' and p['rect'].width<W]
        assert len(outlines)==len(index['extras'])*nstyles,len(outlines)
        for pos,rect in enumerate(outlines):
            cell,t=divmod(pos,nstyles)
            x=LEFT+(cell%2)*555+t*538/nstyles;y=TOP+(cell//2)*179
            assert fitz.Rect(x,y+41,x+538/nstyles,y+179).contains(rect),(pos,rect)
        for i,p in enumerate(d):
            spans=p.get_texttrace()
            min_pt=min(min_pt,min(s['size'] for s in spans))
            if not i:continue
            number=[''.join(chr(ch[0]) for ch in s['chars']) for s in spans if s['size']==22 and s['bbox'][0]>W-130]
            assert number==[str(i+1)],(i+1,number)
            if i==total-1:continue
            proof=[(ch[0],ch[1],s['font'],ch[2]) for s in spans if abs(s['size']-SAMPLE)<.01 for ch in s['chars']]
            chunk=seq[(i-1)*PER_PAGE:i*PER_PAGE];assert len(proof)==len(chunk)*nstyles,(i,len(proof),len(chunk)*nstyles)
            for a,(uc,g,face,(x,y)) in enumerate(proof):
                cell,t=divmod(a,nstyles);wt=weights[t]
                cp=chunk[cell][0];assert g==gid[cp],(i,uc,g,cp)
                if uc!=cp:different.append((i,hex(uc),hex(cp)))
                assert face==names[t],(i,cp,face,names[t]);traces[face]+=1
                if not t:
                    seen.append(cp)
                    if cp in extra:pages[cp]=i+1
                    if blocks[chunk[cell][1]][2]==cp:
                        link=links[chunk[cell][1]]
                        assert link['page']==i and abs(link['to'].y+BASELINE+3-y)<.01,(i+1,hex(cp),y)
                # Measure the printed origin against every outline, including
                # combining marks, overhanging letters and full-cell symbols.
                box_left=LEFT+(cell%COLS)*CW+t*SLOT;box_top=TOP+(cell//COLS)*CH
                ink=bounds(tt[wt],cm[cp]);scale=SAMPLE/1000
                if ink:
                    x0,y0,x1,y1=ink
                    space=min(x+x0*scale-box_left,box_left+SLOT-x-x1*scale,
                              y-y1*scale-box_top,box_top+label_top-y+y0*scale)
                    assert space>1,(i,hex(cp),wt,space)
                    gap=min(gap,space)
            more=H-LEFT-(TOP+ceil(len(chunk)/COLS)*CH+24)>=65
            assert sorted(l['page'] for l in p.get_links())==([0,total-1] if more else [0])
            labels=[''.join(chr(ch[0])for ch in s['chars']) for s in spans if abs(s['size']-LABEL)<.01]
            assert labels==[f'U+{r[0]:04X}'for r in chunk],(i,labels[:2],len(labels))
            text=p.get_text()
            assert labels==[s for s in text.splitlines() if re.fullmatch(r'U\+[0-9A-F]{4,5}',s)],i+1
            assert f'U+{chunk[0][0]:04X}–U+{chunk[-1][0]:04X}' in ''.join(text.split()),i+1
            assert [ord(c) for c in text if ord(c) in extra]==[row[0] for row in chunk if row[0] in extra for _ in weights],i+1
        assert seen==sorted(cm) and traces==Counter({n:len(cm) for n in names}) and not different,different[:10]
        assert set(pages)==extra and min_pt>=19.5
        sections={}
        for en,_,a,b,n in blocks:
            if en.startswith(EXTENSION):
                sections[en[-1]]={'first':f'U+{a:04X}','last':f'U+{b:04X}','count':n,'pages':[pages[a],pages[b]]}
        if VERSION=='3.000':
            assert [v['pages'] for v in sections.values()]==[[27,28],[323,323],[324,324],[324,324],[324,326]],sections
        print(total,'pages',traces,'encoded samples in order',target.stat().st_size,'bytes',flush=True)
        if report:
            report.mkdir(exist_ok=True,parents=True)
            for n in sorted({1,2,4,7,15,19,213,319,total,*pages.values()}):d[n-1].get_pixmap().save(report/f'atlas-{n}.png')
            summary={'pages':len(d),'bookmarks':len(d.get_toc()),'index_links':len(d[0].get_links()),
                     'return_links':len(d)-1,'glyphs_in_text_trace':dict(traces),'encoded_distinct':len(seen),
                     'unencoded_outlines':len(outlines),'sample_pt':SAMPLE,'label_pt':LABEL,
                     'min_text_pt':min_pt,'blocks':len(blocks),'han':sum(b[4] for b in blocks if b[0].startswith('CJK Unified Ideographs')),
                     'glyphs_per_weight':len(tt[400].getGlyphOrder()),'standard':len(index['standard']),
                     'added_distinct':len(pages),'supplementary_distinct':sum(cp>0xffff for cp in pages),
                     'supplementary_samples':sum(cp>0xffff for cp in pages)*nstyles,'extensions':sections,
                     'min_sample_clearance_pt':round(gap,3),'sha256':sha256(target.read_bytes()).hexdigest()}
            (report/'atlas.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    for font in tt.values():font.close()

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--report',type=Path)
    ap.add_argument('--verify-only',action='store_true');args=ap.parse_args()
    (verify if args.verify_only else build)(ROOT,ROOT/'specimens',args.report)
