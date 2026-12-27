"""Run against an unpacked build with NOVADM_SRC, otherwise against the workspace."""
import os,sys,time,threading,tempfile,unittest,subprocess,json,shutil
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch,MagicMock
SRC=Path(os.environ.get('NOVADM_SRC',Path(__file__).resolve().parents[1]/'NovaDM'))
sys.path.insert(0,str(SRC))
import engine as e
DATA=bytes(range(256))*12288
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        r=self.headers.get("Range","")
        self.server.trace.append((r,self.headers.get('If-Range')))
        data=DATA
        if self.path=="/retry" and len(self.server.trace)==1:
            self.send_error(503);return
        if r and self.path!="/plain":
            a,b=r[6:].split("-");a=int(a);b=int(b or len(DATA)-1)
            if self.path=="/limited" and a>0:
                self.send_response(429);self.send_header("Retry-After","0");self.end_headers();return
            self.send_response(206);self.send_header("Content-Range",f"bytes {a}-{b}/{len(data)}")
            data=data[a:b+1]
        else:self.send_response(200)
        self.send_header("ETag",'"v1"')
        self.send_header("Content-Length",str(len(data)));self.end_headers()
        try:self.wfile.write(data)
        except OSError:pass

class Audit(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name);self.m=e.Manager(self.root,start=False)
        self.m.settings.update(folder=str(self.root),auto_update=False,auto_core=False)
        self.stop=threading.Event()
    def server(self,path):
        s=ThreadingHTTPServer(('127.0.0.1',0),Handler);s.trace=[]
        threading.Thread(target=s.serve_forever,daemon=True).start()
        self.addCleanup(s.server_close);self.addCleanup(s.shutdown)
        j=self.m.add(dict(url=f'http://127.0.0.1:{s.server_port}/'+path))
        return self.m.jobs[0],s.trace
    def test_01_scheduler(self):
        attempted=threading.Event();original=self.m.persist
        def flaky():
            if not attempted.is_set():
                attempted.set();raise PermissionError("locked")
            return original()
        src=self.root/'x.txt';src.write_text('ok')
        self.m.persist=flaky
        t=threading.Thread(target=self.m.scheduler,daemon=True);t.start()
        try:
            self.assertTrue(attempted.wait(3))
            self.m.add(dict(kind="rename",source=str(src),ext="dat"))
            for _ in range(40):
                if not t.is_alive() or self.m.jobs[0]['status']=='Tamamlandı':break
                time.sleep(.05)
            self.assertTrue(t.is_alive(),"scheduler stopped")
            self.assertEqual(self.m.jobs[0]['status'],'Tamamlandı')
        finally:self.m.shutdown.set();t.join(2)
    def test_02_corrupt(self):
        p=self.root/'jobs.json';p.write_text('{bozuk')
        m=e.Manager(self.root,start=False);m.close()
        self.assertTrue(any(x.read_text()=='{bozuk' for x in self.root.glob('jobs.json*') if x.is_file()),"damaged input overwritten")
        self.assertTrue(m.snapshot()['tools']['status'])
    def test_02_recover(self):
        self.m.add(dict(url='https://example.org/a'))
        self.m.add(dict(url='https://example.org/b'))
        (self.root/'jobs.json').write_text('{bozuk')
        m=e.Manager(self.root,start=False)
        self.assertTrue(any(j["url"].endswith('/a') for j in m.jobs))
    def test_03_429(self):
        j,trace=self.server("limited");self.m.run(j,self.stop)
        self.assertEqual(j['status'],'Tamamlandı',j['message'])
        self.assertTrue(any(r and not r.startswith("bytes=0-") for r,_ in trace))
        self.assertIn(('',None),trace)
        self.assertEqual(Path(j['output']).read_bytes(),DATA)
    def test_04_extension(self):
        n=e.safe_name("a"*200+".mp4")
        self.assertTrue(n.endswith(".mp4"));self.assertLessEqual(len(n),180)
    def test_05_search(self):
        subprocess.run(["node",str(Path(__file__).with_name("audit_search.js")),str(SRC/"app.js")],check=True)
    def test_06_windows_command(self):
        proc=MagicMock(pid=31415);proc.stdout=MagicMock()
        proc.poll.return_value=None
        self.stop.set()
        with patch.object(e,'WINDOWS',True),patch.object(subprocess,'CREATE_NO_WINDOW',0,create=True),patch.object(subprocess,'Popen',return_value=proc),patch.object(subprocess,'run') as run:
            with self.assertRaises(e.Paused):self.m.process(['dummy'],self.stop,lambda _:None)
            self.assertTrue(run.called,"no process-tree termination request")
            self.assertEqual(run.call_args.args[0][1:],['/PID','31415','/T','/F'])
    def tree(self):
        marker=self.root/"child";ready=self.root/"ready"
        child="import time,pathlib;pathlib.Path(%r).touch();time.sleep(1);pathlib.Path(%r).touch()"%(str(ready),str(marker))
        parent="import sys,subprocess,time;subprocess.Popen([sys.executable,'-c',%r]);time.sleep(6)"%child
        def cancel():
            for _ in range(150):
                if ready.exists():break
                time.sleep(.02)
            self.stop.set()
        threading.Thread(target=cancel,daemon=True).start()
        with self.assertRaises(e.Paused):self.m.process([sys.executable,'-c',parent],self.stop,lambda _:None)
        self.assertTrue(ready.exists());time.sleep(1.2)
        self.assertFalse(marker.exists(),"child kept running after pause")
    @unittest.skipUnless(os.name=='nt','requires Windows')
    def test_06_windows_tree(self):self.tree()
    @unittest.skipUnless(os.name=='posix','POSIX control')
    def test_06_posix_tree(self):self.tree()
    def resume_single(self,path):
        j,trace=self.server(path)
        real=self.m.progress
        def stop_after(*args):
            real(*args);self.stop.set()
        def run():self.m.single(j,self.stop,self.root,len(DATA),e.Limiter(0,self.stop))
        with patch.object(self.m,'progress',stop_after):
            with self.assertRaises(e.Paused):run()
        size=(self.root/'single.part').stat().st_size
        self.assertGreater(size,0);self.stop.clear();run()
        self.assertEqual(Path(j['output']).read_bytes(),DATA)
        self.assertIn((f'bytes={size}-','"v1"'),trace)
    def test_07_range(self):self.resume_single("range")
    def test_07_ignored(self):self.resume_single("plain")
    def test_07_changed(self):
        j,trace=self.server("plain")
        (self.root/"single.part").write_bytes(b"X"*1024)
        e.save_json(self.root/"single.json",dict(url=j["url"],validator='"old"',size=len(DATA)))
        self.m.single(j,self.stop,self.root,len(DATA),e.Limiter(0,self.stop))
        self.assertEqual(Path(j['output']).read_bytes(),DATA)
        self.assertIn(('bytes=1024-','"old"'),trace)
    def test_07_retry(self):
        j,trace=self.server("retry")
        self.m.single(j,self.stop,self.root,len(DATA),e.Limiter(0,self.stop))
        self.assertEqual(Path(j['output']).read_bytes(),DATA)
    def test_08_zone_write(self):
        part=self.root/'sample.part';part.write_bytes(b'abc')
        j=dict(id='sample',name='demo.exe',folder=str(self.root))
        writes=[];orig=Path.open
        def observe(p,*args,**kwargs):
            if str(p).endswith(':Zone.Identifier'):writes.append(p)
            return orig(p,*args,**kwargs)
        with patch.object(e,'WINDOWS',True),patch.object(Path,'open',observe):
            self.m.finish_file(j,[part],3,self.stop)
        self.assertTrue(writes,"no Zone.Identifier write")
        p=Path(j['output']+':Zone.Identifier') if os.name=='nt' else writes[0]
        self.assertIn("ZoneId=3",p.read_text())
    @unittest.skipUnless(os.name=='nt','requires Windows NTFS')
    def test_08_ntfs(self):
        j,_=self.server("plain");self.m.run(j,self.stop)
        self.assertIn("ZoneId=3",Path(j['output']+':Zone.Identifier').read_text())
if __name__=='__main__':unittest.main(verbosity=2)
