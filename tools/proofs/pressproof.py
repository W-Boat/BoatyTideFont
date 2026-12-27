"""Typeset the DOCX's own paragraphs as an A4 reference independent of installed fonts."""
from pathlib import Path
from xml.etree import ElementTree as X
import sys,html,base64,zipfile,fitz
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from catalog.metrics import ROOT, VERSION

W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def paragraph(p,foot=False):
    r=p.find(W+'r');f=r.find(W+'rPr');style=p.find(W+'pPr');sp=style.find(W+'spacing')
    def v(n):return f.find(W+n).get(W+'val')
    step=int(sp.get(W+'line'))/20;gap=int(sp.get(W+'after'))/20
    weight='400'if v('b')=='0'else '700';size=int(v('sz'))/2
    cols=[html.escape(t.text)for t in r.findall(W+'t') if t.text]
    if len(cols)==4:grid='54mm 40mm 37mm 31mm'
    elif len(cols)==2:grid='1fr auto'
    else:grid='1fr'
    layout='display:grid;grid-template-columns:'+grid+';' if len(cols)>1 else ''
    pos='position:absolute;bottom:11mm;left:24mm;right:24mm;'if foot else ''
    return f'<p style="{pos}{layout}font-size:{size}pt;line-height:{step}pt;margin-bottom:{gap}pt;font-weight:{weight};color:#{v("color")}">'+''.join('<span>'+t+'</span>'for t in cols)+'</p>'
def export(root):
    folder=root/'specimens';dest=folder/'Ferry.pdf';doc=folder/'Ferry.docx'
    with zipfile.ZipFile(doc)as z:
        paras=X.fromstring(z.read('word/document.xml')).findall('.//'+W+'p');foot=X.fromstring(z.read('word/footer1.xml')).find(W+'p')
    sheet='@page{size:210mm 297mm;margin:0}*{box-sizing:border-box}body{font-family:Tide;margin:0;width:210mm;height:297mm;padding:23mm 24mm 0}p{margin:0}p span+span:last-child{text-align:right}'
    for n,w in [('Regular',400),('Bold',700)]:
        data=base64.b64encode((root/'fonts/web'/f'BoatyTide-{n}.woff2').read_bytes()).decode()
        sheet+=f'@font-face{{font-family:Tide;src:url(data:font/woff2;base64,{data});font-weight:{w}}}'
    page='<html lang="zh-CN"><meta charset="utf-8"><title>雨后的第一班船</title><style>'+sheet+'</style><body>'+''.join(map(paragraph,paras))+paragraph(foot,True)+'</body></html>'
    with sync_playwright()as pw:
        b=pw.chromium.launch();p=b.new_page(offline=True);p.set_content(page);p.evaluate('async()=>{await document.fonts.ready}');
        assert p.evaluate('()=>[...document.fonts].every(f=>f.status==="loaded")')
        assert p.evaluate('()=>[...document.querySelectorAll("p")].every(e=>e.scrollWidth<=e.clientWidth+1)')
        data=p.pdf(prefer_css_page_size=True,print_background=True);b.close()
    pdf=fitz.open(stream=data,filetype='pdf');assert len(pdf)==1
    fonts=sorted(set(it[3].split('+')[-1]for it in pdf[0].get_fonts()));assert fonts==['BoatyTide-Bold','BoatyTide-Regular'],fonts
    compact=''.join(pdf[0].get_text().split());assert '小䴙䴘'in compact and '𩽾𩾌'in compact and '船票'in compact
    assert VERSION in compact
    pdf.set_metadata({'title':'雨后的第一班船　舟汐体 A4 印样','author':'boatylab','creator':f'Boaty Tide {VERSION}'});pdf.save(dest,garbage=4,deflate=True,no_new_id=True);pdf.close()
    print('PDF',dest.name,fonts)
if __name__=='__main__':export(ROOT)
