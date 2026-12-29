"""Independent variable-font validation, including OTS, HarfBuzz and FreeType."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from io import BytesIO
import ctypes,sys,json,ots,freetype as ft,uharfbuzz as hb
from fontTools.ttLib import TTFont
from audit import equal
from fontdata import STANDARD, read_version

def test(root):
    vf=root/'Variable/BoatyTide-Grade.ttf';web=vf.with_suffix('.woff2');regular=root/'TTF/BoatyTide-Regular.ttf';q=root/'校验'
    details=json.loads((q/'grade.json').read_text('utf8'))
    for key,path in [('base',regular),('ttf',vf),('woff2',web)]:assert sha256(path.read_bytes()).hexdigest()==details[key]
    with TemporaryDirectory()as tmp:
        decoded=Path(tmp)/'web.ttf'
        for path in (vf,web):
            r=ots.sanitize(str(path),*([str(decoded)]if path==web else []),capture_output=True,check=False);assert not r.returncode and not r.stderr,(path,r.returncode,r.stderr[:512])
        tw=TTFont(BytesIO(decoded.read_bytes()))
    f=TTFont(vf);o=TTFont(regular);assert f.getBestCmap()==o.getBestCmap()==tw.getBestCmap()
    assert o['hmtx'].metrics==f['hmtx'].metrics==tw['hmtx'].metrics
    for tag in ('gvar','fvar','STAT','GPOS','GSUB','GDEF'):
        assert f.getTableData(tag)==tw.getTableData(tag),tag
    for tag in ('GSUB','GPOS','GDEF'):assert f.getTableData(tag)==o.getTableData(tag)
    a=f['fvar'].axes[0];assert (a.axisTag,a.minValue,a.defaultValue,a.maxValue)==('GRAD',-30,0,30)
    assert f['name'].getName(a.axisNameID,3,1,2052).toUnicode()=='墨色'
    assert f['name'].getName(16,3,1,2052).toUnicode()=='舟汐体'
    assert f['name'].getDebugName(13)==(root/'OFL.txt').read_text('utf8')
    version = read_version()
    assert f['name'].getDebugName(3) == f'{version};BTYL;BoatyTide-Grade'
    assert f['name'].getDebugName(5) == 'Version ' + version
    assert abs(f['head'].fontRevision - float(version)) < .00001
    order = f.getGlyphOrder()
    assert order == o.getGlyphOrder() == tw.getGlyphOrder()
    # The halfwidth kana and spacing voice marks participate in GRAD while
    # retaining their 500-unit cells. Combining voice marks remain zero-width.
    cmap = f.getBestCmap()
    assert len(STANDARD) == details['standard_moving'] == 8105
    assert all(f['gvar'].variations.get(cmap[cp]) for cp in STANDARD)
    for cp in range(0xff66, 0xffa0):
        name = cmap[cp]
        assert f['hmtx'][name][0] == 500 and f['gvar'].variations.get(name), hex(cp)
    for cp in (0x3099, 0x309a):
        assert f['hmtx'][cmap[cp]][0] == 0 and not f['gvar'].variations.get(cmap[cp])
    for cp in (0x02ca, 0x02cb, 0x02c6, 0x02dc):
        assert f['hmtx'][cmap[cp]][0] == 412 and not f['gvar'].variations.get(cmap[cp])
    assert all(f['gvar'].variations.get(cmap[cp]) for cp in (0x0490, 0x0491))
    hook = cmap[0x64E8]
    if list(f['glyf'][hook].coordinates[97:100]) == [(444,379),(442,394),(442,362)]:
        for master in f['gvar'].variations[hook]:
            assert len({x for x,y in master.coordinates[97:100]}) == 1, 'GRAD hook alignment'
    nonempty = 0
    for n in order:
        g=f['glyf'][n];assert equal(g,o['glyf'][n])and equal(g,tw['glyf'][n]),n
        nonempty += bool(g.numberOfContours)
        for font in (f,o,tw):del font['glyf'].glyphs[n]
    del f,o,tw
    print('Grade tables, default drawing and OTS decoded web font match',flush=True)
    data=vf.read_bytes();face=ft.Face.from_bytes(data);ff=hb.Font(hb.Face(data));ref=hb.Font(hb.Face(regular.read_bytes()))
    def shaping(font,txt):
        buf=hb.Buffer();buf.add_str(txt);buf.guess_segment_properties();hb.shape(font,buf,{'ss01':True});return [(i.codepoint,p.x_advance,p.x_offset,p.y_offset)for i,p in zip(buf.glyph_infos,buf.glyph_positions)]
    samples=[''.join(map(chr,sorted(STANDARD))), ''.join(map(chr, range(0x9FF0, 0xA000))),
             f'Boaty Tide {version} 07:35 office ff fi ss AV ¥128.00 boatylab',
             'A\u0301i\u0302\u0301q\u0323\u0326','舟汐体 晨雾，岛外的风吹起白帆。','АБВГ ΔΩ Πάρος','あアカな',
              'フェリー ふね ロコヨ シツソン がぱ ㇷ\u309a', ''.join(map(chr, range(0xff66, 0xffa0))),
              'ㄇㄚˉ ㄇㄚˊ ㄇㄚˇ ㄇㄚˋ ˙ㄇㄚ', 'Ґанок ґрунт ˆ ˜']
    baseline=[shaping(ref,s) for s in samples];assert all(all(g[0] for g in row)for row in baseline)
    total=[];mass=[];flags=ft.FT_LOAD_NO_BITMAP|ft.FT_LOAD_RENDER|ft.FT_LOAD_NO_HINTING
    for v in (-30,-20,-10,0,10,20,30):
        ff.set_variations({'GRAD':v});face.set_var_design_coords([v]);assert [shaping(ff,s)for s in samples]==baseline
        assert [ff.get_glyph_h_advance(i) for i in range(len(order))]==[ref.get_glyph_h_advance(i) for i in range(len(order))]
        face.set_pixel_sizes(0,24);pixels=0;count=0
        for i in range(len(order)):
            face.load_glyph(i,flags);s=face.glyph.bitmap
            if s.width and s.rows:
                ink=sum(ctypes.string_at(s._FT_Bitmap.buffer,s.rows*abs(s.pitch)))
                if ink:pixels+=ink;count+=1
        assert count==nonempty,(v,count);mass.append(pixels);total.append(dict(grade=v,ppem=24,glyphs=len(order),nonempty=count,actual_ink=pixels));print(v,pixels,flush=True)
    assert all(a<b for a,b in zip(mass,mass[1:]))
    out=dict(ots=['ttf','woff2'],decoded_equal=len(order),widths_equal=len(order),standard_tests=len(STANDARD),freetype=total,harfbuzz=hb.version_string(),issues=[])
    (q/'gradecheck.json').write_text(json.dumps(out,indent=2),'utf8')
if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run Python without -O')
    test(Path(sys.argv[1]))
