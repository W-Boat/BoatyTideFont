"""Draw the masthead and make tiny UI fonts. Originals in fonts/ stay complete."""
import html,json,re
from xml.etree import ElementTree
from pathlib import Path
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
import uharfbuzz as hb

ROOT=Path(__file__).resolve().parents[2]
ASSETS=ROOT/'assets'

def lettering(label,style,spacing=0):
    src=ROOT/'fonts/ttf'/f'BoatyTide-{style}.ttf'
    f=TTFont(src);font=hb.Font(hb.Face(src.read_bytes()))
    buf=hb.Buffer();buf.add_str(label);buf.guess_segment_properties();hb.shape(font,buf,{'ss01':True})
    x=0;fig=[];bounds=[]
    for info,pos in zip(buf.glyph_infos,buf.glyph_positions):
        g=f['glyf'][f.getGlyphName(info.codepoint)];pen=SVGPathPen(None);g.draw(pen,None)
        if pen.getCommands():
            bounds.append((x+pos.x_offset+g.xMin,g.yMin+pos.y_offset,x+pos.x_offset+g.xMax,g.yMax+pos.y_offset))
            fig.append(f'<path transform="translate({x+pos.x_offset} {pos.y_offset})" d="{pen.getCommands()}"/>')
        x+=pos.x_advance+spacing
    l,b,r,t=zip(*bounds);left,bottom,right,top=min(l)-2,min(b)-2,max(r)+2,max(t)+2
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{left} {-top} {right-left} {top-bottom}" fill="currentColor" role="img" aria-label="{html.escape(label)}"><g transform="scale(1 -1)">{"".join(fig)}</g></svg>'

def cursors():
    # Keep the cursor aligned with the typeface's sail. The sun at (4, 4)
    # marks the actual hotspot, clear of the drawing and the text beneath it.
    sail=ElementTree.parse(ASSETS/'sail.svg').getroot()
    path=sail.find('.//{http://www.w3.org/2000/svg}path').get('d')
    for name,ink,tilt in [('cursor','#0a1c41',-6),('cursor-link','#174dec',-13)]:
        svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="30" height="30" viewBox="0 0 30 30">
<circle cx="4" cy="4" r="3.2" fill="#fc572d" stroke="#f8f8f2" stroke-width="1.2"/>
<g transform="rotate({tilt} 16 16)">
<svg x="4" y="4" width="24" height="23" viewBox="{sail.get('viewBox')}" overflow="visible">
<path transform="scale(1 -1)" fill="{ink}" stroke="#f8f8f2" stroke-width="57" stroke-linejoin="round" paint-order="stroke" d="{path}"/>
</svg></g></svg>
'''
        (ASSETS/f'{name}.svg').write_text(svg,encoding='utf8',newline='\n')


def ranges(codes):
    seq=[]
    for cp in sorted(codes):
        if seq and cp==seq[-1][1]+1:seq[-1][1]=cp
        else:seq.append([cp,cp])
    return seq


def coverage():
    with TTFont(ROOT/'fonts/ttf/BoatyTide-Regular.ttf') as font:
        codes=set(font.getBestCmap())
        # Include default UVS records too. A None glyph means the base glyph is used.
        selectors={}
        for table in font['cmap'].tables:
            if table.format==14:
                for vs,entries in table.uvsDict.items():
                    bases={cp for cp,_ in entries}
                    if not bases<=codes or len(bases)!=len(entries) or vs in selectors:
                        raise ValueError(f'Invalid variation sequence list for U+{vs:04X}')
                    selectors[vs]=ranges(bases)
    data={'tideCoverage':ranges(codes),'tideSelectors':selectors}
    script=''.join(f'window.{k}='+json.dumps(v,separators=(',',':'))+';\n' for k,v in data.items())
    (ASSETS/'coverage.js').write_text(script,encoding='utf8',newline='\n')
    return codes


def build():
    for name,text,style,space in [('han','舟汐体','SemiBold',-16),('latin','Boaty Tide','Light',-16),('logo','boatylab','Bold',-12),('sail','\ue000','Bold',0)]:
        drawing=lettering(text,style,space)
        drawing=drawing.replace('currentColor','#174dec' if name=='sail' else '#0a1c41')
        (ASSETS/f'{name}.svg').write_text(drawing+'\n','utf8')
    cursors()
    codes=coverage()
    # Keep numbers, Latin, UI labels, and the identity glyph. Exclude the big
    # character index, which is displayed with unabridged fonts on demand.
    chars='舟汐体简体中文黑体字样试排查字在线设计手册下载字体切换至深色浅色打开菜单关闭常规暗淡墨海白帆岛船雨潮风行间距前后首页目录上一页下一页共纸张全部更多返回授权许可复制分享图文打印细体中等半粗体常规放大缩小还原调整正文字号标题符号默认展开收起数字标点拉丁字母汉字五档英文等宽对照查看请输入目标位置未录页面预览码位基本字库在文档使用规范没有匹配的字符参考线雅黑帆船笔画集位置反馈问题更改重置明信片尺寸海面与潮汐细节\ue000→↗←↓↑，。；！？、：「」《》“”·…—（）×−　＋'
    for p in [ROOT/'index.html',ROOT/'glyphs/index.html',ASSETS/'common.js',ASSETS/'site.js',
              ROOT/'glyphs/glyphs.js',ROOT/'tools/catalog/build.py',ROOT/'manual/reader.js']:
        if p.is_file():
            chars+=''.join(c for c in p.read_text('utf8') if ord(c)>126 and ord(c) in codes)
    # The book pages use separate fonts. Only the reader controls and chapter names use UI.
    manual=ROOT/'manual/index.html'
    if manual.is_file():
        shell,_,pages=manual.read_text('utf8').partition('<template')
        chars+=html.unescape(shell+''.join(re.findall(r'data-title="([^"]+)"',pages)))
    lines='一叶舟，千里月潮汐晚风吹过，船帆慢慢鼓了起来。Across the bay, 07:35 Far at sea ocean boatylab 通往海面「开船了！」“等一等。”明天几点？「有船吗？」《听海》\ue000Été à la mer Áéǎàǖǘǚǜāáǎàãöéỵệắ船票港湾'
    lines+='骨直海'  # Home page glyph links
    faces=['Light','Regular','Medium','SemiBold','Bold']
    drawings={c:[] for c in '舟汐体'}
    for face in faces:
        with TTFont(ROOT/'fonts/ttf'/f'BoatyTide-{face}.ttf') as f:
            for c,paths in drawings.items():
                pen=SVGPathPen(None);f['glyf'][f.getBestCmap()[ord(c)]].draw(pen,None);paths.append(pen.getCommands())
    (ASSETS/'outlines.js').write_text('window.tideOutlines='+json.dumps(drawings,ensure_ascii=False)+';\n','utf8')
    for family,styles,body,label,zh in [('line',faces,lines,'Lines','字样'),('ui',['Regular','Medium','Bold'],chars,'UI','界面')]:
      wanted=(set(map(ord,body))|set(range(32,256)))&codes
      for style in styles:
        src=ROOT/'fonts/ttf'/f'BoatyTide-{style}.ttf';font=TTFont(src,recalcTimestamp=False)
        opts=subset.Options();opts.layout_features=['*'];opts.name_IDs=['*'];opts.name_languages=['*'];opts.hinting=False
        cutter=subset.Subsetter(opts);cutter.populate(unicodes=wanted);cutter.subset(font)
        # FontTools also keeps mirrored symbols for bidirectional text.
        missing=wanted-set(font.getBestCmap())
        if missing:
            raise ValueError(f'Incomplete {family} subset for {style}: {sorted(missing)}')
        for n in font['name'].names:
            if n.nameID in (1,3,4,6,16):
                name=n.toUnicode().replace('BoatyTide-',f'BoatyTideSite{label}-').replace('Boaty Tide',f'Boaty Tide Site {label}').replace('舟汐体',f'舟汐体网页{zh}子集')
                n.string=name.encode(n.getEncoding())
        font.flavor='woff2';path=ASSETS/(family+'-'+style.lower()+'.woff2');font.save(path)
        print(family,style,len(font.getBestCmap()),path.stat().st_size)

if __name__=='__main__':build()
