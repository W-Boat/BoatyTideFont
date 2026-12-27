"""Generate an editable two-face Chinese and Latin A4 proof using python-docx."""
from pathlib import Path
from io import BytesIO
import sys,uuid,zipfile,hashlib
from docx import Document
from docx.oxml import OxmlElement as element
from docx.oxml.ns import qn
from docx.shared import Pt,Mm,RGBColor
from docx.enum.text import WD_TAB_ALIGNMENT
from lxml import etree as et

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from catalog.metrics import ROOT, VERSION

def proof(root):
    d=Document();s=d.sections[0];s.page_width=Mm(210);s.page_height=Mm(297)
    s.top_margin=Mm(23);s.bottom_margin=Mm(21);s.left_margin=Mm(24);s.right_margin=Mm(24)
    d.core_properties.author='boatylab';d.core_properties.title='雨后的第一班船　舟汐体横排校样'
    blue='1647D5';dark='0B1B46';rust='A73414';text='26364F'
    def typeface(r,sz,bold,color):
        r.font.name='Boaty Tide';r.font.size=Pt(sz);r.font.bold=bold;r.font.color.rgb=RGBColor.from_string(color)
        names=r._element.get_or_add_rPr().rFonts
        names.set(qn('w:eastAsia'),'舟汐体');names.set(qn('w:cs'),'Boaty Tide')
        for key in list(names.attrib):
            if 'theme' in key.lower():del names.attrib[key]
    typeface(d.styles['Normal'],12,False,dark)
    def para(line,size,step,after=0,b=False,color=dark,parent=None,tabs=()):
        p=d.add_paragraph() if parent is None else parent.paragraphs[0]
        fmt=p.paragraph_format;fmt.space_before=Pt(0);fmt.space_after=Pt(after);fmt.line_spacing=Pt(step)
        p._p.get_or_add_pPr().append(et.fromstring('<w:snapToGrid xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" w:val="0"/>'))
        for pos,kind in tabs:fmt.tab_stops.add_tab_stop(Mm(pos),kind)
        typeface(p.add_run(line),size,b,color)
    right=WD_TAB_ALIGNMENT.RIGHT;left=WD_TAB_ALIGNMENT.LEFT
    para('白沙岛手记\tWhite Sand Island',13,22,21,True,blue,tabs=[(161,right)])
    para('雨后的第一班船',37,59,9,True)
    para('清晨六点，船还没有进港，卖鱼的摊子已经摆好了。',15,28,17,False,blue)
    para('昨夜落了一场大雨。沿着石堤往东走，鞋底踩过一小片积水，水里的灯塔晃了晃。远处的船先是一个白点，过了一会儿，才看清船舷上那道蓝线。',13,24,12,False,text)
    para('等船的人并不多。一个小孩蹲在芦苇边，指着水面叫我看。两只小䴙䴘一前一后钻进水里，再冒头时，已经到了码头的另一边。',13,24,23,False,text)
    para('从东港出发',20,32,6,True)
    tabs=[(54,left),(94,left),(161,right)]
    para('航线\t开船\t航程\t单程船票',11,23,1,True,blue,tabs=tabs)
    for row in ['灯塔湾\t07:35\t25 分钟\t¥28.00','青石码头\t08:10\t40 分钟\t¥46.00','南礁岛\t09:05\t55 分钟\t¥68.00']:
        para(row,12,23,1,tabs=tabs)
    para('示例时刻表，航线与票价均为虚构。',10.5,22,18,False,text)
    para('早市里的新鲜字',18,30,6,True,rust)
    para('鱼摊的纸牌上写着「𩽾𩾌」。船票背面印着小小的英文，Morning vessel · Ticket office。翻过来，港口的章刚好盖在日期上。',12,22,0,False,text)
    para(f'舟汐体　{VERSION}\t常规 400　／　粗体 700',10.5,18,0,False,blue,s.footer,[(161,right)])
    dest=root/'specimens/Ferry.docx';stream=BytesIO();d.save(stream)
    with zipfile.ZipFile(stream) as zipin:files={n:zipin.read(n)for n in zipin.namelist()}
    ct=et.fromstring(files['[Content_Types].xml']);table=et.fromstring(files['word/fontTable.xml']);config=et.fromstring(files['word/settings.xml'])
    T='{http://schemas.openxmlformats.org/package/2006/content-types}'
    ct.insert(0,et.Element(T+'Default',Extension='odttf',ContentType='application/vnd.openxmlformats-officedocument.obfuscatedFont'))
    ns='http://schemas.openxmlformats.org/package/2006/relationships';rels=et.Element('{'+ns+'}Relationships',nsmap={None:ns})
    entries=[]
    for name,alt in [('Boaty Tide','舟汐体'),('舟汐体','Boaty Tide')]:
        el=element('w:font');el.set(qn('w:name'),name);table.append(el);entries.append(el)
        for tag,value in [('altName',alt),('family','swiss'),('pitch','variable')]:
            v=element('w:'+tag);v.set(qn('w:val'),value);el.append(v)
    faces={}
    for n,(role,sty)in enumerate([('Regular','Regular'),('Bold','Bold')],1):
        src=root/'fonts/ttf'/('BoatyTide-'+sty+'.ttf');body=src.read_bytes();faces[sty]=hashlib.sha256(body).hexdigest()
        # Use the native OOXML embedded-font packaging convention. Both aliases
        # refer to the same OpenType source. No subsetting or external links.
        uid=uuid.uuid5(uuid.NAMESPACE_URL,faces[sty]);key=uid.bytes[::-1]*2
        name=f'fonts/{sty}.odttf';files['word/'+name]=bytes(b^v for b,v in zip(body,key))+body[32:]
        et.SubElement(rels,'{'+ns+'}Relationship',Id=f'rId{n}',Target=name,Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/font')
        for el in entries:
            ref=element('w:embed'+role);ref.set(qn('r:id'),f'rId{n}');ref.set(qn('w:fontKey'),'{'+str(uid).upper()+'}');ref.set(qn('w:subsetted'),'false');el.append(ref)
    config.insert(1,element('w:embedTrueTypeFonts'))
    for path,tree in [('word/_rels/fontTable.xml.rels',rels),('word/fontTable.xml',table),('word/settings.xml',config),('[Content_Types].xml',ct)]:
        files[path]=et.tostring(tree,encoding='UTF-8',xml_declaration=True,standalone=True)
    with zipfile.ZipFile(dest,'w')as z:
        for k,v in files.items():
            z.writestr(zipfile.ZipInfo(k,date_time=(2026,1,1,0,0,0)),v,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(dest)as z:
        assert z.testzip()is None
        for style in faces:
            name=f'word/fonts/{style}.odttf'
            assert z.read(name)==files[name]
    check=Document(dest)
    assert '𩽾𩾌' in check.paragraphs[-1].text
    assert VERSION in check.sections[0].footer.paragraphs[0].text
    print(dest.name,dest.stat().st_size)
if __name__=='__main__':proof(ROOT)
