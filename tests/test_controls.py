import os,sys,unittest,tempfile,threading,shutil
from pathlib import Path
from unittest.mock import patch,Mock
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'NovaDM'))
import main,engine
from playwright.sync_api import sync_playwright,expect
EXT=ROOT/'extensions/src'
class Controls(unittest.TestCase):
 def test_tray(self):
    with tempfile.TemporaryDirectory() as d:
        m=engine.Manager(Path(d),start=False)
        m.settings.update(folder=d,language="tr")
        tray=main.WindowsTray(Mock(manager=m),'')
        first=m.add(dict(url='https://example.org/one'))['id']
        second=m.add(dict(url='https://example.org/two'))['id']
        def choose(action):
            cmds={};tray.build_jobs(cmds)
            idx=next(i for i,x in cmds.items() if x==(first,action))
            tray.command(idx,cmds)
        choose('pause')
        self.assertEqual(m.jobs[1]['status'],'Duraklatıldı')
        self.assertEqual(m.jobs[0]['status'],'Kuyrukta')
        choose('resume')
        self.assertEqual(m.jobs[1]['status'],'Kuyrukta')
        with patch.object(engine,'open_folder') as folder:
            choose('open');folder.assert_called_once_with(Path(d))

 def ui(self,popup):
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROME_BIN') or shutil.which('chromium'),args=['--no-sandbox','--disable-gpu'])
        p=browser.new_page(locale='tr-TR')
        p.set_default_timeout(3500)
        p.add_init_script("""const orig=Element.prototype.attachShadow;
        Element.prototype.attachShadow=function(){return orig.call(this,{mode:'open'})};
        window.fakeJob={ok:true,id:'abc',name:'demo',progress:28,status:'İndiriliyor'};
        window.ops=[];
        Object.assign(window.chrome|| (window.browser={}),{runtime:{onMessage:{addListener(){}},sendMessage(req,cb){
          if(req.type==='job-action'){ops.push(req.action);
            if(req.action==='pause')fakeJob.status='Duraklatıldı';
            if(req.action==='resume')fakeJob.status='İndiriliyor'}
          cb({...fakeJob,job:{...fakeJob},overlay:true,media_ready:true})
        }},tabs:{query(o,cb){cb([{id:1,url:'https://example.org/video'}])},sendMessage(i,m,cb){cb({})}}});""")
        if popup:p.goto((EXT/'popup.html').as_uri())
        else:
            p.route('https://www.youtube.com/**',lambda r:r.fulfill(content_type='text/html',body='<video src="blob:local" width="780" height="420"></video>'))
            p.goto('https://www.youtube.com/watch?v=test')
            for js in ['lang','common','content']:p.add_script_tag(path=str(EXT/(js+'.js')))
            p.locator('.tab').click()
        pct=p.locator('#job-percent' if popup else '.state')
        expect(pct).to_contain_text('28%',timeout=3000)
        p.evaluate("fakeJob.status='Duraklatıldı'");p.wait_for_timeout(1900)
        p.evaluate("fakeJob.status='İndiriliyor';fakeJob.progress=62")
        expect(pct).to_contain_text('62%',timeout=3000)
        for a in ['pause','resume','open']:
            p.locator('[data-control='+a+']').click()
        self.assertEqual(p.evaluate("ops"),['pause','resume','open'])
        p.evaluate("fakeJob.status='Tamamlandı';fakeJob.progress=100")
        expect(pct).to_contain_text('100%',timeout=3000)
        expect(p.locator('[data-control=open]')).to_be_visible()
        expect(p.locator('[data-control=pause]')).to_be_hidden()
        browser.close()
 def test_overlay(self): self.ui(False)
 def test_popup(self): self.ui(True)
if __name__=='__main__':unittest.main()
