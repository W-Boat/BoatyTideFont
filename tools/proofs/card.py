"""Make an A6 duplex vector proof from the original postcard spread."""
from pathlib import Path
import fitz,sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from catalog.metrics import ROOT, VERSION

def export(root):
    src=root/'manual/BoatyTide.pdf';dest=root/'specimens/Postcard.pdf'
    doc=fitz.open();factor=72/25.4;size=fitz.Rect(0,0,148*factor,105*factor)
    with fitz.open(src) as source:
        clips=sorted([e['rect'] for e in source[20].get_drawings() if abs(e['rect'].width-size.width)<1 and abs(e['rect'].height-size.height)<1],key=lambda x:x.x0)
        assert len(clips)==2
        for clip in clips:
            p=doc.new_page(width=size.width,height=size.height)
            p.show_pdf_page(p.rect,source,20,clip=clip,keep_proportion=False)
    doc.set_metadata({'title':'小䴙䴘　白沙岛观鸟手记','author':'boatylab','creator':f'舟汐体 {VERSION}'})
    doc.set_toc([[1,'小䴙䴘',1],[1,'写于白沙岛',2]]);doc.save(dest,deflate=True,garbage=4,no_new_id=True);doc.close()
    with fitz.open(dest)as doc:
        assert len(doc)==2 and '小䴙䴘'in doc[0].get_text()and '阿禾'in doc[1].get_text()
        for p in doc:
            assert not p.get_images() and not p.get_links()
            assert abs(p.rect.width-size.width)<.01 and abs(p.rect.height-size.height)<.01
            assert all(p.rect.contains(fitz.Rect(*b[:4]))for b in p.get_text('blocks'))
            assert p.get_pixmap(dpi=300).width in (1748,1749)
    print(dest.name,dest.stat().st_size)
if __name__=='__main__':export(ROOT)
