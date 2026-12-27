import unittest,sys,tempfile,json
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'NovaDM'))
import main,engine
class Languages(unittest.TestCase):
 def test_install(self):
    for lcid,lang in zip([1055,1033,1031,1036,1034,1040,1049],['tr','en','de','fr','es','it','ru']):
        with tempfile.TemporaryDirectory() as d,patch.object(engine,'INSTALL_LANGUAGE',Path(d)/'setup-language.txt'):
            engine.INSTALL_LANGUAGE.write_text(str(lcid))
            m=engine.Manager(d,False)
            self.assertEqual(m.settings['language'],lang)
            for choice in ['auto','fr','tr']:
                m.settings_update(dict(language=choice,folder=d))
                engine.INSTALL_LANGUAGE.write_text('1031')
                self.assertEqual(engine.Manager(d,False).settings['language'],choice)
 def test_upgrade_without_marker(self):
    with tempfile.TemporaryDirectory() as d,patch.object(engine,'INSTALL_LANGUAGE',Path(d)/'setup-language.txt'):
        self.assertEqual(engine.Manager(d,False).settings['language'],'auto')
        engine.INSTALL_LANGUAGE.write_text('1055')
        self.assertEqual(engine.Manager(d,False,portable=d).settings['language'],'auto')
 def test_drop_languages(self):
    with patch.object(main.subprocess,'run') as r:
        r.return_value.returncode=0
        r.return_value.stdout=b''
        for target in ['source','folder']:
            texts=set()
            for lang in ['tr','en','de','fr','es','it','ru']:
                main.pick_path(target,'drop',lang)
                label=r.call_args.kwargs['env']['NOVA_DROP_LABEL']
                texts.add(label)
                self.assertNotIn('powershell',str(r.call_args.args[0]).lower())
            self.assertEqual(len(texts),7)
            with patch.object(main,'system_language',return_value='fr'):
                main.pick_path(target,'drop','auto')
                self.assertEqual(r.call_args.kwargs['env']['NOVA_DROP_LABEL'],main.DROP_TEXT['fr'][target=='folder'])
 def test_installer(self):
    src=(ROOT/'installer/setup.nsi').read_text()
    self.assertIn('FileWrite $9 "$LANGUAGE"',src)
    self.assertIn('IfFileExists "$INSTDIR\\NovaDM.exe" skipLanguage',src)
if __name__=='__main__': unittest.main()
