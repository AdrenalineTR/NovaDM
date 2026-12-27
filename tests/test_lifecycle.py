"""Real sub-process / browser tests. The Playwright tests need Chromium."""
import json, os, sys, subprocess, tempfile, time, shutil, unittest, urllib.request
from pathlib import Path
from unittest.mock import patch
SRC=Path(os.getenv('NOVADM_SRC',Path(__file__).resolve().parents[1]/'NovaDM'))
sys.path.insert(0,str(SRC))
import native_bridge
try: from playwright.sync_api import sync_playwright
except ImportError: sync_playwright=None

class Lifecycle(unittest.TestCase):
    def launch(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        (self.root/'settings.json').write_text('{"auto_update":false,"auto_core":false}')
        self.proc=subprocess.Popen([sys.executable,str(SRC/'main.py'),'--no-browser','--port','0','--data',str(self.root)],stdout=subprocess.PIPE,text=True)
        self.addCleanup(self.cleanup)
        self.url=self.proc.stdout.readline().strip()
        self.start_page=self.proc.stdout.readline().strip()
        self.assertTrue(self.url.startswith('http://127.0.0.1:'))
    def cleanup(self):
        if self.proc.poll() is None:self.proc.terminate()
        self.proc.wait(5);self.proc.stdout.close()
    def wait_exit(self):
        try:code=self.proc.wait(7)
        except subprocess.TimeoutExpired:self.fail("NovaDM still running")
        self.assertEqual(code,0)
        self.assertFalse((self.root/'instance.json').exists())
    @unittest.skipUnless(sync_playwright and (os.getenv('CHROME_BIN') or shutil.which('chromium')),'needs Chromium')
    def test_last_window(self):
        self.launch()
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=(os.getenv('CHROME_BIN') or shutil.which('chromium')),args=['--no-sandbox','--disable-gpu'])
            ctx=b.new_context()
            def window():
                p=ctx.new_page();p.goto(self.start_page);p.locator('#version').filter(has_text='0.4.').wait_for(state='attached',timeout=6000)
                return p
            p=window();p.reload();p.locator('#version').filter(has_text='0.4.').wait_for(state='attached',timeout=6000)
            self.assertEqual(p.url,self.url)
            self.assertEqual(json.loads((self.root/'instance.json').read_text()),{'url':self.url})
            with ctx.expect_page() as child:p.evaluate("window.open('/', '_blank')")
            q=child.value;q.locator('#version').filter(has_text='0.4.').wait_for(state='attached',timeout=6000);p.close()
            time.sleep(3.5);self.assertIsNone(self.proc.poll())
            q.close();self.wait_exit()
            b.close()
    @unittest.skipUnless(sync_playwright and (os.getenv('CHROME_BIN') or shutil.which('chromium')),'needs Chromium')
    def test_browser_shutdown(self):
        self.launch()
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=(os.getenv('CHROME_BIN') or shutil.which('chromium')),args=['--no-sandbox','--disable-gpu'])
            p=b.new_page();p.goto(self.start_page);p.wait_for_timeout(600);b.close()
        self.wait_exit()
    def test_maintenance_shutdown(self):
        self.launch()
        self.assertTrue(native_bridge.request_exit(self.root))
        self.wait_exit()
    def test_busy_exit(self):
        from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
        import threading
        began=threading.Event();release=threading.Event()
        class Slow(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_GET(self):
                self.send_response(200);self.send_header("Content-Length","1000000");self.end_headers()
                if not self.headers.get("Range"):
                    self.wfile.write(b"x"*131072);began.set();release.wait(18)
        origin=ThreadingHTTPServer(("127.0.0.1",0),Slow)
        threading.Thread(target=origin.serve_forever,daemon=True).start()
        self.addCleanup(origin.server_close);self.addCleanup(origin.shutdown);self.addCleanup(release.set)
        self.launch()
        import re
        base=self.url.rstrip('/')
        with urllib.request.urlopen(self.start_page) as f:nonce=re.search(b'value="([a-zA-Z0-9_-]+)"',f.read())[1]
        with urllib.request.urlopen(self.url,data=b'ticket='+nonce) as f:key=re.search(b'nova-session" content="([a-zA-Z0-9_-]+)"',f.read())[1].decode()
        payload=dict(url=f'http://127.0.0.1:{origin.server_port}/video',folder=str(self.root))
        req=urllib.request.Request(base+'/api/add',data=json.dumps(payload).encode(),headers={'X-Nova-Token':key,'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=3) as r:self.assertEqual(r.status,200)
        self.assertTrue(began.wait(4))
        self.assertTrue(native_bridge.request_exit(self.root));self.wait_exit()
        jobs=json.loads((self.root/'jobs.json').read_text())
        self.assertEqual(jobs[0]['status'],'Duraklatıldı')
    def test_upgrade_from_stock_044(self):
        with tempfile.TemporaryDirectory() as d,patch.object(urllib.request,'build_opener') as op:
            root=Path(d)
            key='x'*43
            (root/'instance.json').write_text(json.dumps({'url':'http://127.0.0.1:17839/'+key}))
            op.return_value.open.return_value.__enter__.return_value.read.return_value=b'{"ok":true}'
            self.assertTrue(native_bridge.request_exit(root))
            req=op.return_value.open.call_args.args[0]
            self.assertEqual(req.full_url,'http://127.0.0.1:17839/api/quit')
            self.assertEqual(req.get_header('X-nova-token'),key)
            self.assertFalse(native_bridge.request_control(root,"open"))
    def test_scope(self):
        with tempfile.TemporaryDirectory() as d,patch.object(native_bridge,'data_root',return_value=Path(d)/'NovaDM'),patch.object(native_bridge,'request_exit',return_value=True) as quit_app,patch.object(native_bridge,'installed_processes',side_effect=[{'novadm.exe'},set()]):
            self.assertFalse(native_bridge.stop_install(Path(d)/'Portable'))
            quit_app.assert_not_called()
            self.assertTrue(native_bridge.stop_install(Path(d)/'Programs'/'NovaDM'))
            quit_app.assert_called_once()
    def test_no_external_request(self):
        with tempfile.TemporaryDirectory() as d,patch.object(urllib.request,'build_opener') as op:
            root=Path(d)
            (root/'instance.json').write_text(json.dumps({'url':'http://example.org:1234/'+'x'*43}))
            self.assertFalse(native_bridge.request_exit(root))
            op.assert_not_called()
    def test_setup_and_uninstall(self):
        script=(SRC.parent/'installer/setup.nsi').read_text()
        self.assertEqual(script.count('--stop-install'),2)
        un=script.split('Section "Uninstall"')[1]
        self.assertLess(un.index('--stop-install'),un.index('delete.nsh'))
        self.assertIn('Abort',un[:un.index('delete.nsh')])
if __name__=='__main__':unittest.main(verbosity=2)
