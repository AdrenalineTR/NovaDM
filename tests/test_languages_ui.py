from pathlib import Path
import json,sys,os,xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright
from PIL import Image
from io import BytesIO
def run():
 codes=['tr','en','de','fr','es','it','ru']
 rows=[r.split('|') for r in Path('locales/ui.txt').read_text().splitlines()]
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ.get('CHROME_BIN','/tmp/chromium'),args=['--no-sandbox','--disable-gpu'])
  sheet=Image.new('RGB',(1120,7*166),'#101924')
  for i,code in enumerate(codes):
   T={r[0]:r[i] for r in rows}
   ctx=b.new_context(locale=code,viewport={'width':1024,'height':820})
   p=ctx.new_page();errors=[]
   p.set_default_timeout(3500)
   p.on('pageerror',lambda err:errors.append(str(err)))
   state=dict(jobs=[],settings=dict(folder='D:/Files',parallel=3,queue=2,speed=0,language='auto'),version='0.4.15',tools={'yt-dlp':True,'ffmpeg':True,'deno':True,'status':'Medya araçları hazır.'},core=dict(status='NovaDM güncel.',ready=False),systemLanguage=code)
   def intercept(r):
    f=r.request.url.split('/')[-1]
    if f in ('index.html','app.js','lang.js','style.css','logo.png'):return r.fulfill(path='NovaDM/'+f)
    if f=='state':return r.fulfill(json=state)
    if f=='settings':state['settings'].update(r.request.post_data_json)
    r.fulfill(json={'ok':True,'code':'test'})
   p.route('https://nova.test/**',intercept)
   p.goto('https://nova.test/index.html')
   p.wait_for_function('document.getElementById("version").textContent.includes("0.4.15")')
   assert p.locator('#heading').inner_text()==T['Tüm indirmeler'],code
   for dlg in ['tools','browser','media','convert','file','settings']:
    p.locator('[data-dialog='+dlg+']').first.click()
    p.wait_for_selector('dialog[open]')
    if dlg=='file':assert p.evaluate('document.activeElement.id')=='url',code
    if dlg in ('convert','media','file','settings'):
     rect=p.locator('#folder-input').bounding_box()
     btn=p.locator('[data-pick="folder"]').bounding_box()
     assert btn['x']>=rect['x']+rect['width'] and abs(btn['y']-rect['y'])<2
     assert p.locator('[data-pick="folder"]').inner_text()==T['Gözat']
    if dlg=='convert':
     for fmt in ['mp4','mkv','webm','mov','avi']:
      p.select_option('#ext',fmt)
      assert p.locator('#quality option').first.inner_text()==T['Kaynak çözünürlüğünü koru']
      for q in ['1440','2160']:assert p.select_option('#quality',q)==[q]
     p.select_option('#ext','mp3')
     assert not p.locator('#quality').count()
    if dlg=='media':
     p.select_option('#mode','video')
     for q in ['1440','2160']:assert p.select_option('#quality',q)==[q]
     p.select_option('#mode','audio');assert p.locator('#audio-format').input_value()=='original'
    if dlg=='tools':
     assert p.locator('#core-check').inner_text()==T['Kontrol et']
     assert p.locator('#core-install').inner_text()==T['Kur']
     assert p.locator('[data-tool="ffmpeg"]').inner_text()==T['Kur / yenile']
    if dlg=='settings':
     assert p.locator('label[for=language]').inner_text()==T['Dil']
     assert p.locator('#submit').inner_text()==T['Kaydet']
     assert p.locator('#language option').count()==8
     p.select_option('#language','tr' if code!='tr' else 'de');p.click('#submit')
     p.wait_for_function('document.documentElement.lang!=='+json.dumps(code))
    else:p.click('#close')
   assert not errors,errors
   p.reload()
   p.wait_for_function('document.documentElement.lang==='+json.dumps(state['settings']['language'])+' && document.getElementById("version").textContent.includes("0.4.15")')
   p.add_init_script("window.chrome=window.chrome||{};window.chrome.tabs={query:(q,cb)=>cb([])};window.chrome.runtime={sendMessage:(q,cb)=>cb({ok:false})}")
   p.goto(Path('extensions/chromium/popup.html').resolve().as_uri())
   assert p.locator('#auto-connect').text_content()==T['Uygulamayı aç ve bağlan'],code
   assert p.locator('#connect').text_content()==T['Kodla bağlan']
   assert not errors,errors
   p.goto(Path(os.getenv('GUIDES','manuals'),code,'index.html').resolve().as_uri())
   assert p.locator('img').count()==5 and p.evaluate('Array.from(document.images).every(x=>x.complete&&x.naturalWidth>0)')
   for j,k in enumerate(['setup','tools','chrome','pair','update']):
    f=Path(os.getenv('GUIDES','manuals'),code,k+'.svg');svg=f.read_text()
    ET.fromstring(svg)
    overflow=p.locator('img').nth(j).evaluate("""async img=>{const r=await img.decode();return img.naturalWidth<img.clientWidth-1}""")
    assert not overflow
    for label in {'tools':['Modüller','Medya araçları hazır.'],'pair':['Uygulamayı aç ve bağlan','Kodla bağlan'],'update':['Kontrol et','Kur']}.get(k,[]):assert T[label] in svg,(code,k,label)
    if k=='chrome':assert r'%LOCALAPPDATA%\Programs\NovaDM\Uzantilar' in svg
    if k=='setup':assert 'NovaDM-Setup-0.4.15-x64.exe' in svg
    im=Image.open(BytesIO(p.locator('img').nth(j).screenshot()))
    im.thumbnail((240,150));sheet.paste(im,([0,210,420,670,900][j],i*166))
   ctx.close();print(code,'passed',flush=True)
  sheet.save('/tmp/nd/manuals.png');b.close()
if __name__=='__main__':run()
