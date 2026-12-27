import sys,unittest,tempfile,os,shutil
from unittest.mock import Mock,patch
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'NovaDM'))
import main,engine
class Upgrade(unittest.TestCase):
 def test_tray(self):
    with tempfile.TemporaryDirectory() as d:
        m=engine.Manager(Path(d),start=False)
        for i in range(12):m.add(dict(url='https://example.org/'+str(i)))
        m.jobs[0]['status']='Tamamlandı'
        m.jobs[-1]['status']='İndiriliyor'
        commands={}
        rows=main.WindowsTray(Mock(manager=m),'').build_jobs(commands)
        self.assertEqual(len(rows),5)
        self.assertIn((m.jobs[-1]['id'],'pause'),commands.values())
        self.assertNotIn((m.jobs[0]['id'],'open'),commands.values())
 def test_picker(self):
    with patch.object(main.subprocess,'run') as run:
        run.return_value.stdout='C:/Müzik'.encode('utf-16le')
        run.return_value.returncode=0
        self.assertEqual(main.pick_path('folder','browse'),'C:/Müzik')
        self.assertEqual(Path(run.call_args.args[0][0]).name,'NovaDMPicker.exe')
        self.assertFalse(run.call_args.kwargs['shell'])
        self.assertEqual(run.call_args.kwargs['env']['NOVA_MODE'],'browse')
        run.return_value.stdout=b''
        self.assertEqual(main.pick_path('source','drop'),'')
        self.assertEqual(run.call_args.kwargs['env']['NOVA_MODE'],'drop')
        with self.assertRaises(ValueError):main.pick_path('other','browse')
 def test_initial_folder(self):
    with tempfile.TemporaryDirectory() as d, patch.object(main.subprocess,'run') as run:
        base=Path(d).resolve()/'Yeni Müzik'
        base.mkdir()
        run.return_value.returncode=0
        run.return_value.stdout=b''
        for value,expected in [(str(base),str(base)),(str(base/'missing'/'nested'),str(base)),('',''),('https://example.org','')]:
            self.assertEqual(main.pick_path('folder','browse','tr',value),'')
            self.assertEqual(run.call_args.kwargs['env']['NOVA_INITIAL_FOLDER'],expected)
        self.assertFalse((base/'missing').exists())
 def test_ui(self):
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.getenv('CHROME_BIN') or shutil.which('chromium'),args=['--no-sandbox'])
        tab=b.new_page(locale='tr-TR')
        tab.set_default_timeout(2500)
        requests=[]
        def route(r):
            name=r.request.url.split('/')[-1] or 'index.html'
            if name=='window':return r.fulfill(json={'ok':True})
            if name=='pick':requests.append(r.request.post_data_json);return r.fulfill(json={'path':'C:/Deneme'})
            if name=='state':return r.fulfill(json={'settings':{'folder':'C:/old'},'jobs':[],'tools':{},'core':{}})
            r.fulfill(path=str(root/'NovaDM'/name))
        tab.route('https://nova.test/**',route)
        tab.goto('https://nova.test/')
        tab.evaluate('showDialog("convert")')
        self.assertEqual(tab.locator('[data-pick]').count(),2)
        tab.fill('#folder-input','D:/Yeni Müzik')
        tab.locator('[data-pick="folder"]').click()
        tab.wait_for_function('document.getElementById("folder-input").value==="C:/Deneme"')
        self.assertEqual(requests[0].get('initial'),'D:/Yeni Müzik')
        for width in (1024,760,450):
            tab.set_viewport_size(dict(width=width,height=800))
            box=tab.locator('#folder-input').bounding_box()
            btn=tab.locator('[data-pick="folder"]').bounding_box()
            self.assertGreater(btn['x'],box['x']+box['width'])
            self.assertLess(abs(btn['y']-box['y']),2)
            self.assertLessEqual(btn['x']+btn['width'],width)
        tab.eval_on_selector('#source',"""n=>{let d=new DataTransfer();d.setData('text/plain','C:\\\\video.mp4');n.dispatchEvent(new DragEvent('drop',{dataTransfer:d,bubbles:true,cancelable:true}))}""")
        self.assertEqual(tab.locator('#source').input_value(),r'C:\video.mp4')
        b.close()
 def test_session(self):
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.getenv('CHROME_BIN') or shutil.which('chromium'),args=['--no-sandbox'])
        t=b.new_page()
        t.set_default_timeout(4000)
        seen=[];logs=[]
        t.on('console',lambda msg:logs.append(msg.text))
        def route(r):
            if r.request.is_navigation_request():return r.fulfill(body='demo',content_type='text/html')
            seen.append(r.request.all_headers())
            return r.fulfill(body=b'abc',content_type='audio/mpeg')
        t.route('**/*',route)
        t.goto('https://example.org/private?key=hidden')
        t.context.add_cookies([dict(name='demo',value='synthetic',url='https://example.org',httpOnly=True,secure=True)])
        t.add_script_tag(path=str(root/'extensions/src/common.js'))
        for u,consent in [('https://other.test/song.mp3',True),('/song.mp3',False)]:
            self.assertFalse(t.evaluate('([url,c])=>Nova.sessionFile(url,c)',[u,consent]))
        self.assertEqual(seen,[])
        with t.expect_download() as event:self.assertTrue(t.evaluate('Nova.sessionFile("/song.mp3",true)'))
        self.assertEqual(event.value.path().read_bytes(),b'abc')
        for path,expected in [("/şarkı.mp3","şarkı.mp3"),("/iki%20kelime.mp3","iki kelime.mp3"),("/A%26B%20(Özel)%20%2B%201.mp3","A&B (Özel) + 1.mp3"),("/a%3Fb%3Ac.mp3","a_b_c.mp3")]:
            with t.expect_download() as sample:self.assertTrue(t.evaluate("url=>Nova.sessionFile(url,true)",path))
            self.assertEqual(sample.value.suggested_filename,expected)
        self.assertEqual(seen[0]['cookie'],'demo=synthetic')
        self.assertEqual(seen[0]['referer'],'https://example.org/')
        self.assertNotIn('synthetic',repr(logs))
        self.assertNotIn('synthetic',repr(t.context.storage_state()['origins']))
        self.assertFalse(t.evaluate('Nova.sessionFile("http://example.org/song.mp3",true)'))
        self.assertEqual(t.evaluate('localStorage.length+sessionStorage.length'),0)
        b.close()
 def test_session_popup(self):
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.getenv('CHROME_BIN') or shutil.which('chromium'),args=['--no-sandbox'])
        t=b.new_page(locale='tr-TR')
        t.set_default_timeout(4000)
        t.add_init_script("""window.calls=[];
          Object.assign(window.chrome|| (window.browser={}),{runtime:{sendMessage(req,cb){cb({ok:true,media_ready:true})}},
          tabs:{query(o,cb){cb([{id:1,url:'https://example.org/page'}])},
          sendMessage(i,m,cb){if(m.type==='session-file')calls.push(m);
          cb({ok:true,direct:'https://example.org/song.mp3'})}}});""")
        t.goto((root/'extensions/src/popup.html').as_uri())
        t.locator('#session-box').wait_for()
        self.assertTrue(t.locator('#session-save').is_disabled())
        t.locator('#session-allow').check()
        t.locator('#session-save').click()
        self.assertEqual(t.evaluate('calls'),[dict(type='session-file',consent=True,url='https://example.org/song.mp3')])
        self.assertFalse(t.locator('#session-allow').is_checked())
        self.assertTrue(t.locator('#session-save').is_disabled())
        b.close()
if __name__=='__main__':unittest.main()
