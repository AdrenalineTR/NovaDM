"""Video retry budget and interruption tests. No external media is requested."""
import os,sys,tempfile,threading,unittest
from unittest.mock import Mock
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'NovaDM'))
import engine

class VideoRetry(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.m=engine.Manager(self.root,False)
        self.m.tool=lambda name:name
        self.j=self.m.add(dict(kind='media',mode='video',url='https://example.org/sample',folder=str(self.root),quality='1080'))
        self.j.update(status='İndiriliyor',progress=36)
        self.m.prepare_media_output=lambda p,*args:p
        self.stop=threading.Event()
        self.waits=[]
        self.stop.wait=lambda seconds:self.waits.append(seconds) or False
    def success(self,cmd,stop,line):
        out=self.m.parts/self.j['id']/'media'/'video.mp4'
        out.write_bytes(b'ok')
    def test_recover(self):
        self.j["quality"]="1440"
        outcomes=iter(['ERROR: HTTP Error 503: Service Unavailable','ERROR: Connection reset by peer',None])
        def process(*args):
            cause=next(outcomes)
            if cause:raise RuntimeError(cause)
            self.success(*args)
        self.m.process=Mock(side_effect=process)
        self.m.run(self.j,self.stop)
        self.assertEqual(self.waits,[2,5])
        self.assertEqual(self.j['status'],'Tamamlandı')
        self.assertEqual(self.m.process.call_count,3)
        self.assertEqual(Path(self.j['output']).read_bytes(),b'ok')
        for call in self.m.process.call_args_list:
            cmd=call.args[0]
            self.assertIn("height<=1440",cmd[cmd.index("-f")+1])
            for opt in ('--retries','--fragment-retries','--extractor-retries','--file-access-retries'):
                self.assertEqual(cmd[cmd.index(opt)+1],'0')
            self.assertIn('--continue',cmd)
    def test_exhausted(self):
        for err in ['ERROR:\n[download] Got error: HTTP Error 503: Service Unavailable','HTTP Error 408','HTTP Error 429','HTTP Error 500','HTTP Error 502','HTTP Error 503','HTTP Error 504',
                    'The read operation timed out','Temporary failure in name resolution','Remote end closed connection without response','IncompleteRead(123 bytes read)','[WinError 10054]','Connection refused']:
            with self.subTest(error=err):
                self.waits.clear()
                self.m.process=Mock(side_effect=RuntimeError(err))
                self.m.run(self.j,self.stop)
                self.assertEqual(self.m.process.call_count,3)
                self.assertEqual(self.waits,[2,5])
                self.assertEqual(self.j['status'],'Hata')
                self.assertIn(err,self.j['message'])
    def test_permanent(self):
        for err in ['HTTP Error 403: Forbidden','HTTP Error 401','HTTP Error 404','HTTP Error 410','HTTP Error 501',
                    'Unsupported URL','Video unavailable','Sign in to confirm','Permission denied','No space left on device',
                    'certificate verify failed','Unknown error','WARNING: connection reset\nERROR: HTTP Error 404',
                    'ERROR: Postprocessing: timed out','[download] Destination: Connection reset.mp4\nERROR: Private video']:
            with self.subTest(error=err):
                self.m.process=Mock(side_effect=RuntimeError(err))
                self.m.run(self.j,self.stop)
                self.assertEqual(self.m.process.call_count,1)
                self.assertEqual(self.waits,[])
                self.assertIn(err,self.j['message'])
    def test_permanent_after_transient(self):
        self.m.process=Mock(side_effect=[RuntimeError('HTTP Error 503'),RuntimeError('HTTP Error 403')])
        self.m.run(self.j,self.stop)
        self.assertEqual(self.m.process.call_count,2)
        self.assertEqual(self.waits,[2])
        self.assertIn('403',self.j['message'])
    def test_pause_during_wait(self):
        self.m.process=Mock(side_effect=RuntimeError('HTTP Error 502'))
        def pause(seconds):
            self.assertEqual(self.j['progress'],36)
            self.assertEqual(self.j['speed'],0)
            self.stop.set()
            return True
        self.stop.wait=pause
        self.m.run(self.j,self.stop)
        self.assertEqual(self.j['status'],'Duraklatıldı')
        self.assertEqual(self.m.process.call_count,1)
    def test_audio_unchanged(self):
        self.j.update(mode='audio',quality='320',audio_format='mp3')
        self.m.process=Mock(side_effect=RuntimeError('HTTP Error 503'))
        self.m.run(self.j,self.stop)
        self.assertEqual(self.m.process.call_count,1)
        self.assertEqual(self.waits,[])
if __name__=='__main__':unittest.main()
