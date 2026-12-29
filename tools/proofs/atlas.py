"""Print every encoded glyph and the unencoded outlines at all five weights.
The PDF retains each TTF, uses CID == GID and supplies a UTF-16BE ToUnicode CMap.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from dataclasses import dataclass
from itertools import groupby
from math import ceil
from struct import unpack_from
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
LIMIT=100*1024**2
INDEX_COLS=3
INDEX_ROWS=13
KINDS={'locl':'日文','vert':'竖排','ccmp':'组合','uvs':'变体'}

@dataclass(frozen=True)
class Cell:
    gid: int
    cp: int | None
    section: int
    label: str

    @property
    def key(self):
        return f'U+{self.cp:04X}' if self.cp is not None else f'GID {self.gid}'

def extra_label(item):
    # Several forms serve more than one feature. Always index by the actual GID.
    kind=item.get('kind','legacy')
    if kind=='legacy':
        label=item['label'].removeprefix('西文').removeprefix('时间')
        label=label.removeprefix('左').removeprefix('右')
    else:label=KINDS[kind]
    return f'GID {item["gid"]}  {label}'

def unicode_map(sources):
    # MuPDF 1.26 writes supplementary scalars as five hex digits. PDF requires
    # two big-endian UTF-16 code units. Use single-CID entries for every scalar
    # so a range can never cross a surrogate boundary or a hole in the cmap.
    result=['/CIDInit /ProcSet findresource begin','12 dict begin','begincmap',
            '/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def',
            '/CMapName /BoatyTide-UCS def','/CMapType 2 def','1 begincodespacerange',
            '<0000> <FFFF>','endcodespacerange']
    entries=sorted((g,text.encode('utf-16-be').hex().upper()) for g,text in sources.items())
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
    cm=fonts[400].getBestCmap();order=fonts[400].getGlyphOrder()
    gid={cp:fonts[400].getGlyphID(n) for cp,n in cm.items()}
    blocks=[];records=[]
    for i,group in enumerate(data['blocks']):
        codes=list(map(ord,group['chars']))
        blocks.append((block(codes[0]),group['label'],codes[0],codes[-1],len(codes)))
        records.extend(Cell(gid[cp],cp,i,f'U+{cp:04X}') for cp in codes)
    assert [c.cp for c in records]==sorted(cm)
    assert len(data['standard'])==8105
    assert sum(b[4] for b in blocks if b[0].startswith('CJK Unified Ideographs'))==han
    added=''.join(extensions.values())
    assert ''.join(chr(c.cp) for c in records if blocks[c.section][0].startswith(EXTENSION))==added
    # Isolate the eight legacy forms, whose GIDs are not contiguous. New
    # alternates get a destination for each thousand, even on a shared row.
    extras=[];sections=blocks.copy()
    def band(item):return None if item.get('kind','legacy')=='legacy' else item['gid']//1000
    for key,items in groupby(data['extras'],band):
        group=list(items);a,b=group[0]['gid'],group[-1]['gid']
        title='缺字与标点' if key is None else f'GID {a}–{b}'
        extras.extend(Cell(item['gid'],None,len(sections),extra_label(item)) for item in group)
        sections.append(('',title,a,b,len(group)))
    assert [c.gid for c in extras]==sorted(set(range(len(order)))-set(gid.values()))
    assert len(records)+len(extras)==len(order)
    # Without ToUnicode a PDF reader may copy a raw GID as an unrelated CJK
    # character. Give each alternate one real input sequence from the font.
    # .notdef is a graphic with no source text, so use object replacement.
    sources={g:chr(cp) for cp,g in gid.items()}
    for item in data['extras']:
        g=item['gid'];source=item['text']
        if g==0:source='\uFFFC'
        else:assert source and data['rules'][item['kind']][source]==g
        sources[g]=source
    assert len(sources)==len(order)
    sheets=[s[k:k+PER_PAGE] for s in (records,extras) for k in range(0,len(s),PER_PAGE)]
    index={'blocks':blocks,'sections':sections,'sheets':sheets,'added':added,'sources':sources,
           'standard':data['standard'],'unencoded':len(extras),'encoded':len(records),
           'fronts':ceil(len(sections)/(INDEX_ROWS*INDEX_COLS))}
    for w,f in fonts.items():
        assert f.getBestCmap()==cm and f.getGlyphOrder()==order
        assert f['name'].getDebugName(5)==f'Version {VERSION}' and f['name'].getDebugName(6)==files[w].stem
        assert f['OS/2'].usWeightClass==w and f['head'].unitsPerEm==1000
        assert any(t.format==12 and t.cmap==cm for t in f['cmap'].tables)
    return files,fonts,index,gid

def destinations(index):
    positions={};fronts=index['fronts']
    for p,group in enumerate(index['sheets'],fronts):
        for j,cell in enumerate(group):
            positions.setdefault(cell.section,(p,TOP+j//COLS*CH-3))
    toc=[[1,f'全字谱 · 索引 {i+1}',i+1] for i in range(fronts)]
    for i,(en,name,cp,_,_) in enumerate(index['sections']):
        page,y=positions[i]
        title=f'{name}　U+{cp:04X}' if en else f'未编码字形　{name}'
        toc.append([1,title,page+1,{'kind':fitz.LINK_GOTO,'page':page,'to':fitz.Point(0,y)}])
    return positions,toc

def bounds(font,name):
    # Read the TrueType header without expanding all five sets of contours.
    glyph=font['glyf'].glyphs[name]
    if hasattr(glyph,'data'):
        return unpack_from('>hhhh',glyph.data,2) if glyph.data else None
    if glyph.numberOfContours:return glyph.xMin,glyph.yMin,glyph.xMax,glyph.yMax

def sample_position(font,g,x,y):
    # Use the original advance and baseline whenever possible. Standalone
    # combining marks can sit an entire em to the left of their origin.
    name=font.getGlyphName(g);scale=SAMPLE/1000
    dx=(SLOT-font['hmtx'][name][0]*scale)/2;dy=BASELINE
    ink=bounds(font,name)
    if ink:
        x0,y0,x1,y1=ink
        dx=max(1.5-x0*scale,min(dx,SLOT-1.5-x1*scale))
        dy=max(dy,1.5+y1*scale)
    return x+dx,y+dy

def build(root,out,report):
    out.mkdir(parents=True,exist_ok=True)
    nstyles=len(STYLES)
    faces,tt,index,gid=open_faces(root)
    blocks=index['blocks'];sections=index['sections'];fronts=index['fronts']
    start,toc=destinations(index);cm=tt[400].getBestCmap()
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
            mapping=doc.get_new_xref();doc.update_object(mapping,'<<>>');doc.update_stream(mapping,unicode_map(index['sources']))
            for w,p in faces.items():
                ref=page.insert_font(fontname=f'T{w}',fontfile=str(p))
                doc.xref_set_key(ref,'ToUnicode',f'{mapping} 0 R')
            res=doc.xref_get_key(page.xref,'Resources')[1]
        else:doc.xref_set_key(page.xref,'Resources',res)
        box(0,0,W,H,PAPER)
        return page
    def finish(page):
        x=doc.get_new_xref();doc.update_object(x,'<<>>');doc.update_stream(x,'\n'.join(contents).encode('ascii'));page.set_contents(x)
    def heading(page,title,subtitle,home):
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
        links.append((page.number,(LEFT-5,17,LEFT+tw+5,70),home,0))
    capacity=INDEX_ROWS*INDEX_COLS
    colwidth=(W-LEFT*2+36)/INDEX_COLS
    for j in range(fronts):
        front=start_page();box(0,0,W,200,BLUE);disk(1038,104,65,OCHRE)
        contents.append(f'q 0 {H-200} {W} 200 re W n')
        for t in range(18):
            y=H-113-t*3.9
            contents.append(f'1 1 1 RG {1.5+t*.04:.2f} w 695 {y-65:.1f} m 836 {y-76+t*1.8:.1f} 940 {y+50-t*2.5:.1f} 1196 {y-6:.1f} c S')
        contents.append('Q');text(LEFT-3,113,'舟汐体全字谱',67,700,WHITE)
        text(477,111,f'Boaty Tide {VERSION}',30,400,WHITE)
        text(LEFT,162,f'{len(cm):,} 个码位　　{len(blocks)} 个区段　　{nstyles} 个字重　　{index["unencoded"]:,} 个未编码字形',21,400,WHITE)
        text(LEFT,248,f'索引 {j+1} / {fronts}　　 区段　/　字形数　/　起始页',20,400,GRAY)
        if fronts>1:
            page_to=(j+1)%fronts
            nav='下一页索引' if page_to else '返回首页索引'
            if j==0 and fronts==2:nav='下一页索引　含未编码字形'
            width_nav=text(W-LEFT,248,nav,21,700,BLUE,1)
            links.append((j,(W-LEFT-width_nav-6,214,W-LEFT+6,262),page_to,0))
        entries=sections[j*capacity:(j+1)*capacity]
        # Reserve a separate column for the GID index on the last spread.
        split=len(blocks)-j*capacity
        separate=0<split<=INDEX_ROWS*(INDEX_COLS-1) and 0<len(entries)-split<=INDEX_ROWS
        for k,(_,zh,a,b,n) in enumerate(entries):
            i=j*capacity+k
            col,row=divmod(k,INDEX_ROWS)
            if separate:
                col,row=divmod(k,ceil(split/2)) if k<split else (2,k-split)
            x=LEFT+colwidth*col;y=272+row*40;right=x+colwidth-36
            dest,at=start[i]
            rule(x,y,right,y);tw=text(x,y+27,zh,21,400)
            nw=text(right-61,y+27,f'{n:,}',20,400,GRAY,1)
            assert x+tw+8<right-61-nw,(zh,tw,nw)
            text(right,y+27,str(dest+1),20,700,BLUE,1)
            links.append((j,(x,y,right,y+39),dest,at))
        if separate and split<=18:
            text(LEFT,693,'未编码字形',24,700,NAVY)
            text(LEFT,731,'按 GID 查找。日文、组合、竖排和变体标明主要用途。',21,400)
            text(LEFT,766,'复制字样可取一种原文写法，日语和竖排等设置需另行指定。',21,400)
        text(LEFT,821,'点区段名跳到首字所在行，蓝色编号标出起点。点页内标题返回索引。',LABEL,400,GRAY)
        finish(front)
    for group in index['sheets']:
        page=start_page();a=group[0];z=group[-1]
        if a.cp is None:name='未编码字形'
        elif a.section==z.section:name=blocks[a.section][1]
        else:
            here=blocks[a.section:z.section+1]
            if all(b[0].startswith(EXTENSION) for b in here):
                name='汉字扩展 '+' / '.join(b[0][-1] for b in here)
            else:
                name=here[0][1]+('  /  ' if len(here)==2 else ' … ')+here[-1][1]
                if len(name)>16:name='跨区段对照'
        heading(page,name,f'{a.key}  –  {z.key}',a.section//capacity)
        used=ceil(len(group)/COLS)
        for r in range(0,used,2):box(LEFT,TOP+CH*r,CW*COLS,CH,WHITE)
        for c in range(1,COLS):rule(LEFT+CW*c,TOP,LEFT+CW*c,TOP+CH*used,'.866 .879 .896',.42)
        rule(LEFT,TOP,W-LEFT,TOP,NAVY,.93)
        for b,cell in enumerate(group):
            x=LEFT+(b%COLS)*CW;y=TOP+(b//COLS)*CH
            first=(cell.gid if cell.cp is None else cell.cp)==sections[cell.section][2]
            tw=text(x+CW/2,y+LABEL_Y,cell.label,LABEL,400,BLUE if first else GRAY,.5)
            assert tw<CW-6,(cell,tw)
            for t,wt in enumerate(STYLES):
                # Identity-H paints the TTF's actual glyph, including .notdef.
                u,v=sample_position(tt[wt],cell.gid,x+t*SLOT,y)
                contents.append(f'BT {NAVY} rg /T{wt} {SAMPLE} Tf 1 0 0 1 {u:.3f} {H-v:.3f} Tm <{cell.gid:04X}> Tj ET')
        if used<ROWS:
            bottom=TOP+CH*used;rule(LEFT,bottom,W-LEFT,bottom)
            room=H-LEFT-bottom-24
            if room>=65:
                box(LEFT,bottom+24,W-2*LEFT,room,ICE);y=bottom+24+room/2+8
                if room>=290:
                    line=bottom+24+(room-290)/2+55
                    for k,wt in enumerate(STYLES):
                        x=LEFT+(k+.5)*(W-2*LEFT)/nstyles
                        text(x,line,'舟汐体',59,wt,NAVY,.5)
                        text(x,line+66,'Boaty Tide',32,wt,NAVY,.5)
                        text(x,line+136,f'{wt}   {STYLES[wt]}',21,wt,GRAY,.5)
                    y=line+235
                if a.cp is not None:
                    title=f'继续查看 {index["unencoded"]:,} 个未编码字形';dest=start[len(blocks)][0]
                else:title='返回全字谱索引';dest=0
                tw=text(W/2,y,title,22,700,BLUE,.5)
                links.append((page.number,(W/2-tw/2-5,y-31,W/2+tw/2+5,y+14),dest,0))
        finish(page)
    for src,r,dest,y in links:doc[src].insert_link({'kind':fitz.LINK_GOTO,'from':fitz.Rect(*r),'page':dest,'to':fitz.Point(0,y)})
    doc.set_toc(toc);doc.set_metadata({'title':TITLE,'author':'boatylab','subject':'五档静态字重逐字对照','creator':f'Boaty Tide {VERSION}'})
    target=out/FILE;doc.save(target,garbage=3,deflate=True,deflate_fonts=True,no_new_id=True);doc.close()
    for font in tt.values():font.close()
    del tt
    verify(root,out,report)

def verify(root,out,report):
    target=out/FILE
    if target.stat().st_size>=LIMIT:raise ValueError(f'{target} must be smaller than 100 MiB')
    faces,tt,index,gid=open_faces(root)
    blocks=index['blocks'];fronts=index['fronts'];nstyles=len(STYLES)
    total=fronts+len(index['sheets']);cm=tt[400].getBestCmap()
    order=tt[400].getGlyphOrder()
    start,toc=destinations(index);extra=set(map(ord,index['added']));pages={}
    if VERSION=='3.000':assert total==327
    # Re-open and check the actual text trace, including blank and zero-advance cells.
    with fitz.open(target) as d:
        assert not d.is_repaired and len(d[0].get_fonts())==len(faces)
        assert d.metadata['title']==TITLE and d.metadata['creator']==f'Boaty Tide {VERSION}'
        for xref,ext,kind,ps,resource,encoding in d[0].get_fonts():
            assert d.extract_font(xref)[3]==faces[int(resource[1:])].read_bytes(),ps
            ref=int(d.xref_get_key(xref,'ToUnicode')[1].split()[0])
            body=d.xref_stream(ref).split(b'endcodespacerange',1)[1]
            pairs=re.findall(rb'^<([0-9A-F]{4})> <([0-9A-F]+)>$',body,re.M)
            raw={int(k,16):bytes.fromhex(v.decode()).decode('utf-16-be') for k,v in pairs}
            assert len(pairs)==len(order) and raw==index['sources'],ps
        bookmarks=d.get_toc(simple=False);links=[]
        assert len(d)==total and d.get_toc()==[b[:3] for b in toc]
        for p in range(fronts):
            rows=d[p].get_links()
            if fronts>1:
                nav=rows.pop(0)
                assert nav['kind']==fitz.LINK_GOTO and nav['page']==(p+1)%fronts
            links.extend(rows)
        assert [l['page'] for l in links]==[v[0] for v in start.values()]
        for i,(dest,y) in start.items():
            page=d[i//(INDEX_ROWS*INDEX_COLS)];section=index['sections'][i]
            assert abs(bookmarks[i+fronts][3]['to'].y-y)<.01 and abs(links[i]['to'].y-y)<.01,i
            assert links[i]['kind']==fitz.LINK_GOTO and page.rect.contains(links[i]['from'])
            cell=page.get_textbox(links[i]['from']).splitlines()
            assert cell==[section[1],f'{section[4]:,}',str(dest+1)],(i,cell)
        traces=Counter();seen=[];seen_gids=[];names=[p.stem for p in faces.values()]
        weights=list(STYLES);gap=CH;min_pt=1000
        alphabet={c for sheet in index['sheets'] for cell in sheet for c in cell.label if c!=' '}
        tops={c:bounds(tt[400],cm[ord(c)])[3] for c in alphabet}
        for i,p in enumerate(d):
            spans=p.get_texttrace()
            min_pt=min(min_pt,min(s['size'] for s in spans))
            assert p.rect==fitz.Rect(0,0,W,H)
            if i<fronts:continue
            number=[''.join(chr(ch[0]) for ch in s['chars']) for s in spans if s['size']==22 and s['bbox'][0]>W-130]
            assert number==[str(i+1)],(i+1,number)
            chunk=index['sheets'][i-fronts]
            proof=[s for s in spans if abs(s['size']-SAMPLE)<.01]
            assert len(proof)==len(chunk)*nstyles,(i,len(proof),len(chunk)*nstyles)
            labels=[s for s in spans if abs(s['size']-LABEL)<.01]
            assert len(labels)==len(chunk),(i,len(labels))
            for j,label in enumerate(labels):
                value=''.join(chr(ch[0]) for ch in label['chars'])
                left=LEFT+j%COLS*CW;top=TOP+j//COLS*CH
                assert value==chunk[j].label and left<label['bbox'][0]<label['bbox'][2]<left+CW,(i,j,value)
                assert abs(label['chars'][0][2][1]-top-LABEL_Y)<.01,(i,j,value)
            for a,span in enumerate(proof):
                cell,t=divmod(a,nstyles);wt=weights[t]
                item=chunk[cell];cp=item.cp
                chars=span['chars'];g=chars[0][1];x,y=chars[0][2];face=span['font']
                # Multi-scalar mappings have a single drawn glyph and one or
                # more continuation records with glyph ID -1 in MuPDF.
                source=''.join(chr(c[0]) for c in chars)
                assert g==item.gid and source==index['sources'][g],(i,source,g,item)
                assert all(c[1]==-1 for c in chars[1:]) and span['type']==0 and span['opacity']==1
                assert face==names[t],(i,cp,face,names[t]);traces[face]+=1
                if not t:
                    seen_gids.append(g)
                    if cp is not None:seen.append(cp)
                    if cp in extra:pages[cp]=i+1
                    if index['sections'][item.section][2]==(g if cp is None else cp):
                        link=links[item.section]
                        assert link['page']==i and abs(link['to'].y+3-(TOP+cell//COLS*CH))<.01,(i+1,item,y)
                    label_top=LABEL_Y-LABEL*max(tops[c] for c in item.label if c!=' ')/1000
                # Measure the printed origin against every outline, including
                # combining marks, overhanging letters and full-cell symbols.
                box_left=LEFT+(cell%COLS)*CW+t*SLOT;box_top=TOP+(cell//COLS)*CH
                ink=bounds(tt[wt],order[g]);scale=SAMPLE/1000
                if ink:
                    x0,y0,x1,y1=ink
                    space=min(x+x0*scale-box_left,box_left+SLOT-x-x1*scale,
                              y-y1*scale-box_top,box_top+label_top-y+y0*scale)
                    assert space>1,(i,item,wt,space)
                    gap=min(gap,space)
                else:assert cp is not None and (chr(cp).isspace() or cp==0xFFA0),(i,item,wt)
            more=H-LEFT-(TOP+ceil(len(chunk)/COLS)*CH+24)>=65
            expected_links=[chunk[0].section//(INDEX_ROWS*INDEX_COLS)]
            if more:expected_links.append(0 if chunk[0].cp is None else start[len(blocks)][0])
            assert [l['page'] for l in p.get_links()]==expected_links,(i,expected_links)
            text=p.get_text()
            assert [c.label for c in chunk]==re.findall(r'^U\+[0-9A-F]{4,5}$|GID \d+  (?!–)[^\n]+',text,re.M),i+1
            assert (chunk[0].key+'–'+chunk[-1].key).replace(' ','') in ''.join(text.split()),i+1
            if chunk[0].cp is not None:
                assert [ord(c) for c in text if ord(c) in extra]==[row.cp for row in chunk if row.cp in extra for _ in weights],i+1
        assert seen==sorted(cm) and sorted(seen_gids)==list(range(len(order)))
        assert traces==Counter({n:len(order) for n in names})
        assert set(pages)==extra and min_pt>=19.5
        sections={}
        for en,_,a,b,n in blocks:
            if en.startswith(EXTENSION):
                sections[en[-1]]={'first':f'U+{a:04X}','last':f'U+{b:04X}','count':n,'pages':[pages[a],pages[b]]}
        if VERSION=='3.000':
            assert [v['pages'] for v in sections.values()]==[[27,28],[323,323],[324,324],[324,324],[324,326]],sections
        print(total,'pages',traces,'samples in order',target.stat().st_size,'bytes',flush=True)
        if report:
            report.mkdir(exist_ok=True,parents=True)
            first_gid=start[len(blocks)][0]+1
            for n in sorted({1,2,fronts+1,4,7,15,19,213,319,first_gid-1,first_gid,total,*pages.values()}):
                d[n-1].get_pixmap().save(report/f'atlas-{n}.png')
            summary={'pages':len(d),'bookmarks':len(d.get_toc()),'index_links':len(links),'index_pages':fronts,
                     'return_links':len(d)-fronts,'glyphs_in_text_trace':dict(traces),'encoded_distinct':len(seen),
                     'unencoded_distinct':index['unencoded'],'unencoded_samples':index['unencoded']*nstyles,
                     'first_unencoded_page':first_gid,'sample_pt':SAMPLE,'label_pt':LABEL,
                     'min_text_pt':min_pt,'blocks':len(blocks),'han':sum(b[4] for b in blocks if b[0].startswith('CJK Unified Ideographs')),
                     'glyphs_per_weight':len(tt[400].getGlyphOrder()),'standard':len(index['standard']),
                     'added_distinct':len(pages),'supplementary_distinct':sum(cp>0xffff for cp in seen),
                     'supplementary_samples':sum(cp>0xffff for cp in seen)*nstyles,'extensions':sections,
                     'min_sample_clearance_pt':round(gap,3),'sha256':sha256(target.read_bytes()).hexdigest()}
            (report/'atlas.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    for font in tt.values():font.close()

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--report',type=Path)
    ap.add_argument('--verify-only',action='store_true');args=ap.parse_args()
    (verify if args.verify_only else build)(ROOT,ROOT/'specimens',args.report)
