"""Browser integration: actual local image upload, flattened PNG pixels and responsive controls."""
from argparse import ArgumentParser
from base64 import b64decode,b64encode
from binascii import crc32
import os
from pathlib import Path
import struct
import subprocess
from urllib.parse import urlparse
import zlib
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
PARSER=ArgumentParser();PARSER.add_argument('--screenshots',action='store_true');ARGS=PARSER.parse_args()
COLOR=[205,70,25,255]
COVER=[17,21,28,255]
MARKER=b'FRAMEPROOF-TEST-METADATA'

def chunk(name,data):return struct.pack('>I',len(data))+name+data+struct.pack('>I',crc32(name+data))
def source_png(w=128,h=96):
    rows=b''.join(b'\x00'+bytes(COLOR)*w for _ in range(h))
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))+chunk(b'tEXt',b'Comment\x00'+MARKER)+chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b'')
def fixture(page,fmt,w,h):
    data=page.evaluate("""([fmt,w,h])=>{
     const c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d');x.fillStyle='#336ba2';x.fillRect(0,0,w,h);return c.toDataURL('image/'+fmt,.95);
    }""",[fmt,w,h])
    return b64decode(data.split(',',1)[1])
def marks(page,n):expect(page.locator('#marks-count')).to_have_text(str(n))
def covers(page,n):expect(page.locator('#cover-count')).to_have_text(f'{n} cover(s)')
def download(page):
    with page.expect_download() as e:page.locator('#export').click()
    d=e.value
    assert d.failure() is None and d.suggested_filename=='frameproof-edit.png'
    return d.path().read_bytes()
def decoded_pixels(page,data,points):
    return page.evaluate("""([payload,points])=>createImageBitmap(new Blob([Uint8Array.from(atob(payload),c=>c.charCodeAt(0))],{type:'image/png'})).then(img=>{
      const c=document.createElement('canvas');c.width=img.width;c.height=img.height;const x=c.getContext('2d');x.drawImage(img,0,0);img.close();
      return points.map(([a,b])=>Array.from(x.getImageData(a,b,1,1).data));
    })""",[b64encode(data).decode(),points])
def check_all_cover_pixels(page,data):
    return page.evaluate("""payload=>createImageBitmap(new Blob([Uint8Array.from(atob(payload),c=>c.charCodeAt(0))],{type:'image/png'})).then(img=>{
      const c=document.createElement('canvas');c.width=img.width;c.height=img.height;const x=c.getContext('2d');x.drawImage(img,0,0);img.close();
      const p=x.getImageData(20,15,40,25).data,arrow=x.getImageData(4,24,11,7).data;
      return [...p].every((v,i)=>v===[17,21,28,255][i%4]) && [...arrow].some((v,i)=>i%4===0&&v===101&&arrow[i+1]===170&&arrow[i+2]===244);
    })""",b64encode(data).decode())
def choose_tool(page,tool):page.locator(f'[data-tool="{tool}"]').click()
def image_point(page,x,y):
    box=page.locator('#image-box').bounding_box();dims=page.locator('#source').evaluate('(c)=>[c.width,c.height]')
    return box['x']+box['width']*x/dims[0],box['y']+box['height']*y/dims[1]
def drag(page,start,end):
    a=image_point(page,*start);b=image_point(page,*end)
    page.mouse.move(*a);page.mouse.down();page.mouse.move(*b,steps=6);page.mouse.up()
def click_at(page,x,y):
    page.mouse.click(*image_point(page,x,y))
def monitor(page,url):
    errors=[];web=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('console',lambda msg:errors.append(msg.text) if msg.type=='error' else None)
    def request(req):
      p=urlparse(req.url)
      if p.scheme in ('http','https'):
        web.append(req.url);assert p.netloc==urlparse(url).netloc and req.method in ('GET','HEAD')
    page.on('request',request)
    return errors,web
def desktop(browser,url):
    ctx=browser.new_context(viewport={'width':1440,'height':1000},locale='en-US',accept_downloads=True)
    page=ctx.new_page();errors,web=monitor(page,url);page.goto(url);marks(page,4);covers(page,1)
    expect(page.locator('#source-name')).to_have_text('Release-desk.demo.png')
    if ARGS.screenshots:
        page.screenshot(path=ROOT/'docs/desktop.png',full_page=True,animations='disabled')
        demo=download(page);(ROOT/'docs/export.png').write_bytes(demo)
        assert decoded_pixels(page,demo,[[670,245]])==[COVER]
    img=source_png()
    with page.expect_file_chooser() as picker:page.get_by_role('button',name='Open image').click()
    picker.value.set_files({'name':'test-source.png','mimeType':'image/png','buffer':img})
    expect(page.locator('#source-name')).to_have_text('test-source.png');marks(page,0)
    expect(page.locator('#source-size')).to_contain_text('128 × 96')
    for key,value in {'x':20,'y':15,'width':40,'height':25}.items():page.locator(f'#cover-form input[name="{key}"]').fill(str(value))
    page.get_by_role('button',name='Add cover',exact=True).click();marks(page,1);covers(page,1)
    raw=download(page)
    assert raw[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',raw[16:24])==(128,96) and MARKER not in raw
    assert decoded_pixels(page,raw,[[20,15],[59,39],[19,15],[60,15],[20,14],[20,40]])==[COVER,COVER,COLOR,COLOR,COLOR,COLOR]
    page.locator('#cover-form input[name="x"]').fill('127')
    page.get_by_role('button',name='Add cover',exact=True).click()
    expect(page.locator('#cover-note')).to_contain_text('inside the image');marks(page,1)
    choose_tool(page,'arrow');drag(page,(5,27),(104,27));marks(page,2)
    choose_tool(page,'label');page.locator('#label-text').fill('LITERAL <x>')
    click_at(page,27,19);marks(page,3)
    assert page.locator('#mark-list x').count()==0
    choose_tool(page,'rect');drag(page,(75,50),(110,75));marks(page,4)
    # Precise keyboard placement; a draft cannot be exported.
    choose_tool(page,'cover');page.locator('#viewport').focus();page.keyboard.press('Home');page.keyboard.press('ArrowRight');page.keyboard.press('ArrowDown');page.keyboard.press('Enter')
    assert page.locator('#export').is_disabled()
    page.keyboard.press('Shift+ArrowRight');page.keyboard.press('Shift+ArrowDown');page.keyboard.press('Enter')
    marks(page,5);covers(page,2)
    page.keyboard.press('Control+z');marks(page,4)
    page.get_by_role('button',name='Redo',exact=True).click();marks(page,5)
    raw=download(page);assert MARKER not in raw
    assert check_all_cover_pixels(page,raw), 'later annotations must never replace covered pixels'
    assert decoded_pixels(page,raw,[[0,95],[127,95],[1,1],[10,10],[11,10]])==[COLOR,COLOR,COVER,COVER,COLOR]
    # Zoom and pan work without moving the true pixel rectangles.
    for _ in range(3):page.get_by_role('button',name='Zoom in').click()
    choose_tool(page,'pan')
    viewport=page.locator('#viewport').bounding_box()
    page.mouse.move(viewport['x']+viewport['width']/2,viewport['y']+viewport['height']/2)
    page.mouse.down();page.mouse.move(viewport['x']+viewport['width']/2-35,viewport['y']+viewport['height']/2-40,steps=4);page.mouse.up()
    page.get_by_role('button',name='Fit image').click()
    raw=download(page);assert check_all_cover_pixels(page,raw)
    # Rejected input leaves source and every mark in place.
    page.locator('#file').set_input_files({'name':'fake.png','mimeType':'image/png','buffer':b'not an image file'})
    expect(page.locator('#import-note')).to_contain_text('Choose a static')
    marks(page,5);expect(page.locator('#source-name')).to_have_text('test-source.png')
    # Offline shell is explicit, and the cache contains only this app's static resources.
    assert page.evaluate('caches.keys()')==[]
    page.get_by_role('button',name='Save offline').click()
    expect(page.get_by_role('button',name='Available offline')).to_be_disabled()
    page.wait_for_function('() => Boolean(navigator.serviceWorker.controller)')
    cached=page.evaluate("""async()=>{
      const scope=(await navigator.serviceWorker.getRegistration()).scope;
      const name=(await caches.keys()).find(n=>n.startsWith('frameproof / '+scope));
      return (await (await caches.open(name)).keys()).map(q=>q.url.slice(scope.length));
    }""")
    assert set(cached)=={'index.html','style.css','app.mjs','core.mjs','preflight.mjs','renderer.mjs','demo.mjs','i18n.mjs','manifest.webmanifest','assets/icon.svg','assets/install-192.png','assets/install-512.png'}
    ctx.set_offline(True)
    page.on('dialog',lambda dialog:dialog.accept())
    for fmt,w,h,ext in [('jpeg',37,29,'jpg'),('webp',42,30,'webp')]:
        name='other.'+ext
        page.locator('#file').set_input_files({'name':name,'mimeType':'image/'+fmt,'buffer':fixture(page,fmt,w,h)})
        expect(page.locator('#source-name')).to_have_text(name);expect(page.locator('#source-size')).to_contain_text(f'{w} × {h}')
        marks(page,0)
    page.reload();marks(page,4);expect(page.locator('#source-name')).to_have_text('Release-desk.demo.png')
    assert not errors,errors
    assert not any('test-source' in u for u in web)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    ctx.close()
    print('PASS desktop: real PNG/JPEG/WebP, exact opaque cover pixels, original metadata omitted, pointer + keyboard tools, undo/redo, overlap, zoom/pan, invalid import retention, offline import/reload')

def assert_width(page,w):
    measured=page.evaluate("""()=>{
      const root=document.documentElement;
      return {client:root.clientWidth,scroll:root.scrollWidth,openRight:document.querySelector('#open').getBoundingClientRect().right};
    }""")
    assert measured['client']==w and measured['scroll']<=w and measured['openRight']<=w+0.1,measured
    return measured

def mobile(browser,url):
    ctx=browser.new_context(viewport={'width':390,'height':844},locale='ru-RU',is_mobile=True,has_touch=True,device_scale_factor=1,accept_downloads=True,reduced_motion='reduce')
    page=ctx.new_page();errors,_=monitor(page,url);page.goto(url);marks(page,4)
    expect(page.locator('html')).to_have_attribute('lang','ru')
    if ARGS.screenshots:page.screenshot(path=ROOT/'docs/mobile.png',full_page=True,animations='disabled')
    for w in [320,360,390]:
        page.set_viewport_size({'width':w,'height':844})
        assert_width(page,w)
    page.get_by_role('button',name='Текст',exact=True).tap()
    page.locator('#label-text').fill('Метка')
    # Actual touch placement on the original synthetic demo.
    px,py=image_point(page,300,160);page.touchscreen.tap(px,py)
    marks(page,5)
    page.get_by_role('button',name='Переключить на английский').tap()
    expect(page.locator('html')).to_have_attribute('lang','en')
    expect(page.locator('#label-text')).to_have_value('Метка')
    marks(page,5)
    page.set_viewport_size({'width':320,'height':844})
    en=assert_width(page,320)
    if ARGS.screenshots:page.screenshot(path=ROOT/'docs/mobile-320-en.png',full_page=True,animations='disabled')
    page.get_by_role('button',name='Switch to Russian').tap()
    expect(page.locator('html')).to_have_attribute('lang','ru')
    ru=assert_width(page,320)
    if ARGS.screenshots:page.screenshot(path=ROOT/'docs/mobile-320-ru.png',full_page=True,animations='disabled')
    page.get_by_role('button',name='Переключить на английский').tap()
    assert_width(page,320)
    marks(page,5)
    page.reload();marks(page,4);expect(page.locator('html')).to_have_attribute('lang','en')
    page.get_by_role('button',name='Switch to Russian').tap();expect(page.get_by_role('heading',name='Публикуй только нужное.')).to_be_visible()
    assert_width(page,320)
    assert not errors,errors
    ctx.close()
    # Independent first-load EN at 320px, followed by EN→RU in the same context.
    ctx=browser.new_context(viewport={'width':320,'height':844},locale='en-US',is_mobile=True,has_touch=True,device_scale_factor=1)
    p=ctx.new_page();p.goto(url);marks(p,4);expect(p.locator('html')).to_have_attribute('lang','en')
    direct_en=assert_width(p,320)
    p.get_by_role('button',name='Switch to Russian').tap();expect(p.locator('html')).to_have_attribute('lang','ru')
    direct_ru=assert_width(p,320)
    ctx.close()
    print('PASS mobile: 320/360/390 exact client widths, touch label, RU/EN preference; at 320px EN→RU toggles='+str([en,ru,direct_en,direct_ru]))
def main():
    with subprocess.Popen(['node','server.mjs'],cwd=ROOT,env={**os.environ,'PORT':'0','BASE_PATH':'/apps/frameproof/'},stdout=subprocess.PIPE,text=True) as server:
        try:
            url=server.stdout.readline().strip().split(' · ',1)[1]
            with sync_playwright() as pw:
                options={'executable_path':os.environ['CHROMIUM']} if os.getenv('CHROMIUM') else {}
                browser=pw.chromium.launch(**options);desktop(browser,url);mobile(browser,url);browser.close()
        finally:server.terminate()
if __name__=='__main__':main()
