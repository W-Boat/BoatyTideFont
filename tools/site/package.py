"""Build checked distributions. All font files are copied byte for byte."""
import argparse
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from catalog.metrics import ROOT, STYLES, VERSION, check_fonts

DEST=ROOT/'downloads'
REPOSITORY='W-Boat/BoatyTideFont'
BASELINE='803c03df69b7fa05daccdf1e40043d5c59c62531'
FONTS={
    'TTF': [f'ttf/BoatyTide-{style}.ttf' for style in STYLES.values()],
    'Web': ['web/text.css', *(f'web/BoatyTide-{style}.woff2' for style in STYLES.values())],
    'Grade': ['grade/grade.css', 'grade/BoatyTide-Grade.ttf', 'grade/BoatyTide-Grade.woff2'],
}
OFFLINE=[
    'index.html', 'specimens/Ferry.pdf', 'specimens/Postcard.pdf', 'fonts/grade/BoatyTide-Grade.ttf',
    *('fonts/'+path for path in FONTS['Web']),
    *('assets/'+name for name in ('common.css','common.js','coverage.js','cursor.svg','cursor-link.svg',
                                  'favicon.png','han.svg','latin.svg',
                                  'outlines.js','sail.svg','site.css','site.js','tide.js','touch.png')),
    *(f'assets/line-{style.lower()}.woff2' for style in STYLES.values()),
    *(f'assets/ui-{style}.woff2' for style in ('regular','medium','bold')),
    *('glyphs/'+name for name in ('catalog.js','glyphs.css','glyphs.js','index.html')),
    *('manual/'+name for name in ('BoatyTide.pdf','index.html','inside.webp','narrow.css','pages.css','reader.css','reader.js')),
    *(f'manual/book-{weight}.woff2' for weight in STYLES),
]
PLATES={
    '3.002': ('tide', 'edits', 'local', 'vertical', 'variants', 'math'),
    '3.003': ('cover', 'chinese', 'hiragana', 'katakana', 'kanji', 'variants', 'vertical', 'weights', 'math', 'grade'),
}
NOTICE='\n\n舟汐体采用 SIL Open Font License 1.1。分发字体时请保留版权声明、OFL.txt 和 Unicode-LICENSE.txt。\n'
NOTES={
    'Update':'''舟汐体  Boaty Tide  ·  更新图示

01  同一片海，两种写法
02  笔画留白，3.001 和 3.002 粗体对照
03  语言与地区字形
04  日语横排与竖排
05  异体字与选择符
06  行内数学符号

附 12 页 PDF 校样。对照图中标有 3.001 的字样来自上一版。''' if VERSION=='3.002' else '''舟汐体  Boaty Tide  ·  更新图示

01  五档字样
02  中文的笔画与留白
03  平假名与浊点
04  片假名与半角字形
05  中日地区字形
06  变体选择符与异体字
07  日文竖排
08  五档字重与多语种混排
09  行内数学符号
10  可变墨色

前九页使用 300、400、500、600、700 五档静态字库，末页使用可变墨色版。
附十页矢量 PDF。changes.txt 汇总自 3.001 以来的增改，layout.txt 列出排版映射，refinement.txt 记录最后一轮修订细节。三份索引用制表符分列。
当前版本仍处于开发预览阶段，可在 https://github.com/W-Boat/BoatyTideFont/issues/new 反馈问题。''',
    'TTF':'''舟汐体  Boaty Tide

300　细体  Light
400　常规  Regular
500　中等  Medium
600　半粗  SemiBold
700　粗体  Bold

升级时先移除旧版。静态常规与可变墨色版同名，建议择一安装。
解压后选中五款 TTF，在 Windows 上右键选择「安装」，在 macOS 上用「字体册」添加。
重新打开排版软件，搜索「舟汐体」或 Boaty Tide。部分软件会单列细体、中等和半粗。
排日语时请将文字语言设为日语。竖排优先用全角假名。异体字和竖排效果取决于软件的排版支持。''',
    'Web':'''舟汐体  Boaty Tide

将 web 目录放到网页旁，在 head 中引入样式表。

<link rel="stylesheet" href="web/text.css">

<h1 class="boaty-title">舟汐体</h1>
<p class="boaty-text">一叶舟，千里月。</p>
<p class="boaty-text boaty-sail">boatylab</p>
<p class="boaty-text" lang="ja" style="writing-mode: vertical-rl">海辺の喫茶店</p>

也可以指定 font-family: "Boaty Tide", sans-serif 和 300、400、500、600 或 700 字重。''',
    'Grade':'''舟汐体  Boaty Tide  ·  GRAD

墨色轴范围为 −30 至 +30。0 对应 400 常规，调整后字宽不变。
支持可变字体的软件可使用 grade 目录的 TTF。可变墨色版和静态常规版请择一安装。
网页部署时请保留同目录中的 WOFF2 和 TTF。样式表为 Chromium 和 Firefox 优先提供 WOFF2，为 WebKit 直接提供同版 TTF。

<link rel="stylesheet" href="grade/grade.css">
<p class="boaty-grade" style="--boaty-grade: 12">一叶舟，千里月。</p>''',
    'Offline':'''舟汐体  Boaty Tide

完整解压后，用现代浏览器打开 index.html。试排、字形检索、设计手册、印样与明信片都可以离线使用，无需安装字体。
完整桌面包、网页包、墨色包、全字谱和 Word 文稿的下载链接需要联网。''',
}

def pack(kind,files):
    for license_path in ('OFL.txt', 'Unicode-LICENSE.txt'):
        files[license_path]=(ROOT/license_path).read_bytes()
    files['使用说明.txt']=(NOTES[kind].replace('Boaty Tide','Boaty Tide  '+VERSION,1)+NOTICE).encode('utf-8-sig')
    name='BoatyTide-'+kind
    target=DEST/(name+'.zip')
    with ZipFile(target,'w') as z:
        for path,body in sorted(files.items()):
            entry=ZipInfo(name+'/'+path,date_time=(2026,1,1,0,0,0));entry.external_attr=0o100644 << 16
            entry.create_system=3
            compress=ZIP_STORED if path.endswith(('.png','.webp','.woff2')) else ZIP_DEFLATED
            z.writestr(entry,body,compress_type=compress,compresslevel=7)
    with ZipFile(target) as z:
        assert len(z.infolist())==len(files)
        for path,body in files.items():assert z.read(name+'/'+path)==body,path
    assert 0<target.stat().st_size<100*1024**2
    print(target.name,len(files),target.stat().st_size,flush=True)

def offline(release_links):
    files={path:(ROOT/path).read_bytes() for path in OFFLINE}
    # Local reading needs no transfer compression. Keep one variable face in
    # the archive and use the TTF that also works in WebKitGTK.
    css=files['assets/site.css']
    woff=b"url('../fonts/grade/BoatyTide-Grade.woff2') format('woff2'),"
    assert css.count(woff)==1 and b'BoatyTide-Grade.ttf' in css
    files['assets/site.css']=css.replace(woff,b'')
    published=release_links or VERSION!='3.000'
    ref='v'+VERSION if published else BASELINE
    raw=f'https://raw.githubusercontent.com/{REPOSITORY}/{ref}/'
    release=f'https://github.com/{REPOSITORY}/releases/download/{ref}/'
    targets={f'downloads/BoatyTide-{kind}.zip' for kind in (*FONTS,'Offline')}
    targets.update(('specimens/Atlas.pdf','specimens/Ferry.docx'))
    linked=set()
    def download(match):
        path=match[1]
        if path not in targets:
            raise ValueError(f'Unknown download: {path}')
        linked.add(path)
        return 'href="'+(release+Path(path).name if published else raw+path)+'"'
    for file in ('index.html','glyphs/index.html','manual/index.html'):
        html=files[file].decode('utf8')
        html=re.sub(r'href="(?:\.\./)?(downloads/[^\"]+|specimens/(?:Atlas\.pdf|Ferry\.docx))"',download,html)
        html=html.replace(f'https://raw.githubusercontent.com/{REPOSITORY}/main/',raw)
        html=html.replace(f'{REPOSITORY}/tree/main/',f'{REPOSITORY}/tree/{ref}/')
        html=re.sub(r'(全字谱 · [\d,]+ 页|全字谱 PDF|可编辑文稿 · Word)',r'\1（联网）',html)
        html=re.sub(r'<em><svg [^>]*><use href="#download-mark"/></svg></em>', '<em>联网下载</em>', html)
        if '/main/' in html:
            raise ValueError(f'Unpinned link in {file}')
        files[file]=html.encode('utf8')
    if linked!=targets:
        raise ValueError(f'Missing offline downloads: {targets-linked}')
    print('Offline downloads:',release if published else raw,flush=True)
    pack('Offline',files)

def main(release_links=False):
    DEST.mkdir(exist_ok=True)
    for kind,paths in FONTS.items():
        pack(kind,{path:(ROOT/'fonts'/path).read_bytes() for path in paths})
    offline(release_links)
    if VERSION in PLATES:
        plates=ROOT/'releases'/('v'+VERSION)
        images={f'{i:02d}-{name}.png':(plates/(name+'.png')).read_bytes() for i,name in enumerate(PLATES[VERSION],1)}
        images[f'BoatyTide-{VERSION}.pdf']=(plates.parent/f'v{VERSION}.pdf').read_bytes()
        if VERSION=='3.003':
            for name in ('changes.txt','layout.txt','refinement.txt'):
                images[name]=(plates/name).read_bytes()
        pack('Update',images)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release-links',action='store_true',help='Use Release assets even for 3.000')
    args=parser.parse_args()
    check_fonts()
    main(args.release_links)
