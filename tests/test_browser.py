import base64,hashlib,json,os,shutil,subprocess,sys,tempfile,threading,unittest,urllib.error,urllib.request
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"NovaDM"))
from engine import Manager,normalize_media,media_download_options
from main import make_server
from native_bridge import locate,connect,read_message,send_message,CHROMIUM_ID,FIREFOX_ID
import io,struct

class BrowserTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.m=Manager(self.root,start=False)
        self.server,self.url=make_server(self.m)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.base,self.token=self.url.rstrip("/"),self.server.ui_token
        self.origin="chrome-extension://abcdefghijklmnopabcdefghijklmnop"
        self.pair=self.request("/api/browser-pair",headers={"X-Nova-Token":self.token})["code"]
        self.key=self.pair.split(":")[-1]
    def tearDown(self):self.server.shutdown();self.server.server_close();self.m.close();self.tmp.cleanup()
    def request(self,path,data=None,headers=None,method=None,raw=False):
        req=urllib.request.Request(self.base+path,data=json.dumps(data).encode() if data is not None else None,
              headers={"Content-Type":"application/json",**(headers or {})},method=method)
        with urllib.request.urlopen(req,timeout=4) as res:
            return res.headers if raw else json.load(res)
    def ext(self,path,data=None,key=None,origin=None):
        return self.request("/extension/v1/"+path,data,{"X-Nova-Extension-Key":key or self.key,"Origin":origin or self.origin})
    def test_pairing_status_and_isolation(self):
        self.assertTrue(self.ext("status")["ok"])
        self.assertTrue(self.ext("status",origin="moz-extension://a1b2c3-d4e5-f607-8910-000011112222")["ok"])
        for path,headers in [
          ("/extension/v1/status",{"X-Nova-Extension-Key":"X"*43,"Origin":self.origin}),
          ("/extension/v1/status",{"X-Nova-Extension-Key":self.key,"Origin":"https://example.com"}),
          ("/api/state",{"X-Nova-Extension-Key":self.key,"Origin":self.origin}),
          ("/api/browser-pair",{"X-Nova-Extension-Key":self.key})]:
            with self.assertRaises(urllib.error.HTTPError):self.request(path,headers=headers)
        h=self.request("/extension/v1/enqueue",headers={"Origin":self.origin,"Access-Control-Request-Method":"POST","Access-Control-Request-Headers":"x-nova-extension-key,content-type","Access-Control-Request-Private-Network":"true"},method="OPTIONS",raw=True)
        self.assertEqual(h["Access-Control-Allow-Origin"],self.origin);self.assertEqual(h["Access-Control-Allow-Private-Network"],"true")
    def test_enqueue_file_whitelist(self):
        r=self.ext("enqueue",{"kind":"file","url":"https://example.com/file.bin","folder":"/tmp/other","source":"/tmp/private"})
        self.assertTrue(r["ok"])
        j=next(j for j in self.m.jobs if j["id"]==r["id"])
        self.assertNotEqual(j["folder"],"/tmp/other");self.assertEqual(j["source"],"")
        for body in [{"kind":"convert","url":"https://example.com"},{"kind":"file","url":"file:///tmp/private"},{"kind":"file","url":"https://username:pass@example.com"}]:
            with self.assertRaises(urllib.error.HTTPError):self.ext("enqueue",body)
    def test_media_and_limits(self):
        old=self.m.tool
        self.m.tool=lambda tool: "fake-tool"
        base={"kind":"media","url":"https://example.com/own-media","mode":"video","quality":"1080"}
        self.assertTrue(self.ext("enqueue",base)["ok"])
        for cap in ("1440","2160"):
            r=self.ext("enqueue",{**base,"quality":cap})
            self.assertEqual(next(j for j in self.m.jobs if j["id"]==r["id"])["quality"],cap)
            opts=media_download_options("video",cap,"mp3")
            self.assertTrue(opts[1].startswith(f"bv*[height<={cap}]+ba/"))
            self.assertIn("height",opts)
        for body in [{**base,"quality":"4320"},{**base,"quality":"best"},{**base,"mode":"audio","audio_format":"mp3","quality":"500"}]:
            with self.assertRaises(urllib.error.HTTPError):self.ext("enqueue",body)
        for fmt in ("mp3","aac","m4a","opus","original","wav","flac","alac"):
            r=self.ext("enqueue",{**base,"mode":"audio","audio_format":fmt,"quality":"320"})
            j=next(j for j in self.m.jobs if j["id"]==r["id"])
            self.assertEqual(j["quality"],"source" if fmt in {"original","wav","flac","alac"} else "320")
        self.m.tool=old
    def test_rotation_and_persistence(self):
        new=self.request("/api/browser-reset",{},{"X-Nova-Token":self.token})["code"].split(":")[-1]
        self.assertNotEqual(new,self.key)
        with self.assertRaises(urllib.error.HTTPError):self.ext("status")
        self.assertTrue(self.ext("status",key=new)["ok"])
        other,url=make_server(self.m);other.server_close()
        self.assertEqual(json.loads((self.root/"browser-pair.json").read_text())["key"],new)
    def test_scoped_controls(self):
        from unittest.mock import patch
        self.m.settings["folder"]=str(self.root)
        j=self.ext("enqueue",{"kind":"file","url":"https://example.org/demo"})
        private=self.m.add({"url":"https://example.org/private"})
        for jid,cmd in [(private["id"],"open"),(private["id"],"pause"),(j["id"],"remove")]:
            with self.assertRaises(urllib.error.HTTPError): self.ext("control",{"id":jid,"action":cmd})
        with patch('engine.open_folder') as folder:
            self.ext("control",{"id":j["id"],"action":"open","folder":"/wrong"})
            folder.assert_called_once_with(self.root)
    def test_media_options(self):
        self.assertEqual(media_download_options("audio","source","original"),["-f","bestaudio/best"])
        self.assertNotIn("--audio-quality",media_download_options("audio","source","flac"))
        self.assertIn("320K",media_download_options("audio","320","mp3"))
        self.assertIn("height<=1080",media_download_options("video","1080","mp3")[1])
    def test_live_status_and_duplicates(self):
        self.m.tool=lambda tool:"fake-tool"
        payload={"kind":"media","url":"https://example.com/authorized-media","mode":"audio","quality":"320","audio_format":"mp3"}
        first=self.ext("enqueue",payload)
        second=self.ext("enqueue",payload)
        self.assertEqual(first["id"],second["id"]);self.assertTrue(second["duplicate"])
        forced=self.ext("enqueue",{**payload,"force":True})
        self.assertEqual(first["id"],forced["id"])
        j=self.m.jobs[0]
        j.update(status="İndiriliyor",progress=42.6,speed=2048,size=1000,done=426)
        status=self.ext("job",{"id":first["id"]})
        self.assertEqual(status["progress"],42.6);self.assertEqual(status["speed"],2048)
        self.assertNotIn("folder",status);self.assertNotIn("url",status)
        private=self.m.add({"kind":"file","url":"https://example.com/private"})
        with self.assertRaises(urllib.error.HTTPError):self.ext("job",{"id":private["id"]})
        output=self.root/"sample.mp3";output.write_bytes(b"test")
        j.update(status="Tamamlandı",progress=100,speed=0,output=str(output))
        done=self.ext("enqueue",payload);self.assertEqual(done["id"],first["id"]);self.assertEqual(done["progress"],100)
        repeat=self.ext("enqueue",{**payload,"force":True});self.assertNotEqual(repeat["id"],first["id"])
    def test_native_bridge_locate_and_framing(self):
        (self.root/"instance.json").write_text(json.dumps({"url":self.url}))
        result=locate(self.root)
        self.assertEqual(result["code"],self.pair)
        self.assertEqual(connect(self.root)["code"],self.pair)
        wire=io.BytesIO();send_message(wire,{"action":"connect"});wire.seek(0)
        self.assertEqual(read_message(wire),{"action":"connect"})
        with self.assertRaises(ValueError):read_message(io.BytesIO(struct.pack("=I",5000)))
    def test_native_manifest_ids(self):
        root=Path(__file__).resolve().parents[1]/"extensions"
        chrome=json.loads((root/"chromium"/"manifest.json").read_text())
        firefox=json.loads((root/"firefox"/"manifest.json").read_text())
        h=hashlib.sha256(base64.b64decode(chrome["key"])).hexdigest()[:32]
        self.assertEqual("".join(chr(ord("a")+int(c,16)) for c in h),CHROMIUM_ID)
        self.assertEqual(firefox["browser_specific_settings"]["gecko"]["id"],FIREFOX_ID)
        self.assertIn("nativeMessaging",chrome["permissions"])
        self.assertIn("nativeMessaging",firefox["permissions"])
    def test_extension_background(self):
        node=shutil.which("node")
        if not node:self.skipTest("Node.js not installed")
        self.m.tool=lambda tool:"fake-tool"
        test=Path(__file__).with_name("test_extension.js")
        subprocess.run([node,str(test),self.pair],check=True,timeout=25)
        self.assertEqual(len(self.m.jobs),3)
        self.assertEqual({j["kind"] for j in self.m.jobs},{"file","media"})
        self.assertTrue(any(j["audio_format"]=="original" and j["quality"]=="source" for j in self.m.jobs))
    def test_media_title_only_and_collision(self):
        title="Example Artist - Example Track [Live]"
        job=self.m.add({"kind":"media","url":"https://example.com/authorized-playlist","mode":"audio","audio_format":"mp3","quality":"320","playlist":True,"folder":str(self.root/"out")})
        self.m.tool=lambda name:"mock-tool"
        def download(cmd,stop,callback):
            template=cmd[cmd.index("-o")+1]
            self.assertNotIn("[%(id)s]",Path(template).name)
            for source_id,content in (("media-one",b"one"),("media-two",b"two")):
                target=Path(template.replace("%(extractor_key)s","Example").replace("%(id)s",source_id).replace("%(title).160B",title).replace("%(ext)s","mp3"))
                target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(content)
        self.m.process=download
        def prepare(p,j,stop,final_dir):
            final_dir.mkdir(exist_ok=True);target=final_dir/p.name
            target.write_bytes(p.read_bytes());return target
        self.m.prepare_media_output=prepare
        Path(job["folder"]).mkdir();existing=Path(job["folder"])/(title+".mp3");existing.write_bytes(b"existing")
        self.m.media(job,threading.Event())
        files=sorted(Path(job["folder"]).glob("*.mp3"))
        self.assertEqual({p.name for p in files},{title+".mp3",title+" (1).mp3",title+" (2).mp3"})
        self.assertEqual(existing.read_bytes(),b"existing")
        self.assertEqual({p.read_bytes() for p in files},{b"existing",b"one",b"two"})
    def test_media_legacy_title(self):
        title="Example Artist - Example [Official]"
        job=self.m.add({"kind":"media","url":"https://example.com/authorized-content","mode":"audio","audio_format":"mp3","quality":"320","folder":str(self.root/"out")})
        media=self.m.parts/job["id"]/"media";media.mkdir(parents=True)
        (media/(title+" [ID123].mp3")).write_bytes(b"test")
        self.m.tool=lambda name:"mock-tool"
        self.m.process=lambda cmd,stop,callback:self.assertIn("[%(id)s]",cmd[cmd.index("-o")+1])
        self.m.prepare_media_output=lambda p,j,stop,folder:p
        Path(job["folder"]).mkdir()
        self.m.media(job,threading.Event())
        self.assertEqual([p.name for p in Path(job["folder"]).iterdir()],[title+".mp3"])
    def test_original_and_output_cap(self):
        ff=self.m.tool("ffmpeg")
        if not ff or not self.m.tool("ffprobe"):self.skipTest("FFmpeg not installed")
        # A generated test signal and a solid-color clip; no external content.
        tone=self.root/"test.wav"
        subprocess.run([ff,"-v","error","-f","lavfi","-i","sine=frequency=440:duration=1","-y",str(tone)],check=True)
        stop=threading.Event();final=self.root/"final";orig={"mode":"audio","audio_format":"original","quality":"source"}
        p=self.m.prepare_media_output(tone,orig,stop,final)
        self.assertEqual(p,tone);self.assertEqual(p.read_bytes(),tone.read_bytes())
        clip=self.root/"clip.mkv"
        subprocess.run([ff,"-v","error","-f","lavfi","-i","color=c=blue:s=96x1200:r=8:d=1","-i",str(tone),"-c:v","libx264","-c:a","pcm_s16le","-shortest","-y",str(clip)],check=True)
        audio=self.m.prepare_media_output(clip,orig,stop,final)
        a=self.m.probe_media(audio);self.assertEqual(a[0]["codec_name"],"pcm_s16le");self.assertFalse(self.m.video_streams(a))
        def stream_hash(p):
            return subprocess.check_output([ff,"-v","error","-i",str(p),"-map","0:a:0","-c","copy","-f","hash","-hash","sha256","-"])
        self.assertEqual(stream_hash(clip),stream_hash(audio))
        vid=self.m.prepare_media_output(clip,{"mode":"video","audio_format":"mp3","quality":"1080"},stop,final)
        v=self.m.video_streams(self.m.probe_media(vid))[0]
        self.assertLessEqual(self.m.display_height(v),1080);self.assertEqual(vid.suffix,".mp4")

if __name__=="__main__":unittest.main(verbosity=2)
