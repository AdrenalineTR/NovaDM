"""Run on a Windows desktop: python tests/check_picker_windows.py path/to/NovaDMPicker.exe"""
import ctypes as c
from ctypes import wintypes as w
import os
from pathlib import Path
import subprocess
import sys
import time

def check(exe, target):
    user=c.WinDLL("user32", use_last_error=True)
    def bind(name, result, *args):
        fn=getattr(user,name)
        fn.restype=result
        fn.argtypes=args
        return fn
    callback=c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
    enum=bind('EnumWindows',w.BOOL,callback,w.LPARAM)
    children=bind('EnumChildWindows',w.BOOL,w.HWND,callback,w.LPARAM)
    pid_for=bind('GetWindowThreadProcessId',w.DWORD,w.HWND,c.POINTER(w.DWORD))
    visible=bind('IsWindowVisible',w.BOOL,w.HWND)
    cls=bind('GetClassNameW',c.c_int,w.HWND,w.LPWSTR,c.c_int)
    get_owner=bind('GetWindow',w.HWND,w.HWND,w.UINT)
    style=bind('GetWindowLongW',w.LONG,w.HWND,c.c_int)
    attr=bind('GetLayeredWindowAttributes',w.BOOL,w.HWND,c.POINTER(w.DWORD),c.POINTER(w.BYTE),c.POINTER(w.DWORD))
    close=bind('PostMessageW',w.BOOL,w.HWND,w.UINT,w.WPARAM,w.LPARAM)
    foreground=bind('GetForegroundWindow',w.HWND)
    get_rect=bind("GetWindowRect",w.BOOL,w.HWND,c.POINTER(w.RECT))
    before=w.RECT()
    assert get_rect(foreground(),c.byref(before))
    start=str(Path(__file__).resolve().parent)
    print("Expected initial folder:",start if target=='folder' else 'system choice')
    with subprocess.Popen([str(exe)],env=dict(os.environ,NOVA_PICK=target,NOVA_MODE='browse',NOVA_INITIAL_FOLDER=start),stdout=subprocess.PIPE) as proc:
        try:
            found=[]
            @callback
            def visit(hwnd,param):
                pid=w.DWORD()
                pid_for(hwnd,c.byref(pid))
                name=c.create_unicode_buffer(128)
                if pid.value==proc.pid and visible(hwnd) and cls(hwnd,name,128) and name.value=='#32770':
                    found.append(hwnd)
                return True
            for _ in range(100):
                enum(visit,0)
                if found:break
                time.sleep(.1)
            assert found, 'No visible dialog'
            time.sleep(.35)
            dialog=found[0]
            owner=get_owner(dialog,4)
            assert owner and style(owner,-20)&8 and style(dialog,-20)&8, 'Missing owner or topmost style'
            alpha=w.BYTE()
            flags=w.DWORD()
            assert attr(owner,None,c.byref(alpha),c.byref(flags)) and flags.value&2 and alpha.value==0
            # Measure focus without activating the dialog from the test process.
            for _ in range(30):
                if foreground()==dialog:break
                time.sleep(.1)
            assert foreground()==dialog, 'Picker did not become foreground'
            print(target,'transparent TopMost owner and foreground verified')
            rect=w.RECT()
            assert get_rect(dialog,c.byref(rect))
            print("Offset from app center (px, may be clamped at screen edges):",
                (rect.left+rect.right-before.left-before.right)//2,
                (rect.top+rect.bottom-before.top-before.bottom)//2)
            if target=='folder':
                time.sleep(5)
                assert foreground()==dialog, "Folder picker lost focus"
            if target=='source':
                classes=set()
                @callback
                def collect(hwnd,param):
                    name=c.create_unicode_buffer(256)
                    if cls(hwnd,name,256):classes.add(name.value)
                    return True
                children(dialog,collect,0)
                print('Shell UI class hints:', sorted(classes & {'DirectUIHWND','DUIViewWndClassName','CtrlNotifySink'}))
                print('Observe the navigation pane, address bar and search field for 5 seconds.')
                time.sleep(5)
                assert foreground()==dialog, 'File picker lost focus'

            assert close(dialog,0x10,0,0)
            out,_=proc.communicate(timeout=5)
            assert proc.returncode==0 and out==b'', 'Cancel failed'
        finally:
            if proc.poll() is None:proc.terminate()

if __name__=='__main__':
    print('Windows build:',sys.getwindowsversion().build)
    print('Do not switch windows while the dialog is visible.')
    for target in ('source','folder'):
        check(Path(sys.argv[1]).resolve(),target)
        if target=='source':
            answer=input('Modern Explorer file picker visible in front? [yes/no] ')
            if answer.strip().lower()!='yes':raise SystemExit('Modern appearance not confirmed')

        else:
            answer=input('Modern folder picker centered over the app with the tests folder selected? [yes/no] ')
            if answer.strip().lower()!='yes':raise SystemExit('Folder picker not confirmed')
