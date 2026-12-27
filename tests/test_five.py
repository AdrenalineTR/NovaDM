import unittest,tempfile,sys,threading,subprocess,json,io,hashlib,os,re,urllib.request
from pathlib import Path
from unittest.mock import patch
SRC=Path(__file__).resolve().parents[1]/'NovaDM'
sys.path.insert(0,str(SRC))
import main,engine,updater
class Five(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.m=engine.Manager(self.root,start=False)
        self.m.settings.update(folder=str(self.root),auto_core=False,auto_update=False)
    def test_progress(self):
        src=self.root/'test.mkv'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=640x360:r=25','-t','4','-c:v','ffv1',str(src)],check=True)
        self.m.add(dict(kind='convert',source=str(src),ext='mp4',quality='720'))
        job=self.m.jobs[0]; percentages=[]
        old=self.m.update
        def update(j,**kw):
            if 'progress' in kw: percentages.append(kw['progress'])
            old(j,**kw)
        self.m.update=update
        self.m.run(job,threading.Event())
        self.assertEqual(job['status'],'Tamamlandı',job['message'])
        self.assertTrue(any(0<x<99.9 for x in percentages),percentages)
        self.assertEqual(percentages,sorted(percentages))
        self.assertEqual(percentages.count(100),1)
    def test_media_progress(self):
        src=self.root/'source.mkv'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=640x360:r=25','-t','4','-c:v','ffv1',str(src)],check=True)
        j=dict(mode='video',audio_format='mp3',quality='240')
        with patch.object(self.m,'update',wraps=self.m.update) as update:
            self.m.prepare_media_output(src,j,threading.Event(),self.root/'final')
        self.assertTrue(any(0<c.kwargs.get('progress',0)<100 for c in update.call_args_list))
    def test_rows(self):
        subprocess.run(['node',str(Path(__file__).with_name('rows.cjs')),str(SRC)],check=True)
    def test_url(self):
        server,url=main.make_server(self.m)
        self.addCleanup(server.server_close)
        self.assertEqual(url,f'http://127.0.0.1:{server.server_port}/')
        self.assertNotIn('location.pathname.slice',(SRC/'app.js').read_text())
    def test_launch_ticket(self):
        server,url=main.make_server(self.m)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        with urllib.request.urlopen(url) as r:self.assertNotIn(server.ui_token.encode(),r.read())
        with urllib.request.urlopen(server.bootstrap()) as f:
            nonce=re.search(b'value="([a-zA-Z0-9_-]+)"',f.read())[1]
        with urllib.request.urlopen(url,data=b'ticket='+nonce) as r:
            self.assertIn(server.ui_token.encode(),r.read())
        with self.assertRaises(urllib.error.HTTPError) as err:urllib.request.urlopen(url,data=b'ticket='+nonce)
        self.assertEqual(err.exception.code,403)
        with self.assertRaises(urllib.error.HTTPError):
            urllib.request.urlopen(urllib.request.Request(url+'api/state',headers={'X-Nova-Control':server.control}))
    def test_ffmpeg(self):
        with patch.object(engine,'WINDOWS',True),patch.object(self.m,'transfer',side_effect=RuntimeError('stop')) as t:
            self.m.tool_job('ffmpeg')
        self.assertIn('/8.1.1/',t.call_args.args[0])
        self.assertNotIn('master-latest',(SRC/'engine.py').read_text())
    def test_unsigned(self):
        data=b'MZunsigned'; name='NovaDM-Setup-0.4.15-x64.exe'
        item=dict(name=name,browser_download_url=f'https://github.com/{engine.REPO}/releases/download/v0.4.15/{name}',digest='sha256:'+hashlib.sha256(data).hexdigest())
        c=self.m.core
        with patch.object(updater,'installed',return_value=True),patch.object(updater,'request',side_effect=[io.BytesIO(json.dumps(dict(tag_name='v0.4.15',assets=[item])).encode()),io.BytesIO(data)]):
            c.lock.acquire();c.check()
        self.assertIsNone(c.ready)
        self.assertFalse((self.root/'NovaDM-update.exe').exists())
if __name__=='__main__':unittest.main()
