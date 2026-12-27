import ctypes as c, unittest, sys, tempfile, os
from pathlib import Path
from unittest.mock import patch
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'NovaDM'))
import native_bridge as bridge, engine, updater
class Upgrade(unittest.TestCase):
 def test_icon(self):
    class Icon(c.Structure): _fields_=[('icon',c.c_void_p)]
    icon=Icon(4242)
    seen=[]
    free_icon=c.CFUNCTYPE(None,c.c_void_p)(seen.append)
    line=next(l for l in (root/'NovaDM/main.py').read_text().splitlines() if 'if icon.icon:' in l)
    exec(line.strip(),locals())
    self.assertEqual([4242],seen)
 def test_duplicates(self):
    base=r'C:\Users\a\AppData\Local\Programs\NovaDM'
    old='"'+base+r'\Kaldir.exe"'
    for key,name,cmd,ok in [('NovaDM 0.4.5','NovaDM',old,True),('NovaDM','NovaDM',old,False),('NovaDM-0.4.5','NovaDM 0.4.5',old,True),('NovaDM 0.4.5','NovaDM',r'D:\Kaldir.exe',False),('NovaDM 0.4.5','Other',old,False)]:
        self.assertEqual(bridge.duplicate_entry(key,name,cmd,base),ok)
 def test_installer(self):
    source=(root/'installer/setup.nsi').read_text()
    self.assertIn('Name "NovaDM"',source.splitlines())
    self.assertIn('"InstallLocation" "$INSTDIR"',source)
    self.assertIn('--merge-entries',source)
 def test_pin(self):
    with patch.object(updater,'PUBLISHER_SHA256',None), self.assertRaisesRegex(RuntimeError,'sertifikası'):
        updater.verify_installer(Path('unsigned.exe'),'v0.4.7')
 @unittest.skipUnless(os.getenv('FFZIP'),'requires downloaded upstream archive')
 def test_ffmpeg(self):
    with tempfile.TemporaryDirectory() as d:
        m=engine.Manager(d,start=False)
        with patch.object(engine,'WINDOWS',True),patch.object(m,'transfer',return_value=open(os.environ['FFZIP'],'rb')) as fetch:
            m.tool_job('ffmpeg')
        self.assertEqual(fetch.call_args.args[0],'https://github.com/GyanD/codexffmpeg/releases/download/8.1.1/ffmpeg-8.1.1-essentials_build.zip')
        self.assertEqual(m.tool_status,'ffmpeg hazır.')
        for f in ['ffmpeg.exe','ffprobe.exe']:
            with (m.tools/f).open('rb') as fp:self.assertEqual(fp.read(2),b'MZ')
if __name__=='__main__':unittest.main()
