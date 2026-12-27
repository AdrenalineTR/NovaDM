"""Exercise the actual browse branch with instrumented Win32 calls."""
from pathlib import Path
import shutil, subprocess, tempfile, unittest

SRC=Path(__file__).resolve().parents[1]/'installer/picker.c'
class Owner(unittest.TestCase):
    def test_folder_dialog(self):
        code=SRC.read_text()
        self.assertNotIn('SHBrowseForFolderW',code)
        for token in ('FOS_PICKFOLDERS','IFileOpenDialog_SetFolder','IFileOpenDialog_Show','SIGDN_FILESYSPATH'):
            self.assertIn(token,code)
    def test_standard_file_dialog(self):
        code=SRC.read_text()
        for token in ("fileInit","lpfnHook","OFN_ENABLEHOOK"):
            self.assertNotIn(token,code)
        self.assertIn("ofn.hwndOwner=owner;",code)
        self.assertIn("OFN_EXPLORER",code)
    @unittest.skipUnless(shutil.which('gcc'), 'needs gcc')
    def test_lifetime(self):
        code=SRC.read_text()
        branch=code.split('else if (!lstrcmpW(mode,L"browse")) {')[1].split('} else ExitProcess(1);')[0]
        arithmetic=code.split("/* center arithmetic */")[1].split("/* end arithmetic */")[0]
        helpers=arithmetic+code.partition('/* browse helpers */')[2].partition('void entry(void)')[0]
        mock=Path(__file__).with_name('picker_mock.h').read_text()
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/'check'
            src=mock+helpers+'\nint run(void){\n'+branch+'\nreturn 0;}\n'
            subprocess.run(['gcc','-x','c','-','-o',str(exe)],input=src,text=True,check=True)
            for target in ('folder','file'):
                for action in ('cancel','choose','error'):
                    with self.subTest(target=target,action=action):
                        subprocess.run([str(exe),target,action],check=True,cwd=tmp)
