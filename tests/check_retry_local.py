"""Exercise installed yt-dlp with a synthetic, silent video and a loopback-only server."""
import sys, time, tempfile, threading, subprocess, shutil
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'NovaDM'))
import engine
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        status=self.server.plan.pop(0) if self.server.plan else 200
        self.server.codes.append(status)
        if status!=200:
            self.send_error(status)
            return
        self.send_response(200)
        self.send_header('Content-Type','video/mp4')
        self.send_header('Content-Length',str(len(self.server.video)))
        self.end_headers()
        self.wfile.write(self.server.video)

def run():
    with tempfile.TemporaryDirectory() as d,ThreadingHTTPServer(('127.0.0.1',0),Handler) as srv:
        src=Path(d)/'input.mp4'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=blue:s=320x180:d=1','-c:v','libx264',str(src)],check=True)
        srv.video=src.read_bytes()
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        m=engine.Manager(d,False)
        for plan,expected in [([200,503],2),([503,502],3),([403],1),([404],1),([503,503,503],3)]:
            srv.plan=list(plan)
            srv.codes=[]
            times=[]
            orig=engine.Manager.process
            def proc(cmd,stop,callback):
                if 'yt-dlp' in cmd[0]:times.append(time.monotonic())
                orig(m,cmd,stop,callback)
            m.process=proc
            job=m.add(dict(kind='media',mode='video',url=f'http://127.0.0.1:{srv.server_port}/test.mp4',folder=d,quality='1080'))
            m.run(job,threading.Event())
            delta=[round(b-a,2) for a,b in zip(times,times[1:])]
            print(plan,'http',srv.codes,'attempts',len(times),'intervals',delta,job['status'],job['message'][-350:],flush=True)
            assert len(times)==expected and srv.codes[:len(plan)]==plan
            if expected==2:assert delta[0]>=2
            if expected==3:assert delta[0]>=2 and delta[1]>=5
            if plan in ([200,503],[503,502]):
                assert job['status']=='Tamamlandı' and Path(job['output']).is_file()
            else:
                assert job['status']=='Hata' and len(srv.codes)==len(plan)
                assert job['message'].startswith('ERROR:')
                assert 'NDM_PROGRESS' not in job['message']
        srv.shutdown()
if __name__=='__main__':run()
