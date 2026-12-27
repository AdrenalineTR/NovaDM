"""Windows WebExtension native messaging host. Only starts NovaDM and returns pairing."""
import argparse, json, os, re, struct, subprocess, sys, time, urllib.request
from pathlib import Path
from urllib.parse import urlsplit

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

HOST_NAME="com.novadm.bridge"
CHROMIUM_ID="dnfddjhepnfipicmnekmjjphjjkoelof"
FIREFOX_ID="novadm@novadm.local"
MIN_VERSION=(0,3,0)
REGISTRY_KEYS=(
 r"Software\Google\Chrome\NativeMessagingHosts",
 r"Software\Mozilla\NativeMessagingHosts",
 r"Software\Opera Software\NativeMessagingHosts",
 r"Software\Yandex\YandexBrowser\NativeMessagingHosts",
 r"Software\Yandex\Yandex Browser\NativeMessagingHosts",
)

def portable_base():
    base=Path(sys.executable).resolve().parent if getattr(sys,"frozen",False) else Path(__file__).resolve().parent
    return base if (base/"portable.flag").is_file() else None

def data_root():
    base=portable_base()
    if base: return base/"Veri"
    return Path(os.environ.get("LOCALAPPDATA",str(Path.home()/".local"/"share")))/"NovaDM"

def read_json(p):
    try:return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError,ValueError):return {}

def write_json(p,value):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix(".tmp");tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding="utf-8");os.replace(tmp,p)

def register(app,host,root=None):
    if os.name!="nt":raise RuntimeError("Yerel tarayıcı bağlantısı Windows içindir.")
    import winreg
    app=Path(app).resolve();host=Path(host).resolve();root=Path(root or data_root()).resolve()
    if not app.is_file() or not host.is_file():raise RuntimeError("NovaDM.exe veya NovaDMBridge.exe bulunamadı.")
    root.mkdir(parents=True,exist_ok=True)
    config={"app":str(app),"host":str(host)}
    manifests=root/"native-messaging";manifests.mkdir(exist_ok=True)
    base={"name":HOST_NAME,"description":"NovaDM yerel indirme bağlantısı","path":str(host),"type":"stdio"}
    chromium=manifests/"chromium.json";firefox=manifests/"firefox.json"
    write_json(chromium,{**base,"allowed_origins":[f"chrome-extension://{CHROMIUM_ID}/"]})
    write_json(firefox,{**base,"allowed_extensions":[FIREFOX_ID]})
    for prefix in REGISTRY_KEYS:
        target=firefox if "Mozilla" in prefix else chromium
        for view in {0,getattr(winreg,"KEY_WOW64_32KEY",0),getattr(winreg,"KEY_WOW64_64KEY",0)}:
            try:
                with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,prefix+"\\"+HOST_NAME,0,winreg.KEY_SET_VALUE|view) as key:
                    winreg.SetValueEx(key,"",0,winreg.REG_SZ,str(target))
            except OSError:
                if view==0:raise
    # Only a local open command; never accepts a URL, path, command or process arguments from web pages.
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,r"Software\Classes\novadm",0,winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key,"",0,winreg.REG_SZ,"URL:NovaDM")
        winreg.SetValueEx(key,"URL Protocol",0,winreg.REG_SZ,"")
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,r"Software\Classes\novadm\shell\open\command",0,winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key,"",0,winreg.REG_SZ,f'"{str(app)}" --protocol-open "%1"')
    write_json(root/"native-bridge.json",config)

def unregister(root=None):
    if os.name!="nt":return
    import winreg
    root=Path(root or data_root()); manifests=root/"native-messaging"
    for prefix in REGISTRY_KEYS:
        for view in {0,getattr(winreg,"KEY_WOW64_32KEY",0),getattr(winreg,"KEY_WOW64_64KEY",0)}:
            path=prefix+"\\"+HOST_NAME
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER,path,0,winreg.KEY_READ|view) as k:
                    target=winreg.QueryValueEx(k,"")[0]
                if str(target) in {str(manifests/"chromium.json"),str(manifests/"firefox.json")}:
                    winreg.DeleteKeyEx(winreg.HKEY_CURRENT_USER,path,view,0)
            except OSError:pass
    # Delete only the exact protocol registration written by NovaDM.
    cfg=read_json(root/"native-bridge.json")
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r"Software\Classes\novadm\shell\open\command") as k:
            value=winreg.QueryValueEx(k,"")[0]
        if value==f'"{cfg.get("app","")}" --protocol-open "%1"':
            for suffix in (r"\shell\open\command",r"\shell\open",r"\shell",""):
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER,r"Software\Classes\novadm"+suffix)
    except OSError:pass

def request_exit(root):
    return request_control(root,"quit")

def request_control(root,action):
    if action not in ("open","quit"):return False
    """Ask an existing instance to quit without starting an app or following redirects."""
    record=read_json(Path(root)/"instance.json")
    if not isinstance(record,dict): return False
    url=str(record.get("url",""))
    match=re.fullmatch(r"http://127\.0\.0\.1:([0-9]{1,5})/",url)
    # Only stop an existing legacy instance. Never write credentials into a URL.
    legacy=re.fullmatch(r"http://127\.0\.0\.1:([0-9]{1,5})/([A-Za-z0-9_-]{43})",url)
    if legacy and action=="quit":
        match=legacy
        header,key="X-Nova-Token",legacy[2]
    else:
        control=read_json(Path(root)/"control.json")
        if not isinstance(control,dict):return False
        header,key="X-Nova-Control",control.get("key","")
    if not match or not 0<int(match[1])<65536 or not isinstance(key,str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}",key):return False
    req=urllib.request.Request(f"http://127.0.0.1:{match[1]}/api/{action}",data=b"{}",
        headers={"Content-Type":"application/json",header:key})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open(req,timeout=2) as r:
            return json.loads(r.read(4096)).get("ok") is True
    except (OSError,ValueError,AttributeError):return False

def installed_processes(directory):
    """Return only processes whose executable belongs to this exact install."""
    import ctypes as c
    from ctypes import wintypes as w
    kernel=c.WinDLL("kernel32",use_last_error=True)
    class Entry(c.Structure):
        _fields_=[("size",w.DWORD),("usage",w.DWORD),("pid",w.DWORD),("heap",c.c_size_t),
                  ("module",w.DWORD),("threads",w.DWORD),("parent",w.DWORD),
                  ("priority",w.LONG),("flags",w.DWORD),("exe",w.WCHAR*260)]
    def api(name,returns,*args):
        f=getattr(kernel,name);f.argtypes=args;f.restype=returns;return f
    snapshot=api("CreateToolhelp32Snapshot",w.HANDLE,w.DWORD,w.DWORD)
    first=api("Process32FirstW",w.BOOL,w.HANDLE,c.POINTER(Entry))
    advance=api("Process32NextW",w.BOOL,w.HANDLE,c.POINTER(Entry))
    close=api("CloseHandle",w.BOOL,w.HANDLE)
    open_process=api("OpenProcess",w.HANDLE,w.DWORD,w.BOOL,w.DWORD)
    image=api("QueryFullProcessImageNameW",w.BOOL,w.HANDLE,w.DWORD,w.LPWSTR,c.POINTER(w.DWORD))
    directory=Path(directory).resolve()
    snap=snapshot(2,0)
    if snap==c.c_void_p(-1).value:raise c.WinError(c.get_last_error())
    result=set()
    try:
        row=Entry();row.size=c.sizeof(row)
        valid=first(snap,c.byref(row))
        while valid:
            name=row.exe.lower()
            if row.pid!=os.getpid() and name in ("novadm.exe","novadmbridge.exe"):
                h=open_process(0x1000,False,row.pid)
                if h:
                    try:
                        size=w.DWORD(32768);path=c.create_unicode_buffer(size.value)
                        if image(h,0,path,c.byref(size)) and Path(path.value).resolve()==directory/name:
                            result.add(name)
                    finally:close(h)
            valid=advance(snap,c.byref(row))
        if c.get_last_error()!=18:raise c.WinError(c.get_last_error())
    finally:close(snap)
    return result

def stop_install(directory):
    # Do not kill by image name. A portable copy or another user's app must survive.
    directory=Path(directory).resolve()
    if directory!=(data_root().parent/"Programs"/"NovaDM").resolve():return False
    deadline=time.monotonic()+35
    requested=False
    while time.monotonic()<deadline:
        live=installed_processes(directory)
        if not live:return True
        if "novadm.exe" in live and not requested:
            requested=request_exit(data_root())
        time.sleep(.2)
    return False

def locate(root):
    record=read_json(root/"instance.json");key=read_json(root/"browser-pair.json").get("key","")
    try:
        p=urlsplit(str(record.get("url","")))
        if p.scheme!="http" or p.hostname!="127.0.0.1" or not p.port or not re.fullmatch(r"[A-Za-z0-9_-]{43}",str(key)):return None
        req=urllib.request.Request(f"http://127.0.0.1:{p.port}/extension/v1/status",headers={"X-Nova-Extension-Key":key})
        # Localhost only, never use the user's system proxy.
        with urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open(req,timeout=1) as r: state=json.load(r)
        if not state.get("ok"):return None
        v=tuple(int(n) for n in state.get("version","0.0.0").split(".")[:3])
        if v<MIN_VERSION:return {"old":True}
        return {"ok":True,"code":f"NDM1:{p.port}:{key}","version":state["version"],"media_ready":bool(state.get("media_ready"))}
    except (OSError,ValueError,TypeError):return None

def connect(root=None,timeout=18):
    root=Path(root or data_root());existing=locate(root)
    if existing:
        if existing.get("old"):return {"ok":False,"error":"Eski NovaDM sürümü çalışıyor. 0.3.0 sürümünü aç."}
        return existing
    cfg=read_json(root/"native-bridge.json")
    app=Path(cfg.get("app",""))
    if portable_base(): app=portable_base()/"NovaDM.exe"
    if (app.parent/".maintenance").exists():return {"ok":False,"error":"NovaDM bakımda."}
    if not app.is_file() or app.name.lower()!="novadm.exe":return {"ok":False,"error":"NovaDM bağlantısı kurulmamış. Yeni EXE'yi oluştur ve aç."}
    env={**os.environ,"PYINSTALLER_RESET_ENVIRONMENT":"1"}
    if os.name=="nt":
        flags=subprocess.DETACHED_PROCESS|subprocess.CREATE_NEW_PROCESS_GROUP
        try:subprocess.Popen([str(app)],cwd=str(app.parent),env=env,creationflags=flags|0x01000000,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,close_fds=True)
        except OSError:subprocess.Popen([str(app)],cwd=str(app.parent),env=env,creationflags=flags,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,close_fds=True)
    else:return {"ok":False,"error":"Otomatik başlatma Windows içindir."}
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        result=locate(root)
        if result and result.get("ok"):return result
        if result and result.get("old"):return {"ok":False,"error":"Eski NovaDM süreci açık. Yeni sürümü çalıştır."}
        time.sleep(.25)
    return {"ok":False,"error":"NovaDM başlatıldı ancak henüz bağlanılamadı. Birkaç saniye sonra tekrar dene."}

def read_message(stream):
    header=stream.read(4)
    if not header:return None
    if len(header)!=4:raise ValueError("Eksik başlık.")
    size=struct.unpack("=I",header)[0]
    if size<2 or size>4096:raise ValueError("Geçersiz mesaj boyutu.")
    body=stream.read(size)
    if len(body)!=size:raise ValueError("Eksik mesaj.")
    return json.loads(body)

def send_message(stream,data):
    payload=json.dumps(data,ensure_ascii=False).encode("utf-8")
    stream.write(struct.pack("=I",len(payload)));stream.write(payload);stream.flush()

def native_main():
    if os.name=="nt":
        import msvcrt
        msvcrt.setmode(sys.stdin.fileno(),os.O_BINARY);msvcrt.setmode(sys.stdout.fileno(),os.O_BINARY)
    try:
        req=read_message(sys.stdin.buffer)
        if req is None:return
        if not isinstance(req,dict) or req!={"action":"connect"}:
            result={"ok":False,"error":"Geçersiz yerel bağlantı isteği."}
        else:result=connect()
    except Exception as exc:result={"ok":False,"error":"Yerel bağlantı başarısız: "+str(exc)}
    send_message(sys.stdout.buffer,result)

def duplicate_entry(key,name,command,base):
    import ntpath
    versioned=r'NovaDM[ _.-]+v?\d+\.\d+\.\d+(?: \(x64\))?'
    if not re.fullmatch(versioned,key,re.I):return False
    if name.lower()!='novadm' and not re.fullmatch(versioned,name,re.I):return False
    expected=ntpath.join(base,'Kaldir.exe').lower()
    return command.strip().lower() in (expected,'"'+expected+'"')

def merge_entries():
    import winreg as w
    base=str(Path(sys.executable).parent)
    path=r'Software\Microsoft\Windows\CurrentVersion\Uninstall'
    mode=w.KEY_READ|w.KEY_WOW64_64KEY
    with w.OpenKey(w.HKEY_CURRENT_USER,path,0,mode) as parent:
        with w.OpenKey(parent,'NovaDM',0,mode) as current:
            if w.QueryValueEx(current,'InstallLocation')[0].lower()!=base.lower():return 1
        for i in reversed(range(w.QueryInfoKey(parent)[0])):
            try:
                key=w.EnumKey(parent,i)
                if not key.lower().startswith('novadm'):continue
                with w.OpenKey(parent,key,0,mode) as entry:
                    name,cmd=(w.QueryValueEx(entry,x)[0] for x in ('DisplayName','UninstallString'))
                    if not isinstance(name,str) or not isinstance(cmd,str):continue
                    if not duplicate_entry(key,name,cmd,base):continue
                w.DeleteKeyEx(w.HKEY_CURRENT_USER,path+'\\'+key,w.KEY_WOW64_64KEY)
            except OSError:continue
    return 0

if __name__=="__main__":
    if sys.argv[1:]==["--merge-entries"]:sys.exit(merge_entries())
    if len(sys.argv)==3 and sys.argv[1]=="--stop-install":
        sys.exit(0 if stop_install(sys.argv[2]) else 1)
    if "--register" in sys.argv:
        ap=argparse.ArgumentParser();ap.add_argument("--register",action="store_true");ap.add_argument("--app",required=True)
        args=ap.parse_args()
        register(Path(args.app),Path(sys.executable) if getattr(sys,"frozen",False) or Path(sys.executable).name.lower()=="novadmbridge.exe" else Path(__file__))
        print("NovaDM native bridge registered.")
    elif "--unregister" in sys.argv:unregister()
    else:native_main()
