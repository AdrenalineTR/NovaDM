"""Launch NovaDM in a local, private Windows app window."""
import argparse, json, os, secrets, sys, threading, webbrowser, re, hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import subprocess
import time
import select
from engine import load_json, save_json
from engine import Manager, VERSION, system_language

HERE=Path(__file__).resolve().parent
from native_bridge import data_root, portable_base
DEFAULT_PORT=17839
EXTENSION_ORIGIN=re.compile(r"^(?:chrome|moz|opera|browser)-extension://[A-Za-z0-9-]+$")
DROP_TEXT = {
    "tr": ("Dosyayı buraya bırakın", "Klasörü buraya bırakın"),
    "en": ("Drop a file here", "Drop a folder here"),
    "de": ("Datei hier ablegen", "Ordner hier ablegen"),
    "fr": ("Déposez un fichier ici", "Déposez un dossier ici"),
    "es": ("Suelta un archivo aquí", "Suelta una carpeta aquí"),
    "it": ("Trascina qui un file", "Trascina qui una cartella"),
    "ru": ("Перетащите файл сюда", "Перетащите папку сюда"),
}

def initial_folder(value):
    if not isinstance(value,str) or not value or len(value)>32766 or "\x00" in value:
        return ""
    try:
        path=Path(value.strip().strip('"')).expanduser()
        if not path.is_absolute() or str(path).startswith(("\\\\.\\","\\\\?\\")):
            return ""
        # Missing download directories are not created until a job starts.
        for parent in (path, *path.parents):
            if parent.is_dir():
                return str(parent)
    except (OSError,RuntimeError,ValueError):
        pass
    return ""

def pick_path(target, mode, language="auto", initial=""):
    if target not in ('source','folder') or mode not in ('browse','drop'):
        raise ValueError('Geçersiz seçim.')
    if language == "auto":
        language = system_language()
    label = DROP_TEXT.get(language, DROP_TEXT["en"])[target=="folder"]
    start=initial_folder(initial) if target=="folder" and mode=="browse" else ""
    proc = subprocess.run([str(HERE/"NovaDMPicker.exe")], shell=False,
        env={**os.environ, "NOVA_PICK":target, "NOVA_MODE":mode, "NOVA_DROP_LABEL":label,
             "NOVA_INITIAL_FOLDER":start},
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=300)
    if proc.returncode:
        raise ValueError("Dosya seçici açılamadı.")
    return proc.stdout.decode("utf-16le")

class WindowsTray:
    """Own a hidden top-level window and its tray icon on one Win32 thread."""
    def __init__(self, sessions, url):
        self.sessions=sessions
        self.url=url
        self.available=False
        self.ready=threading.Event()
        self.stopping=threading.Event()
        self.thread=threading.Thread(target=self.run,daemon=True)

    def start(self):
        self.thread.start()
        self.ready.wait(3)

    def close(self):
        self.stopping.set()
        if self.available:
            self.post(self.hwnd,0x10,0,0)
        self.thread.join(2)

    def build_jobs(self,commands):
        manager=self.sessions.manager
        lang=manager.settings.get('language','auto')
        if lang=='auto': lang=system_language()
        pause,resume,folder={
            'tr':('Duraklat','Devam ettir','Klasörü aç'),
            'de':('Pausieren','Fortsetzen','Ordner öffnen'),
            'fr':('Suspendre','Reprendre','Ouvrir le dossier'),
            'es':('Pausar','Reanudar','Abrir carpeta'),
            'it':('Pausa','Riprendi','Apri cartella'),
            'ru':('Приостановить','Продолжить','Открыть папку')
        }.get(lang,('Pause','Resume','Open folder'))
        rows=[]
        with manager.lock:
            jobs=[j for j in manager.jobs if j['kind'] in ('file','media')]
            pending=[j for j in jobs if j['status'] not in ('Tamamlandı','Hata')]
            recent=[j for j in jobs if j['status'] in ('Tamamlandı','Hata')][:5]
            pending.sort(key=lambda j: j['status'] not in ('İndiriliyor','Dönüştürülüyor'))
            for j in (pending+recent)[:5]:
                items=[]
                def option(action,label):
                    i=10+len(commands)
                    commands[i]=(j['id'],action)
                    items.append((i,label))
                status=j['status']
                if status in ('Duraklatıldı','Hata'): option('resume',resume)
                elif status in ('Kuyrukta','İndiriliyor','Dönüştürülüyor'): option('pause',pause)
                option('open',folder)
                title=' '.join(j['name'].split())[:62].replace('&','&&')
                pct='…' if j.get('indeterminate') and status=='Dönüştürülüyor' else str(int(j.get('progress',0)))+'%'
                prefix={'Duraklatıldı':'Ⅱ ','Tamamlandı':'✓ ','Hata':'! '}.get(status,'')
                rows.append((prefix+pct+'  '+title,items))
            if not rows:
                commands[10]=(None,'open')
                rows.append(('NovaDM',[(10,folder)]))
        return rows

    def command(self,action,commands=None):
        if commands and action in commands:
            jid,cmd=commands[action]
            manager=self.sessions.manager
            if jid is None:
                from engine import open_folder
                folder=Path(manager.settings['folder'])
                folder.mkdir(exist_ok=True,parents=True)
                open_folder(folder)
            else: manager.action(jid,cmd)
            return
        if action==1: show_window(self.url)
        elif action==2: self.sessions.quit()

    def labels(self):
        lang=self.sessions.manager.settings.get('language','auto')
        if lang=='auto': lang=system_language()
        return {'tr':('NovaDM’yi aç','Çıkış'),'de':('Öffnen','Beenden'),
                'fr':('Ouvrir','Quitter'),'es':('Abrir','Salir'),
                'it':('Apri','Esci'),'ru':('Открыть','Выход')}.get(lang,('Open','Exit'))

    def run(self):
        try: self.pump()
        except Exception as exc:
            print('NovaDM tray:',exc,file=sys.stderr)
        finally:
            was_active=self.available
            self.available=False
            self.ready.set()
            if was_active and not self.stopping.is_set():
                self.sessions.expire_after(2.5)

    def pump(self):
        import ctypes as c
        from ctypes import wintypes as w
        user=c.WinDLL('user32',use_last_error=True)
        shell=c.WinDLL('shell32',use_last_error=True)
        H,U,P,S=c.c_void_p,w.UINT,c.c_ssize_t,w.LPCWSTR
        def bind(lib,name,result,*args):
            fn=getattr(lib,name)
            fn.restype=result
            fn.argtypes=args
            return fn
        class Icon(c.Structure):
            # NOTIFYICONDATAW V2, legacy mouse callback protocol.
            _fields_=[('size',U),('window',H),('id',U),('flags',U),('callback',U),
                      ('icon',H),('tip',c.c_wchar*128),('state',U),('mask',U),
                      ('info',c.c_wchar*256),('timeout',U),('title',c.c_wchar*64),('infoFlags',U)]
        notify=bind(shell,'Shell_NotifyIconW',w.BOOL,U,c.POINTER(Icon))
        create=bind(user,'CreateWindowExW',H,U,S,S,U,c.c_int,c.c_int,c.c_int,c.c_int,H,H,H,H)
        subclass=bind(user,'SetWindowLongPtrW',P,H,c.c_int,P)
        forward=bind(user,'CallWindowProcW',P,P,H,U,w.WPARAM,w.LPARAM)
        self.post=bind(user,'PostMessageW',w.BOOL,H,U,w.WPARAM,w.LPARAM)
        create_menu=bind(user,'CreatePopupMenu',H)
        append=bind(user,'AppendMenuW',w.BOOL,H,U,w.WPARAM,S)
        track=bind(user,'TrackPopupMenu',U,H,U,c.c_int,c.c_int,c.c_int,H,H)
        destroy_menu=bind(user,'DestroyMenu',w.BOOL,H)
        foreground=bind(user,'SetForegroundWindow',w.BOOL,H)
        restarted=bind(user,'RegisterWindowMessageW',U,S)('TaskbarCreated')
        load=bind(user,'LoadImageW',H,H,S,U,c.c_int,c.c_int,U)
        destroy=bind(user,'DestroyWindow',w.BOOL,H)
        free_icon=bind(user,'DestroyIcon',w.BOOL,H)
        get=bind(user,'GetMessageW',c.c_int,c.POINTER(w.MSG),H,U,U)
        dispatch=bind(user,'DispatchMessageW',P,c.POINTER(w.MSG))
        callback=0x8001
        @c.WINFUNCTYPE(P,H,U,w.WPARAM,w.LPARAM)
        def handle(hwnd,msg,wp,lp):
            if msg==callback:
                if lp==0x203: self.command(1)  # WM_LBUTTONDBLCLK
                elif lp==0x205:               # WM_RBUTTONUP
                    menu=create_menu()
                    if menu:
                        try:
                            show,quit_label=self.labels()
                            append(menu,0,1,show)
                            commands={}
                            for title,items in self.build_jobs(commands):
                                append(menu,0x800,0,None)
                                append(menu,0x1,0,title)
                                for i,label in items: append(menu,0,i,label)
                            append(menu,0x800,0,None)
                            append(menu,0,2,quit_label)
                            pos=w.POINT()
                            user.GetCursorPos(c.byref(pos))
                            foreground(hwnd)
                            action=track(menu,0x102,pos.x,pos.y,0,hwnd,None)
                            self.post(hwnd,0,0,0)
                            try: self.command(action,commands)
                            except (OSError,ValueError) as exc:
                                user.MessageBoxW(None,str(exc),"NovaDM",48)
                        finally: destroy_menu(menu)
                return 0
            if msg==restarted and restarted:
                if not notify(0,c.byref(icon)): user.PostQuitMessage(0)
                return 0
            if msg==0x10:
                user.PostQuitMessage(0)
                return 0
            return forward(previous,hwnd,msg,wp,lp)

        hwnd=self.hwnd=create(0,'STATIC','NovaDM tray',0,0,0,0,0,None,None,None,None)
        if not hwnd: raise c.WinError(c.get_last_error())
        icon=Icon(c.sizeof(Icon),hwnd,1,7,callback)
        previous=0
        try:
            icon.icon=load(None,str(HERE/'NovaDM-040.ico'),1,0,0,0x50)
            if not icon.icon: raise c.WinError(c.get_last_error())
            icon.tip='NovaDM · '+VERSION
            previous=subclass(hwnd,-4,c.cast(handle,H).value)
            if not previous or not notify(0,c.byref(icon)): raise OSError('Tray unavailable')
            self.available=True
            self.ready.set()
            message=w.MSG()
            while not self.stopping.is_set() and get(c.byref(message),None,0,0)>0:
                user.TranslateMessage(c.byref(message))
                dispatch(c.byref(message))
        finally:
            notify(2,c.byref(icon))
            if previous: subclass(hwnd,-4,previous)
            destroy(hwnd)
            if icon.icon: free_icon(icon.icon)

class WindowSessions:
    """Each UI holds a live HTTP response. No timers are needed in a minimized tab."""
    def __init__(self,server,manager):
        self.server=server
        self.manager=manager
        self.lock=threading.Lock()
        self.count=0
        self.timer=None
        self.tray=None

    def quit(self):
        self.manager.shutdown.set()
        self.server.shutdown()

    def keep_running(self):
        return self.tray is not None and self.tray.available

    def expire_after(self,seconds):
        with self.lock:
            if self.keep_running() or self.count or self.manager.shutdown.is_set(): return
            if self.timer: self.timer.cancel()
            def expire():
                with self.lock:
                    if self.timer is not timer or self.keep_running() or self.count or self.manager.shutdown.is_set(): return
                    self.manager.shutdown.set()
                self.server.shutdown()
            timer=threading.Timer(seconds,expire)
            timer.daemon=True
            self.timer=timer
            timer.start()

    def hold(self,handler):
        with self.lock:
            if self.timer: self.timer.cancel()
            self.timer=None
            self.count+=1
        try:
            handler.send_response(200)
            handler.send_header("Cache-Control","no-store")
            handler.send_header("Content-Type","application/octet-stream")
            handler.send_header("X-Content-Type-Options","nosniff")
            handler.send_header("Connection","close")
            handler.end_headers()
            handler.close_connection=True
            handler.connection.settimeout(3)
            while not self.manager.shutdown.is_set():
                handler.wfile.write(b".")
                if select.select([handler.connection],[],[],.75)[0]: break
        except OSError:
            pass
        finally:
            with self.lock:
                self.count-=1
            # Allow a page reload to reattach before closing the download engine.
            self.expire_after(2.5)

def make_server(manager, port=0):
    token=secrets.token_urlsafe(32)
    control=secrets.token_urlsafe(32)
    ticket_lock=threading.Lock()
    tickets={}
    def bootstrap():
        # The browser receives a local filename, never a credential in its URL.
        import tempfile
        nonce=secrets.token_urlsafe(32)
        with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",prefix="NovaDM-",suffix=".html",delete=False) as f:
            page=Path(f.name)
            f.write(f'<!doctype html><meta charset="utf-8"><meta name="referrer" content="no-referrer">'
                    f'<form method="post" action="{url}"><input type="hidden" name="ticket" value="{nonce}"></form>'
                    '<script>document.forms[0].submit()</script>')
        def expire():
            with ticket_lock: tickets.pop(nonce,None)
            try: page.unlink(missing_ok=True)
            except OSError: pass
        with ticket_lock: tickets[nonce]=(time.monotonic()+60,expire)
        timer=threading.Timer(60,expire)
        timer.daemon=True
        timer.start()
        return page.as_uri()
    def clear_tickets():
        with ticket_lock: pending=list(tickets.values())
        for _,expire in pending: expire()

    key_file=manager.root/"browser-pair.json"
    browser_key=load_json(key_file,{}).get("key","")
    if not isinstance(browser_key,str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}",browser_key):
        browser_key=secrets.token_urlsafe(32)
        save_json(key_file,{"key":browser_key})
    if os.name!="nt": key_file.chmod(0o600)
    pair_lock=threading.Lock()
    show_lock=threading.Lock()
    last_show=time.monotonic()
    def show_for_download(port):
        nonlocal last_show
        if os.name!="nt": return
        with show_lock:
            now=time.monotonic()
            if now-last_show<3: return
            last_show=now
        threading.Thread(target=show_window,args=(bootstrap,),daemon=True).start()
    def pairing(port):
        with pair_lock: return {"code":f"NDM1:{port}:{browser_key}"}
    def rotate(port):
        nonlocal browser_key
        with pair_lock:
            browser_key=secrets.token_urlsafe(32)
            save_json(key_file,{"key":browser_key})
            if os.name!="nt": key_file.chmod(0o600)
        return pairing(port)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def send(self,data,code=200,typ="application/json"):
            if not isinstance(data,bytes): data=json.dumps(data,ensure_ascii=False).encode()
            self.send_response(code); self.send_header("Content-Type",typ)
            self.send_header("Content-Length",str(len(data))); self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff"); self.send_header("Referrer-Policy","no-referrer")
            self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            if urlsplit(self.path).path.startswith("/extension/v1/"):
                origin=self.headers.get("Origin","")
                if EXTENSION_ORIGIN.fullmatch(origin):
                    self.send_header("Access-Control-Allow-Origin",origin)
                    self.send_header("Vary","Origin")
                    self.send_header("Access-Control-Allow-Methods","GET, POST, OPTIONS")
                    self.send_header("Access-Control-Allow-Headers","Content-Type, X-Nova-Extension-Key")
                    if self.headers.get("Access-Control-Request-Private-Network")=="true":
                        self.send_header("Access-Control-Allow-Private-Network","true")
            self.end_headers(); self.wfile.write(data)
        def valid_host(self):
            return self.headers.get("Host")==f"127.0.0.1:{self.server.server_port}"
        def authorized(self):
            return self.valid_host() and self.headers.get("X-Nova-Token")==token and self.headers.get("Origin",f"http://127.0.0.1:{self.server.server_port}")==f"http://127.0.0.1:{self.server.server_port}"
        def extension_authorized(self):
            origin=self.headers.get("Origin","")
            supplied=self.headers.get("X-Nova-Extension-Key","")
            with pair_lock:
                return self.valid_host() and (not origin or bool(EXTENSION_ORIGIN.fullmatch(origin))) and bool(re.fullmatch(r"[A-Za-z0-9_-]{43}",supplied)) and hmac.compare_digest(supplied,browser_key)
        def do_OPTIONS(self):
            path=urlsplit(self.path).path
            if self.valid_host() and path in ("/extension/v1/status","/extension/v1/enqueue","/extension/v1/job","/extension/v1/control") and EXTENSION_ORIGIN.fullmatch(self.headers.get("Origin","")):
                return self.send(b"",204)
            return self.send({"error":"Erişim engellendi"},403)
        def read_json(self):
            length=int(self.headers.get("Content-Length","0"))
            if length<0 or length>65536: raise ValueError("İstek boyutu geçersiz.")
            data=json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(data,dict): raise ValueError("Geçersiz istek.")
            return data
        def do_GET(self):
            if not self.valid_host(): return self.send({"error":"Host denied"},403)
            path=urlsplit(self.path).path
            if path=="/":
                return self.send((HERE/"index.html").read_bytes(),typ="text/html; charset=utf-8")
            if path=="/logo.png": return self.send((HERE/"logo.png").read_bytes(),typ="image/png")
            if path in ("/app.js","/lang.js","/style.css"):
                return self.send((HERE/path[1:]).read_bytes(),typ="text/javascript; charset=utf-8" if path.endswith(".js") else "text/css; charset=utf-8")
            if path=="/api/window" and self.authorized():
                return self.server.windows.hold(self)
            if path=="/api/state" and self.authorized(): return self.send(manager.snapshot())
            if path=="/api/browser-pair" and self.authorized(): return self.send(pairing(self.server.server_port))
            if path=="/extension/v1/status":
                if not self.extension_authorized(): return self.send({"error":"Eşleştirme kodu geçersiz."},403)
                return self.send({"ok":True,"version":VERSION,"media_ready":bool(manager.tool("yt-dlp") and manager.tool("ffmpeg") and manager.tool("ffprobe"))})
            return self.send({"error":"Bulunamadı"},404)
        def do_POST(self):
            path=urlsplit(self.path).path
            if path=="/" and self.valid_host():
                try:
                    n=int(self.headers.get("Content-Length","0"))
                    if not 0<n<256:raise ValueError()
                    ticket=parse_qs(self.rfile.read(n).decode("ascii")).get("ticket",[""])[0]
                except (ValueError,UnicodeError):ticket=""
                with ticket_lock: record=tickets.pop(ticket,None)
                if record:record[1]()
                if not record or time.monotonic()>record[0]:
                    return self.send({"error":"NovaDM uygulamasını yeniden açın."},403)
                page=(HERE/"index.html").read_bytes().replace(b"<head>",b'<head><meta name="nova-session" content="'+token.encode()+b'">',1)
                return self.send(page,typ="text/html; charset=utf-8")
            if path in ("/api/open","/api/quit") and self.valid_host() and not self.headers.get("Origin") and hmac.compare_digest(self.headers.get("X-Nova-Control","").encode(),control.encode()):
                if path=="/api/open":
                    threading.Thread(target=show_window,args=(bootstrap,),daemon=True).start()
                else: threading.Thread(target=self.server.shutdown,daemon=True).start()
                return self.send({"ok":True})
            if path=="/extension/v1/control":
                if not self.extension_authorized(): return self.send({"error":"Eşleştirme kodu geçersiz."},403)
                try:
                    body=self.read_json()
                    jid=str(body.get("id",""))
                    action=body.get("action")
                    if action not in ("pause","resume","open"):return self.send({"error":"Geçersiz işlem."},400)
                    with manager.lock:
                        manager.browser_job_status(jid)
                        manager.action(jid,action)
                        result=manager.browser_job_status(jid)
                    return self.send(result)
                except ValueError as ex:return self.send({"error":str(ex)},400)
                except OSError:return self.send({"error":"İşlem başarısız."},500)
            if path=="/extension/v1/job":
                if not self.extension_authorized(): return self.send({"error":"Eşleştirme kodu geçersiz."},403)
                try: return self.send(manager.browser_job_status(str(self.read_json().get("id",""))))
                except ValueError as ex: return self.send({"error":str(ex)},404)
            if path=="/extension/v1/enqueue":
                if not self.extension_authorized(): return self.send({"error":"Eşleştirme kodu geçersiz."},403)
                try:
                    data=self.read_json()
                    kind=data.get("kind")
                    if kind not in ("file","media"): raise ValueError("Tarayıcı yalnızca dosya ve medya işi gönderebilir.")
                    u=urlsplit(str(data.get("url","")))
                    if u.scheme not in ("http","https") or not u.hostname or u.username or u.password:
                        raise ValueError("Geçerli bir HTTP(S) medya bağlantısı gir.")
                    if kind=="media" and not (manager.tool("yt-dlp") and manager.tool("ffmpeg") and manager.tool("ffprobe")):
                        return self.send({"error":"NovaDM Modüller bölümünden yt-dlp ve FFmpeg kur."},409)
                    # Whitelist fields; the browser cannot choose disk paths, run tools or access jobs.
                    job={k:data[k] for k in ("kind","url","mode","quality","audio_format") if k in data}
                    result=manager.add_browser(job,force=data.get("force") is True)
                    show_for_download(self.server.server_port)
                    return self.send(result,200 if result.get("duplicate") else 201)
                except Exception as ex: return self.send({"error":str(ex)},400)
            if not self.authorized(): return self.send({"error":"Erişim engellendi"},403)
            try:
                data=self.read_json()
                if path=="/api/add": result=manager.add(data)
                elif path=="/api/pick": result={"path":pick_path(data.get("target"), data.get("mode"), manager.settings.get("language","auto"), data.get("initial",""))}
                elif path=="/api/browser-reset": result=rotate(self.server.server_port)
                elif path=="/api/action": manager.action(data["id"],data["action"]); result={"ok":True}
                elif path=="/api/settings": manager.settings_update(data); result={"ok":True}
                elif path=="/api/tools": manager.start_tool(data["action"]); result={"ok":True}
                elif path=="/api/core-check": manager.core.start(); result={"ok":True}
                elif path=="/api/core-install":
                    with manager.lock:
                        manager.core.install(); manager.shutdown.set()
                    result={"ok":True}; threading.Thread(target=self.server.shutdown,daemon=True).start()
                elif path=="/api/quit":
                    result={"ok":True}
                    threading.Thread(target=self.server.shutdown,daemon=True).start()
                else: return self.send({"error":"Bulunamadı"},404)
                self.send(result)
            except Exception as ex: self.send({"error":str(ex)},400)
    server=ThreadingHTTPServer(("127.0.0.1",port),Handler)
    server.windows=WindowSessions(server,manager)
    url=f"http://127.0.0.1:{server.server_port}/"
    server.bootstrap=bootstrap
    server.clear_tickets=clear_tickets
    server.control=control
    server.ui_token=token
    return server,url

def launch(url):
    if os.name=="nt":
        for base in (os.environ.get("ProgramFiles(x86)"),os.environ.get("ProgramFiles"),os.environ.get("LOCALAPPDATA")):
            if not base: continue
            for rel in ("Google/Chrome/Application/chrome.exe","Opera/launcher.exe","Opera GX/launcher.exe","Yandex/YandexBrowser/Application/browser.exe"):
                path=Path(base)/rel
                if path.is_file():
                    subprocess.Popen([str(path),"--app="+url,"--window-size=1280,850"])
                    return
            firefox=Path(base)/"Mozilla Firefox/firefox.exe"
            if firefox.is_file():
                subprocess.Popen([str(firefox),"-new-window",url])
                return
        import ctypes
        ctypes.windll.user32.MessageBoxW(0,"NovaDM çalışıyor. Adresi Chrome, Firefox, Opera veya Yandex ile aç:\n"+url,"NovaDM",0)
        return
    webbrowser.open(url)

def show_window(url):
    """Restore the existing NovaDM browser-app window or open it when closed."""
    if os.name=="nt":
        try:
            import ctypes
            from ctypes import wintypes
            user32=ctypes.windll.user32
            user32.IsWindowVisible.argtypes=[wintypes.HWND]
            user32.GetWindowTextLengthW.argtypes=[wintypes.HWND]
            user32.GetWindowTextW.argtypes=[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
            user32.IsIconic.argtypes=[wintypes.HWND]
            user32.ShowWindow.argtypes=[wintypes.HWND,ctypes.c_int]
            user32.SetForegroundWindow.argtypes=[wintypes.HWND]
            matches=[]
            callback_type=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
            @callback_type
            def visitor(hwnd,lparam):
                if user32.IsWindowVisible(hwnd):
                    length=user32.GetWindowTextLengthW(hwnd)
                    buf=ctypes.create_unicode_buffer(length+1)
                    user32.GetWindowTextW(hwnd,buf,len(buf))
                    if buf.value in (f"NovaDM · {VERSION}",f"NovaDM · {VERSION} — Mozilla Firefox",f"NovaDM · {VERSION} - Mozilla Firefox",f"NovaDM · {VERSION} - Google Chrome"):
                        matches.append(hwnd)
                return True
            user32.EnumWindows(visitor,0)
            if matches:
                hwnd=matches[0]
                if user32.IsIconic(hwnd):user32.ShowWindow(hwnd,9)
                else:user32.ShowWindow(hwnd,5)
                user32.SetForegroundWindow(hwnd)
                return
        except Exception: pass
    launch(url() if callable(url) else url)

def acquire_instance(root):
    root.mkdir(parents=True,exist_ok=True)
    f=(root/"instance.lock").open("a+b")
    if f.tell()==0: f.write(b"0");f.flush()
    f.seek(0)
    try:
        if os.name=="nt":
            import msvcrt
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        return f
    except OSError:
        f.close();return None

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--no-browser",action="store_true"); p.add_argument("--port",type=int,default=DEFAULT_PORT); p.add_argument("--data",type=Path)
    p.add_argument("--protocol-open",default="")
    args=p.parse_args(); root=args.data or data_root()
    if (HERE/".maintenance").exists():return
    if args.protocol_open and args.protocol_open.lower().rstrip("/")!="novadm://open":return
    portable=portable_base() if not args.data else None
    try:
        lock=acquire_instance(root)
        if portable and lock:
            import tempfile
            with tempfile.TemporaryFile(dir=root): pass
    except OSError:
        if os.name!="nt": raise
        import ctypes
        ctypes.windll.user32.MessageBoxW(0,"NovaDM veri klasörüne yazamıyor. Boş alanı ve yazma iznini kontrol et.\n"+str(root),"NovaDM",16)
        return
    if lock is None:
        if not args.no_browser:
            from native_bridge import request_control
            request_control(root,"open")
        return
    if not portable and os.name=="nt" and getattr(sys,"frozen",False):
        try:
            from native_bridge import register
            app=Path(sys.executable).resolve()
            host=app.with_name("NovaDMBridge.exe")
            if host.is_file():register(app,host,root)
        except Exception: pass
    manager=Manager(root,portable=portable)
    if os.name=="nt" and (HERE/"installed.flag").is_file() and not args.data:
        threading.Thread(target=manager.prepare_media,daemon=True).start()
    try: server,url=make_server(manager,args.port)
    except OSError: server,url=make_server(manager,0)
    save_json(root/"instance.json",{"url":url})
    import tempfile
    control_file=root/"control.json"
    with tempfile.NamedTemporaryFile(mode="w",dir=root,delete=False) as f:
        json.dump({"key":server.control},f)
    os.replace(f.name,control_file)
    if args.no_browser:
        print(url,flush=True)
        print(server.bootstrap(),flush=True)
    else:
        if os.name=="nt":
            server.windows.tray=WindowsTray(server.windows,server.bootstrap)
            server.windows.tray.start()
        server.windows.expire_after(60)
        threading.Thread(target=launch,args=(server.bootstrap(),),daemon=True).start()
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally:
        manager.shutdown.set()
        if server.windows.tray: server.windows.tray.close()
        server.clear_tickets()
        control_file.unlink(missing_ok=True)
        server.server_close()
        try:
            manager.close()
        finally:
            (root/"instance.json").unlink(missing_ok=True)
            lock.close()
if __name__=="__main__": main()
