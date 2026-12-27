"""Prepare app icons and render the README plates from the actual website."""
from pathlib import Path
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

def plates():
    with sync_playwright() as pl:
        browser=pl.chromium.launch()
        page=browser.new_page(viewport=dict(width=1440,height=940),offline=True,device_scale_factor=1.5,reduced_motion='reduce')
        page.goto((ROOT/'index.html').as_uri())
        page.add_style_tag(content='''.opening .actions{display:none} .mast{padding-top:9.25vw}
          .mast h1{width:46vw}.mast p{width:29vw;margin-top:2.6vw}
          .lineup{margin:0;width:100%}.lineup a:first-child{border-top:0}.lineup a:last-child{border-bottom:0}
          .lineup a{padding:1.65vw 3.3vw;grid-template-columns:7% 19% 48% 26%}
          .lineup a span{font-size:1.54vw}.lineup b{font-size:4.76vw}.lineup em{font-size:3.8vw}''')
        page.evaluate('document.fonts.ready');page.evaluate('Promise.all(Array.from(document.images,i=>i.decode()))')
        page.locator('.opening').screenshot(path=ASSETS/'cover.png')
        page.locator('.lineup').screenshot(path=ASSETS/'weights.png')
        browser.close()

if __name__=='__main__':
    icons();plates()
