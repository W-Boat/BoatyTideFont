"""Build four checked distributions. All font files are copied byte for byte."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED
import re

ROOT=Path(__file__).resolve().parents[2]
DEST=ROOT/'downloads'
RAW='https://github.com/W-Boat/BoatyTideFont/raw/refs/heads/main/'
NOTICE='\n\n舟汐体使用 SIL Open Font License 1.1 许可。分发字体时须一并保留版权和 OFL.txt 许可全文。\n'
NOTES={
    'TTF':'''舟汐体  Boaty Tide

300　细体  Light
400　常规  Regular
500　中等  Medium
600　半粗  SemiBold
700　粗体  Bold

解压后选中五款 TTF，在 Windows 上右键选择「安装」，在 macOS 上用「字体册」添加。
重新打开排版软件，搜索「舟汐体」或 Boaty Tide。正文可从 400 常规试起。''',
    'Web':'''舟汐体  Boaty Tide

将 web 目录放到网页旁，在 head 中引入样式表。

<link rel="stylesheet" href="web/text.css">

<h1 class="boaty-title">舟汐体</h1>
<p class="boaty-text">一叶舟，千里月。</p>
<p class="boaty-text boaty-sail">boatylab</p>

也可以指定 font-family: "Boaty Tide", sans-serif 和 300、400、500、600 或 700 字重。''',
    'Grade':'''舟汐体  Boaty Tide  ·  GRAD

墨色轴范围为 −30 至 +30。0 对应 400 常规，调整后字宽不变。
支持可变字体的软件可使用 grade 目录的 TTF。可变墨色版和静态常规版请择一安装。

<link rel="stylesheet" href="grade/grade.css">
<p class="boaty-grade" style="--boaty-grade: 12">一叶舟，千里月。</p>''',
    'Offline':'''舟汐体  Boaty Tide

完整解压后，用现代浏览器打开 index.html。试排、字形检索、设计手册、印样与明信片都可以离线使用，无需安装字体。
完整桌面包、网页包、墨色包、全字谱和 Word 文稿的下载链接需要联网。''',
}

def collect(folder):
    return {p.relative_to(ROOT).as_posix():p.read_bytes() for p in (ROOT/folder).rglob('*') if p.is_file() and not p.name.startswith('.')}

def pack(kind,files):
    files['OFL.txt']=(ROOT/'OFL.txt').read_bytes()
    files['使用说明.txt']=(NOTES[kind]+NOTICE).encode('utf-8-sig')
    name='BoatyTide-'+kind
    target=DEST/(name+'.zip')
    with ZipFile(target,'w') as z:
        for path,body in sorted(files.items()):
            entry=ZipInfo(name+'/'+path,date_time=(2026,1,1,0,0,0));entry.external_attr=0o100644 << 16
            compress=ZIP_STORED if path.endswith(('.png','.webp','.woff2')) else ZIP_DEFLATED
            z.writestr(entry,body,compress_type=compress,compresslevel=7)
    with ZipFile(target) as z:
        assert len(z.infolist())==len(files)
        for path,body in files.items():assert z.read(name+'/'+path)==body,path
    assert target.stat().st_size<50*1024**2
    print(target.name,len(files),target.stat().st_size,flush=True)

def offline():
    files={}
    for folder in ('assets','fonts/web','glyphs','manual'):files.update(collect(folder))
    for file in ('index.html','fonts/grade/BoatyTide-Grade.woff2','specimens/Ferry.pdf','specimens/Postcard.pdf'):
        files[file]=(ROOT/file).read_bytes()
    for file in ('assets/cover.png','assets/weights.png','assets/logo.svg'):files.pop(file,None)
    for file in ('index.html','glyphs/index.html'):
        html=files[file].decode('utf8')
        html=re.sub(r'\s*<a href="downloads/BoatyTide-Offline.zip".*?</a>','',html)
        html=re.sub(r'href="(?:\.\./)?(downloads/[^\"]+|specimens/(?:Atlas.pdf|Ferry.docx))"',r'href="'+RAW+r'\1"',html)
        html=html.replace('全字谱 PDF','全字谱 PDF（联网）').replace('327 页','327 页（联网）').replace('可编辑文稿 · Word','可编辑文稿 · Word（联网）')
        html=html.replace('<em>下载</em>','<em>联网下载</em>')
        files[file]=html.encode('utf8')
    pack('Offline',files)

def main():
    DEST.mkdir(exist_ok=True)
    for kind,folder in [('TTF','ttf'),('Web','web'),('Grade','grade')]:
        files=collect('fonts/'+folder)
        pack(kind,{path.removeprefix('fonts/'):body for path,body in files.items()})
    offline()

if __name__=='__main__':main()
