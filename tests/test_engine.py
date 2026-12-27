import hashlib, json, os, sys, tempfile, threading, time, unittest, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"NovaDM"))
from engine import Manager
from main import make_server
DATA=os.urandom(5*1024*1024+113)
class Origin(BaseHTTPRequestHandler):
    protocol_version="HTTP/1.1"
    ranges=[]
    def log_message(self,*args): pass
    def do_GET(self):
        range_header=self.headers.get("Range")
        if self.path=="/no-range" or not range_header:
            self.send_response(200); payload=DATA
        else:
            a,b=map(int,range_header[6:].split("-"))
            Origin.ranges.append((a,b))
            self.send_response(206); payload=DATA[a:b+1]
            self.send_header("Content-Range",f"bytes {a}-{b}/{len(DATA)}")
            self.send_header("ETag",'"testdata"')
        self.send_header("Content-Length",str(len(payload))); self.send_header("Content-Disposition",'attachment; filename="original.bin"')
        self.end_headers()
        try:
            for i in range(0,len(payload),32768):
                self.wfile.write(payload[i:i+32768]); self.wfile.flush()
                if self.path=="/slow": time.sleep(.012)
        except (BrokenPipeError,ConnectionResetError): pass
class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.origin=ThreadingHTTPServer(("127.0.0.1",0),Origin)
        threading.Thread(target=self.origin.serve_forever,daemon=True).start()
        self.url=f"http://127.0.0.1:{self.origin.server_port}"
        self.m=Manager(self.root/"state")
        self.m.settings_update({"folder":str(self.root/"out"),"parallel":4,"queue":2,"speed":0,"auto_update":False})
    def tearDown(self):
        self.m.close(); self.origin.shutdown(); self.origin.server_close(); self.temp.cleanup()
    def wait(self,jid,status,timeout=20):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            j=next(j for j in self.m.snapshot()["jobs"] if j["id"]==jid)
            if j["status"]==status: return j
            if j["status"]=="Hata": self.fail(j["message"])
            time.sleep(.03)
        self.fail("Timeout: "+str(j))
    def verify(self,j): self.assertEqual(Path(j["output"]).read_bytes(),DATA)
    def test_parallel(self):
        Origin.ranges.clear()
        job=self.m.add({"url":self.url+"/range"}); j=self.wait(job["id"],"Tamamlandı")
        self.verify(j); self.assertGreaterEqual(len(Origin.ranges),5)
    def test_no_range(self):
        j=self.wait(self.m.add({"url":self.url+"/no-range"})["id"],"Tamamlandı"); self.verify(j)
    def test_pause_restart(self):
        job=self.m.add({"url":self.url+"/slow"}); id=job["id"]
        self.wait(id,"İndiriliyor"); time.sleep(.12); self.m.action(id,"pause"); self.wait(id,"Duraklatıldı")
        saved=list((self.m.parts/id).glob("*.part")); self.assertTrue(any(p.stat().st_size for p in saved))
        self.m.close(); self.m=Manager(self.root/"state"); self.m.action(id,"resume")
        j=self.wait(id,"Tamamlandı"); self.verify(j)
    def test_rename(self):
        src=self.root/"a.bin"; src.write_bytes(DATA)
        j=self.wait(self.m.add({"kind":"rename","source":str(src),"ext":"dat"})["id"],"Tamamlandı")
        self.verify(j); self.assertEqual(Path(j["output"]).suffix,".dat"); self.assertTrue(src.exists())
    def test_uhd(self):
        import subprocess
        for width,height,cap,expected in [(3840,2160,2160,2160),(3840,2160,1440,1440),(640,360,2160,360),(4096,2304,2160,2160)]:
            src=self.root/f"test-{width}.mkv"
            subprocess.run([self.m.tool("ffmpeg"),"-loglevel","error","-y","-f","lavfi","-i",f"color=size={width}x{height}","-frames:v","1","-c:v","ffv1",str(src)],check=True)
            obj=self.m.add(dict(kind="convert",source=str(src),ext="mp4",quality=str(cap)))
            j=self.wait(obj["id"],"Tamamlandı")
            v=self.m.video_streams(self.m.probe_media(Path(j["output"])))[0]
            self.assertEqual((v["width"],v["height"]),(expected*16//9,expected))
            print("FFmpeg",height,cap,v["width"],v["height"])
    def test_conversion(self):
        if not self.m.tool("ffmpeg"): self.skipTest("ffmpeg not installed")
        import wave, struct, math
        src=self.root/"tone.wav"
        with wave.open(str(src),"wb") as w:
            w.setparams((1,2,8000,8000,"NONE","not compressed"))
            w.writeframes(b"".join(struct.pack("<h",int(10000*math.sin(2*math.pi*440*i/8000))) for i in range(8000)))
        j=self.wait(self.m.add({"kind":"convert","source":str(src),"ext":"flac"})["id"],"Tamamlandı")
        self.assertEqual(Path(j["output"]).read_bytes()[:4],b"fLaC");self.assertTrue(src.exists())
    def test_browser_download_lifecycle(self):
        server,url=make_server(self.m)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            base,token=url.rstrip("/"),server.ui_token
            req=urllib.request.Request(base+"/api/browser-pair",headers={"X-Nova-Token":token})
            with urllib.request.urlopen(req) as r:key=json.load(r)["code"].split(":")[-1]
            headers={"X-Nova-Extension-Key":key,"Content-Type":"application/json"}
            def post(path,data):
                with urllib.request.urlopen(urllib.request.Request(base+"/extension/v1/"+path,data=json.dumps(data).encode(),headers=headers)) as r:return json.load(r)
            result=post("enqueue",{"kind":"file","url":self.url+"/slow"})
            j=self.wait(result["id"],"Tamamlandı");self.verify(j)
            status=post("job",{"id":result["id"]});self.assertEqual(status["progress"],100);self.assertEqual(status["status"],"Tamamlandı")
        finally:server.shutdown();server.server_close()
    def test_api(self):
        server,url=make_server(self.m)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with urllib.request.urlopen(url) as r: self.assertIn(b"NovaDM",r.read())
            api=url.rsplit("/",1)[0]+"/api/state";token=server.ui_token
            with self.assertRaises(urllib.error.HTTPError):urllib.request.urlopen(api)
            req=urllib.request.Request(api,headers={"X-Nova-Token":token})
            with urllib.request.urlopen(req) as r:self.assertEqual(json.load(r)["settings"]["parallel"],4)
        finally: server.shutdown(); server.server_close()
if __name__=="__main__":unittest.main(verbosity=2)
