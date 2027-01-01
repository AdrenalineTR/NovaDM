import sys, unittest, tempfile, io, json, hashlib, urllib.error
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"NovaDM"))
import updater
from engine import Manager, REPO, VERSION
class Test(unittest.TestCase):
 def setUp(self):
    d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
    self.m=Manager(d.name,start=False);self.c=self.m.core
    pin=patch.object(updater,"PUBLISHER_SHA256","a"*64);pin.start();self.addCleanup(pin.stop)
    self.data=b'MZtest'
    name="NovaDM-Setup-0.4.18-x64.exe"
    self.asset=dict(name=name,browser_download_url=f"https://github.com/{REPO}/releases/download/v0.4.18/{name}",digest="sha256:"+hashlib.sha256(self.data).hexdigest())
 def check(self,tag="v0.4.18"):
    with patch.object(updater,'installed',return_value=True),patch.object(updater,'request',side_effect=[io.BytesIO(json.dumps(dict(tag_name=tag,assets=[self.asset])).encode()),io.BytesIO(self.data)]) as req:
        self.c.lock.acquire();self.c.check()
        self.assertEqual(req.call_args_list[0].args[0],"https://api.github.com/repos/AdrenalineTR/NovaDM/releases/latest")
 @patch.object(updater,"verify_installer")
 def test_install(self,verify):
    self.check()
    with patch.object(updater,'installed',return_value=True),patch.object(updater.subprocess,'Popen') as run:
        self.c.install();run.assert_called_once();self.assertEqual(verify.call_count,2)
        self.c.ready[0].write_bytes(b'changed')
        with self.assertRaises(RuntimeError):self.c.install()
 def test_wrong_publisher_and_version(self):
    with patch.object(updater,'WINDOWS',True),patch.dict(updater.os.environ,SystemRoot="C:/Windows"),patch.object(updater.subprocess,'run') as run:
        for code,cert,ver in [(1,'a','0.4.18'),(0,'b','0.4.18'),(0,'a','0.4.1')]:
            run.return_value.returncode=code
            run.return_value.stdout=(cert*64+' '+ver).encode()
            self.check()
            self.assertIsNone(self.c.ready)
            self.assertIn('imza',self.c.status)
 def test_bad_hash(self):
    self.data=b'changed';self.check();self.assertIsNone(self.c.ready)
 def test_wrong_source(self):
    self.asset['browser_download_url']='https://example.org';self.check();self.assertIsNone(self.c.ready)
 def test_current(self):
    self.check("v"+VERSION);self.assertIn('güncel',self.c.status)
 def test_empty(self):
    with patch.object(updater,'request',side_effect=urllib.error.HTTPError('url',404,'',None,None)):
        self.c.lock.acquire();self.c.check();self.assertIn('bulunamadı',self.c.status)
if __name__=='__main__':unittest.main()
