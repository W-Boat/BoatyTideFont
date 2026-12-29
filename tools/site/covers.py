"""Prepare app icons and render the README plates from the actual website."""
from pathlib import Path
import re
from fontTools.ttLib import TTFont
from fontTools.unicodedata import block
from playwright.sync_api import sync_playwright
from PIL import Image,ImageFont,ImageDraw

ROOT=Path(__file__).resolve().parents[2]
ASSETS=ROOT/'assets'

def icons():
    f=ImageFont.truetype(str(ROOT/'fonts/ttf/BoatyTide-Bold.ttf'),1000)
    img=Image.new('L',(1250,1250));ImageDraw.Draw(img).text((80,865),'\ue000',font=f,fill=255,anchor='ls')
    img=img.crop(img.getbbox())
    for size,padding,out in [(32,2,'favicon.png'),(180,30,'touch.png')]:
        w=size-2*padding;h=round(w*img.height/img.width)
        tile=Image.new('RGBA',(size,size),'#f8f8f2' if size>32 else (255,255,255,0))
        tile.paste('#174dec',(padding,(size-h)//2,padding+w,(size-h)//2+h),img.resize((w,h),Image.Resampling.LANCZOS))
        tile.save(ASSETS/out,optimize=True)

def badges():
    """Read the distributed license and count encoded Han characters at build time."""
    license_text = (ROOT/'OFL.txt').read_text(encoding='utf8')
    ofl_version = re.search(r'SIL OPEN FONT LICENSE Version ([0-9.]+)', license_text)[1]
    with TTFont(ROOT/'fonts/ttf/BoatyTide-Regular.ttf') as font:
        assert font['name'].getDebugName(13).strip() == license_text.strip()
        version = re.fullmatch(r'Version ([0-9]+\.[0-9]{3})', font['name'].getDebugName(5))[1]
        assert version == (ROOT/'VERSION').read_text(encoding='utf8').strip()
        count = sum(block(cp).startswith('CJK Unified Ideographs') for cp in font.getBestCmap())
    output = ROOT/'tools/site/badges'
    output.mkdir(exist_ok=True)
    for name, label, value in [('version','版本',f'v{version}'),('license','许可',f'OFL {ofl_version}'),
                               ('han','汉字',f'{count:,}')]:
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="86" height="20" role="img" aria-label="{label} {value}">
<title>{label} {value}</title>
<rect width="86" height="20" rx="3" fill="#0a1c41"/>
<path d="M33 0h50a3 3 0 0 1 3 3v14a3 3 0 0 1-3 3H33z" fill="#174dec"/>
<g fill="#fff" font-size="11" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" text-anchor="middle">
<text x="16.5" y="14">{label}</text><text x="59.5" y="14">{value}</text>
</g></svg>\n'''
        (output/(name+'.svg')).write_text(svg,encoding='utf8',newline='\n')

def plates():
    with sync_playwright() as pl:
        browser=pl.chromium.launch()
        page=browser.new_page(viewport=dict(width=1440,height=940),offline=True,device_scale_factor=1.5,reduced_motion='reduce')
        page.goto((ROOT/'index.html').as_uri())
        page.add_style_tag(content='''.opening .actions{display:none} .mast{padding-top:9.25vw}
          .mast h1{width:46vw}.mast p{width:29vw;margin-top:2.6vw}
          .lineup{margin:0;padding:0 3.25vw}.lineup a:first-child{border-top:0}.lineup a:last-child{border-bottom:0}''')
        page.evaluate('''async () => {
          await Promise.all(Array.from(document.images,i=>i.decode()));
          const rows=document.querySelectorAll('.lineup a');
          if(rows.length!==5)throw Error('Incomplete weight lineup');
          for(const row of rows){
            const sample=[...row.querySelectorAll('b,em,time')].map(el=>el.textContent).join('');
            if(sample!=='一叶舟，千里月Far at sea07:35')throw Error('Incomplete type specimen');
            const fonts=await document.fonts.load(`${row.dataset.face} 48px "Tide Lines"`,sample);
            if(fonts.length!==1 || fonts[0].weight!==row.dataset.face)throw Error(`Missing subset: ${row.dataset.face}`);
          }
          await document.fonts.ready;
          for(const font of document.fonts)if(font.status==='error')throw Error(`Failed to load ${font.family} ${font.weight}`);
        }''')
        page.locator('.opening').screenshot(path=ASSETS/'cover.png')
        page.locator('.lineup').screenshot(path=ASSETS/'weights.png')
        page.set_viewport_size(dict(width=700,height=1120))
        page.evaluate('document.fonts.ready')
        page.locator('.lineup').screenshot(path=ASSETS/'weights-small.png')
        browser.close()

if __name__=='__main__':
    icons();badges();plates()
