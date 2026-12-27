import tempfile,sys,unittest
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"NovaDM"))
from engine import Manager
import main,native_bridge

class Portable(unittest.TestCase):
    def test_move(self):
        with tempfile.TemporaryDirectory() as t:
            a=Path(t).resolve()/"USB A"
            b=a.with_name("USB B")
            m=Manager(a/"Veri",False,a)
            self.assertEqual(m.settings["folder"],str(a/"Indirilenler"))
            m.settings_update({"folder":str(a/"Müzik")})
            m.jobs.append(dict(folder=str(a/"Müzik"),output=str(a/"Müzik"/"one.mp3"),source=str(a.parent/"outside"),status="Tamamlandı"))
            (m.tools/"sample").touch()
            m.close()
            a.rename(b)
            n=Manager(b/"Veri",False,b)
            self.assertEqual(n.settings["folder"],str(b/"Müzik"))
            self.assertEqual(n.jobs[0]["output"],str(b/"Müzik"/"one.mp3"))
            self.assertEqual(n.jobs[0]["source"],str(b.parent/"outside"))
            self.assertTrue((n.tools/"sample").exists())
            n.close()
    def test_marker(self):
        with tempfile.TemporaryDirectory() as t,patch.object(sys,"frozen",True,create=True):
            base=Path(t).resolve()
            with patch.object(sys,"executable",str(base/"NovaDM.exe")):
                self.assertIsNone(native_bridge.portable_base())
                (base/"portable.flag").touch()
                self.assertEqual(main.data_root(),base/"Veri")
            with patch.object(sys,"executable",str(base/"NovaDMBridge.exe")):
                self.assertEqual(native_bridge.data_root(),base/"Veri")
if __name__=="__main__":unittest.main()
