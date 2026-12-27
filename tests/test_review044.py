import sys, tempfile, threading, unittest, subprocess, json, shutil
from pathlib import Path
from unittest.mock import patch, Mock
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'NovaDM'))
import engine, main

class Review044(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.m=engine.Manager(self.root,start=False)
        self.m.settings.update(folder=str(self.root),parallel=3,auto_core=False,auto_update=False)
        self.stop=threading.Event()

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'needs FFmpeg')
    def test_odd_height(self):
        src=self.root/'odd.mkv'
        subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','color=size=640x362',
            '-frames:v','2','-vf','crop=640:361:exact=1','-c:v','ffv1',str(src)],check=True)
        stream=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(src)]))['streams'][0]
        self.assertEqual((stream['width'],stream['height'],stream['pix_fmt']),(640,361,'yuv420p'))
        self.m.add(dict(kind='convert',source=str(src),ext='mp4',quality='1080'))
        job=self.m.jobs[0]
        self.m.run(job,self.stop)
        self.assertEqual(job['status'],'Tamamlandı',job['message'])
        out=self.m.probe_media(Path(job['output']))[0]
        self.assertEqual(out['height'],360)
        self.assertEqual(out['width']%2,0)

    def test_429_resume(self):
        unit=1024**2
        data=bytes(range(251))* (3*unit//251+1)
        data=data[:3*unit]
        seen=[]; limited=threading.Event()
        class Origin(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_GET(self):
                r=self.headers.get('Range','')
                seen.append(r)
                if not r:
                    self.send_response(200);part=data
                else:
                    a,b=map(int,r[6:].split('-'))
                    if a==unit and not limited.is_set():
                        limited.set()
                        self.send_response(429);self.send_header('Retry-After','0');self.end_headers();return
                    self.send_response(206)
                    self.send_header('Content-Range',f'bytes {a}-{b}/{len(data)}')
                    part=data[a:b+1]
                self.send_header('ETag','"v1"')
                self.send_header('Content-Length',str(len(part)));self.end_headers()
                try:self.wfile.write(part)
                except OSError:pass
        server=ThreadingHTTPServer(('127.0.0.1',0),Origin)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close);self.addCleanup(server.shutdown)
        self.m.add(dict(url=f'http://127.0.0.1:{server.server_port}/sample'))
        job=self.m.jobs[0]; root=self.m.parts/job['id'];root.mkdir()
        engine.save_json(root/'meta.json',dict(size=len(data),validator='"v1"',count=3,url=job['url']))
        (root/'0.part').write_bytes(data[:unit])
        (root/'2.part').write_bytes(data[2*unit:2*unit+1234])
        with patch.object(engine.cf,'ThreadPoolExecutor',wraps=engine.cf.ThreadPoolExecutor) as pool:
            self.m.run(job,self.stop)
        self.assertTrue(limited.is_set())
        self.assertNotIn('',seen)
        self.assertNotIn(f'bytes=0-{unit-1}',seen)
        self.assertIn(f'bytes={2*unit+1234}-{3*unit-1}',seen)
        self.assertLess(pool.call_args.kwargs['max_workers'],3)
        self.assertEqual(Path(job['output']).read_bytes(),data)

    def test_last_window_with_tray(self):
        server=Mock()
        sessions=main.WindowSessions(server,self.m)
        sessions.tray=Mock(available=True)
        sessions.expire_after(.02)
        self.assertFalse(self.m.shutdown.wait(.15),'engine stopped with active tray')
        server.shutdown.assert_not_called()
        sessions.quit()
        server.shutdown.assert_called_once()

    def test_no_invisible_process(self):
        server=Mock()
        sessions=main.WindowSessions(server,self.m)
        sessions.tray=Mock(available=False)
        sessions.expire_after(.02)
        self.assertTrue(self.m.shutdown.wait(1))

    def test_tray_open_close_http(self):
        import urllib.request,time
        server,url=main.make_server(self.m,0)
        t=threading.Thread(target=server.serve_forever,daemon=True)
        t.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        tray=server.windows.tray=main.WindowsTray(server.windows,url)
        tray.available=True
        base,key=url.rstrip('/'),server.ui_token
        req=urllib.request.Request(base+'/api/window',headers={'X-Nova-Token':key})
        with urllib.request.urlopen(req,timeout=4) as response:
            self.assertEqual(response.read(1),b'.')
        time.sleep(3.6)
        self.assertEqual(server.windows.count,0)
        self.assertTrue(t.is_alive())
        with patch.object(main,'show_window') as show:
            tray.command(1)
            show.assert_called_once_with(url)
        tray.command(2)
        t.join(2)
        self.assertFalse(t.is_alive())
        self.assertTrue(self.m.shutdown.is_set())

    @unittest.skipUnless(sys.platform=='win32','needs interactive Windows desktop')
    def test_native_tray(self):
        shutil.copyfile(Path(__file__).resolve().parents[1]/'installer/NovaDM.ico',self.root/'NovaDM-040.ico')
        with patch.object(main,'HERE',self.root):
            sessions=main.WindowSessions(Mock(),self.m)
            tray=sessions.tray=main.WindowsTray(sessions,'http://127.0.0.1/')
            tray.start()
            try:self.assertTrue(tray.available)
            finally:tray.close()
            self.assertFalse(tray.thread.is_alive())
            self.assertFalse(tray.available)

if __name__=='__main__':unittest.main()
