"""NovaDM local download and conversion engine (Python standard library)."""
import concurrent.futures as cf
from collections import deque
import hashlib
import http.client
from email.utils import parsedate_to_datetime
import json
import os
import re
import shutil
import signal
import socket
from contextlib import contextmanager
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from pathlib import Path

VERSION = "0.4.15"
REPO = "AdrenalineTR/NovaDM"
UA = "NovaDM/" + VERSION
CHUNK = 128 * 1024
ERROR_LIMIT = 1200
PROGRESS_MARKER = "NDM_PROGRESS"
ACTIVE = {"İndiriliyor", "Dönüştürülüyor"}
TERMINAL = {"Tamamlandı", "Hata", "İptal"}
WINDOWS = os.name == "nt"
VIDEO_QUALITIES = ("2160","1440","1080","720","480","360","240","144")
AUDIO_QUALITIES = ("320","256","192","128","96")
LOSSLESS_AUDIO = {"wav","flac","alac"}
LOSSY_AUDIO = {"mp3","aac","m4a","opus"}
AUDIO_FORMATS = {"original",*LOSSLESS_AUDIO,*LOSSY_AUDIO}
MEDIA_EXTENSIONS = {".mp3",".wav",".m4a",".flac",".opus",".mp4",".mkv",".webm",".aac",".ogg",".mka",".weba",".mov",".aiff",".alac",".wma",".mpg",".mpeg",".ts",".avi",".m4v"}

def normalize_media(mode, quality, audio_format):
    if mode=="video":
        if quality not in VIDEO_QUALITIES: raise ValueError("Video çözünürlüğü en fazla 2160p olabilir.")
        return quality,"mp3"
    if mode!="audio" or audio_format not in AUDIO_FORMATS: raise ValueError("Geçersiz medya biçimi.")
    if audio_format=="original" or audio_format in LOSSLESS_AUDIO: return "source",audio_format
    if quality not in AUDIO_QUALITIES: raise ValueError("Ses bit hızı en fazla 320 kbps olabilir.")
    return quality,audio_format

def media_download_options(mode,quality,audio_format):
    if mode=="audio":
        if audio_format in {"original","alac"}: return ["-f","bestaudio/best"]
        opts=["-f","bestaudio/best","-x","--audio-format",audio_format]
        if audio_format in LOSSY_AUDIO: opts+=["--audio-quality",quality+"K"]
        return opts
    # Prefer compatible formats below the selected cap. Sources with no matching size
    # can be downloaded and scaled afterwards; the final file is always verified.
    q=quality
    if q in ("1440","2160"):
        # Rank by height before codec so a 1080p AVC stream cannot hide UHD VP9/AV1.
        fmt=f"bv*[height<={q}]+ba/b[height<={q}]/bv*+ba/best"
        return ["-f",fmt,"-S","height","--merge-output-format","mkv"]
    fmt=f"bv*[vcodec^=avc1][height<={q}]+ba[ext=m4a]/b[ext=mp4][height<={q}]/bv*[height<={q}]+ba/b[height<={q}]/bv*+ba/best"
    return ["-f",fmt,"--merge-output-format","mkv"]


VIDEO_RETRY_DELAYS = (2, 5)
TRANSIENT_HTTP = {408, 429, 500, 502, 503, 504}

def transient_video_error(error):
    """Only retry recognized transport failures. Ignore stale progress and warnings."""
    if isinstance(error, urllib.error.HTTPError):
        return error.code in TRANSIENT_HTTP
    if isinstance(error, (TimeoutError,ConnectionError,http.client.IncompleteRead)):
        return True
    if isinstance(error, socket.gaierror):
        return error.errno == socket.EAI_AGAIN
    if isinstance(error, urllib.error.URLError):
        return transient_video_error(error.reason)
    lines = str(error).lower().splitlines()
    # yt-dlp can emit a standalone ERROR: followed by the downloader detail.
    first = next((i for i in reversed(range(len(lines))) if lines[i].startswith("error:")), -1)
    text = " ".join(lines[first:])
    if any(s in text for s in ("postprocessing", "certificate verify failed", "unsupported url",
              "permission denied", "private video", "login required", "sign in", "no space left",
              "requested format is not available", "copyright", "invalid url", "drm protected")):
        return False
    status = re.search(r"\bhttp(?:/\d(?:\.\d)?| error| status(?: code)?)?[: ]+(\d{3})\b",text)
    if status:
        return int(status[1]) in TRANSIENT_HTTP
    return any(s in text for s in (
        "timed out", "read timeout", "connect timeout", "connection reset", "connection refused",
        "connection aborted", "temporary failure in name resolution", "network is unreachable",
        "remote end closed connection", "incompleteread(", "connection broken",
        "winerror 10054", "winerror 10060", "winerror 10061", "winerror 10053"))

def request(url, headers=None, timeout=25):
    if urllib.parse.urlsplit(url).scheme not in ("http", "https"):
        raise ValueError("Yalnızca HTTP ve HTTPS adresleri destekleniyor.")
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity", **(headers or {})}), timeout=timeout)

def safe_name(value):
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", str(value)).strip(" .")
    if not value or value.lower().split(".")[0] in {"con","prn","aux","nul",*[f"com{i}" for i in range(1,10)],*[f"lpt{i}" for i in range(1,10)]}:
        value = "_" + (value or "download")
    # Windows counts UTF-16 code units. Keep a conventional suffix intact.
    suffix = Path(value).suffix
    if len(suffix.encode("utf-16-le")) > 128:
        suffix = ""
    stem = value.removesuffix(suffix)
    budget = 360 - len(suffix.encode("utf-16-le"))
    return stem.encode("utf-16-le")[:budget].decode("utf-16-le", "ignore").rstrip(" .") + suffix

def unique_path(directory, name):
    target = Path(directory)/safe_name(name)
    base, ext = target.stem, target.suffix
    n = 1
    while target.exists():
        target = Path(directory)/f"{base} ({n}){ext}"
        n += 1
    return target

def load_json(path, fallback):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return fallback

def save_json(path, obj):
    tmp = Path(str(path)+".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)

def system_language():
    if WINDOWS:
        try:
            import ctypes,locale
            return locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage(),"en").split("_")[0]
        except Exception:pass
    return os.environ.get("LANG","en").split("_")[0]

INSTALL_LANGUAGE = Path(__file__).resolve().with_name("setup-language.txt")
INSTALL_CODES = {"1055":"tr", "1033":"en", "1031":"de", "1036":"fr",
                 "1034":"es", "3082":"es", "1040":"it", "1049":"ru"}

def installation_language():
    try:
        code = INSTALL_LANGUAGE.read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return "auto"
    return INSTALL_CODES.get(code, "auto")

def defaults():
    return {"language":"auto","folder": str(Path.home()/"Downloads"/"NovaDM"), "parallel": 8, "queue": 3, "speed": 0, "auto_update": True, "release_repo":REPO, "auto_core":True}

class Paused(Exception): pass
class RangeError(Exception): pass

def rate_limit_delay(error):
    value = error.headers.get("Retry-After", "").strip()
    if value.isdigit():
        return int(value)
    try:
        return max(0, parsedate_to_datetime(value).timestamp() - time.time())
    except (ValueError, TypeError, OverflowError):
        return 1

class Limiter:
    def __init__(self, kbps, stop):
        self.bytes_per_sec = kbps*1024
        self.stop = stop
        self.lock = threading.Lock()
        self.next = time.monotonic()
    def wait(self, n):
        if self.bytes_per_sec <= 0: return
        with self.lock:
            now = time.monotonic()
            self.next = max(now, self.next)+n/self.bytes_per_sec
            delay = self.next-now
        if self.stop.wait(delay): raise Paused()

class Manager:
    def __init__(self, root, start=True, portable=None):
        self.portable=Path(portable).resolve() if portable else None
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.parts = self.root/"parts"; self.parts.mkdir(exist_ok=True)
        self.tools = self.root/"tools"; self.tools.mkdir(exist_ok=True)
        self.lock = threading.RLock()
        self.recovery_notice = ""
        self._saved_jobs = None
        self.jobs = self.load_jobs()
        stored = load_json(self.root/"settings.json", {})
        self.settings = defaults()
        if not self.portable and "language" not in stored:
            self.settings["language"] = installation_language()
        self.settings.update(stored)
        self.settings["release_repo"]=REPO
        if self.portable:
            stored=load_json(self.root/"settings.json", {})
            self.settings["folder"]=stored.get("folder") or str(self.portable/"Indirilenler")
            for item in [self.settings,*self.jobs]:
                for key in ("folder","source","output"):
                    value=item.get(key)
                    if value and value.startswith("@USB/"):
                        dest=(self.portable/value[5:]).resolve()
                        if not dest.is_relative_to(self.portable): raise ValueError("Geçersiz USB yolu")
                        item[key]=str(dest)
        self.running = {}
        self.sockets = set()
        self.shutdown = threading.Event()
        self.tool_lock = threading.Lock()
        self.storage_error = ""
        self.tool_status = ""
        from updater import CoreUpdater
        self.core=CoreUpdater(self)
        self.last_update = float(load_json(self.root/"update.json", {}).get("last", 0))
        for job in self.jobs:
            if job["status"] in ACTIVE or job["status"] == "Durduruluyor":
                job["status"] = "Duraklatıldı"
                job["speed"] = 0
        if start:
            threading.Thread(target=self.scheduler, daemon=True).start()

    def stored_paths(self,item):
        if not self.portable: return item
        result=dict(item)
        for key in ("folder","source","output"):
            if item.get(key):
                path=Path(item[key])
                if path.is_relative_to(self.portable):
                    result[key]="@USB/"+path.relative_to(self.portable).as_posix()
        return result

    def load_jobs(self):
        # An unreadable file (e.g. permissions) is not the same as a missing file.
        for filename in ("jobs.json", "jobs.json.bak"):
            path = self.root / filename
            try:
                jobs = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(jobs, list) or not all(
                    isinstance(job, dict) and isinstance(job.get("status"), str)
                    for job in jobs
                ):
                    raise ValueError("Invalid queue")
            except FileNotFoundError:
                continue
            except ValueError:
                damaged = self.root / (filename + ".corrupt-" + uuid.uuid4().hex)
                os.replace(path, damaged)
                self.recovery_notice = "Bozuk kuyruk korundu. Yedek bulunamadı."
                continue
            if filename.endswith(".bak"):
                self.recovery_notice = "Kuyruk yedekten geri yüklendi."
            return jobs
        return []

    def checkpoint(self):
        # A transient file lock must not kill the scheduler or discard in-memory jobs.
        with self.lock:
            try:
                self.persist()
            except OSError as exc:
                self.storage_error = f"Kuyruk kaydedilemedi, yeniden denenecek: {exc}"
                return False
            self.storage_error = ""
            return True

    def persist(self):
        with self.lock:
            jobs = [dict(self.stored_paths(j)) for j in self.jobs]
            if jobs == self._saved_jobs:
                return
            save_json(self.root/"jobs.json", jobs)
            # Only mirror a successfully serialized, complete snapshot.
            save_json(self.root/"jobs.json.bak", jobs)
            self._saved_jobs = jobs
    def update(self, job, **values):
        with self.lock: job.update(values)
    def settings_update(self, data):
        with self.lock:
            folder = str(data.get("folder", self.settings["folder"])).strip()
            if not folder: raise ValueError("Klasör boş olamaz.")
            folder = str(Path(folder).expanduser().resolve())
            language=data.get("language",self.settings.get("language","auto"))
            if language not in ("auto","tr","en","de","fr","es","it","ru"):raise ValueError("Invalid language")
            self.settings.update(language=language,folder=folder, parallel=max(1,min(16,int(data.get("parallel",8)))),
              queue=max(1,min(8,int(data.get("queue",3)))), speed=max(0,min(1000000,int(data.get("speed",0)))),
              auto_update=bool(data.get("auto_update",True)), release_repo=REPO, auto_core=bool(data.get("auto_core",True)))
            save_json(self.root/"settings.json", self.stored_paths(self.settings))
    def snapshot(self):
        with self.lock:
            return {"systemLanguage":system_language(),"jobs": [dict(j) for j in self.jobs], "settings": dict(self.settings),
             "tools":{"yt-dlp":bool(self.tool("yt-dlp")), "ffmpeg":bool(self.tool("ffmpeg")), "deno":bool(self.tool("deno")), "status":self.storage_error or self.recovery_notice or self.tool_status}, "version":VERSION, "core":{"status":self.core.status,"ready":bool(self.core.ready)}}
    def add(self, data):
        kind = data.get("kind","file")
        if kind not in ("file","media","convert","rename"): raise ValueError("Geçersiz işlem.")
        url = str(data.get("url","")).strip()
        if kind in ("file","media"):
            p = urllib.parse.urlsplit(url)
            if p.scheme not in ("https","http") or not p.netloc: raise ValueError("Geçerli bir HTTP(S) bağlantısı gir.")
            name = safe_name(urllib.parse.unquote(p.path.rsplit("/",1)[-1]) or p.hostname)
        else:
            source = Path(str(data.get("source","")).strip().strip('"')).expanduser()
            if not source.is_file(): raise ValueError("Kaynak dosya bulunamadı.")
            source = source.resolve()
            name = source.name
        folder = str(data.get("folder") or self.settings["folder"]).strip().strip('"')
        folder = str(Path(folder).expanduser().resolve())
        ext = str(data.get("ext","")).strip().lower().lstrip(".")
        if kind == "rename" and not re.fullmatch(r"[a-z0-9]{1,12}",ext): raise ValueError("Geçerli uzantı gir.")
        if kind == "convert" and ext not in {"mp3","wav","flac","aac","m4a","ogg","mp4","mkv","webm","mov","avi","gif","png","jpg","webp"}:
            raise ValueError("Desteklenen dönüşüm biçimini seç.")
        mode = data.get("mode","video")
        quality = str(data.get("quality","320" if mode=="audio" else "1080"))
        audio_format = str(data.get("audio_format","original" if mode=="audio" else "mp3"))
        if kind=="media":
            quality,audio_format=normalize_media(mode,quality,audio_format)
        if kind=="convert":
            quality=str(data.get("quality","source"))
            if quality!="source" and (ext not in {"mp4","mkv","webm","mov","avi"} or quality not in VIDEO_QUALITIES):
                raise ValueError("Geçersiz video çözünürlüğü.")
        job = {"id":uuid.uuid4().hex,"kind":kind,"url":url,"name":name,"folder":folder,
          "source":str(source) if kind in ("rename","convert") else "", "ext":ext,
          "mode":mode,"quality":quality,"audio_format":audio_format,"playlist":bool(data.get("playlist",False)),
          "status":"Kuyrukta","progress":0,"size":0,"done":0,"speed":0,"message":"","output":"",
          "created":time.time(),"parallel":self.settings["parallel"],"limit":self.settings["speed"]}
        if kind=="convert": job["video_cap"]=quality
        with self.lock:
            self.jobs.insert(0,job); self.checkpoint()
        return dict(job)
    @staticmethod
    def browser_job_key(job):
        url=urllib.parse.urlsplit(str(job.get("url","")))
        canonical=urllib.parse.urlunsplit((url.scheme.lower(),url.netloc.lower(),url.path,url.query,""))
        key=(job.get("kind"),canonical)
        if job.get("kind")=="media":
            mode=job.get("mode","video")
            fmt=job.get("audio_format","mp3")
            quality=job.get("quality","1080")
            try: quality,fmt=normalize_media(mode,quality,fmt)
            except ValueError: pass
            key+=(mode,quality,fmt)
        return key
    def add_browser(self,data,force=False):
        kind=data.get("kind")
        if kind not in ("file","media"): raise ValueError("Geçersiz tarayıcı işlemi.")
        if kind=="media":
            mode=data.get("mode","video")
            fmt=data.get("audio_format","original" if mode=="audio" else "mp3")
            quality=str(data.get("quality","320" if mode=="audio" else "1080"))
            quality,fmt=normalize_media(mode,quality,fmt)
            data={**data,"mode":mode,"quality":quality,"audio_format":fmt}
        with self.lock:
            key=self.browser_job_key(data)
            matches=[j for j in self.jobs if self.browser_job_key(j)==key]
            active=next((j for j in matches if j["status"] in ACTIVE|{"Kuyrukta","Durduruluyor"}),None)
            existing=active
            if not existing and not force:
                existing=next((j for j in matches if j["status"]=="Tamamlandı" and j.get("output") and Path(j["output"]).is_file()),None)
            if existing:
                existing["browser_access"]=True;self.checkpoint()
                return self.browser_job_status(existing["id"],duplicate=True)
            job=self.add(data)
            original=next(x for x in self.jobs if x["id"]==job["id"])
            original["browser_access"]=True;self.checkpoint()
            return self.browser_job_status(job["id"])
    def browser_job_status(self,jid,duplicate=False):
        with self.lock:
            j=next((x for x in self.jobs if x["id"]==jid and x.get("browser_access")),None)
            if not j: raise ValueError("İndirme bulunamadı.")
            return {"ok":True,"id":j["id"],"name":j["name"],"status":j["status"],
              "progress":round(max(0,min(100,float(j.get("progress",0) or 0))),1),
              "speed":max(0,float(j.get("speed",0) or 0)),"size":max(0,int(j.get("size",0) or 0)),
              "done":max(0,int(j.get("done",0) or 0)),"duplicate":duplicate,"indeterminate":bool(j.get("indeterminate") and j["status"]=="Dönüştürülüyor")}
    def action(self, jid, action):
        with self.lock:
            j = next((j for j in self.jobs if j["id"]==jid),None)
            if not j: raise ValueError("İş bulunamadı.")
            if action=="pause":
                if j["status"]=="Kuyrukta": j["status"]="Duraklatıldı"
                elif jid in self.running and j["status"] in ACTIVE:
                    if j["kind"]=="rename": raise ValueError("Bu işlem kısa sürede tamamlanır.")
                    j["status"]="Durduruluyor"; self.running[jid].set()
            elif action=="resume":
                if j["status"] in {"Duraklatıldı","Hata"}:
                    j.update(status="Kuyrukta",message="",speed=0)
            elif action=="remove":
                if jid in self.running: raise ValueError("Önce işlemi duraklat.")
                self.jobs.remove(j)
                shutil.rmtree(self.parts/jid,ignore_errors=True)
            elif action=="open":
                path=Path(j["output"] or j["folder"])
                if not j["output"]:
                    path.mkdir(exist_ok=True,parents=True)
                elif not path.is_dir(): path=path.parent
                if not path.is_dir(): raise ValueError("Klasör henüz oluşturulmadı.")
                open_folder(path)
                return
            else: raise ValueError("Geçersiz işlem.")
            self.checkpoint()
    def scheduler(self):
        last_save = 0
        while not self.shutdown.wait(.25):
            with self.lock:
                available = self.settings["queue"] - len(self.running)
                for j in sorted(self.jobs, key=lambda j:j["created"]):
                    if available<=0: break
                    if j["kind"] in ("media","convert") and self.tool_lock.locked(): continue
                    if j["status"]=="Kuyrukta":
                        stop=threading.Event(); self.running[j["id"]]=stop
                        j.update(status="Dönüştürülüyor" if j["kind"] in ("convert","rename") else "İndiriliyor",message="",speed=0)
                        threading.Thread(target=self.run, args=(j,stop), daemon=True).start()
                        available-=1
                if time.monotonic()-last_save>2:
                    self.checkpoint(); last_save=time.monotonic()
                if self.settings["auto_update"] and (self.tools/("yt-dlp.exe" if WINDOWS else "yt-dlp")).is_file() and time.time()-self.last_update>86400 and not self.running and not self.tool_lock.locked():
                    self.last_update=time.time()
                    try:
                        save_json(self.root/"update.json",{"last":self.last_update})
                    except OSError as exc:
                        self.tool_status = f"Güncelleme zamanı kaydedilemedi: {exc}"
                    threading.Thread(target=self.tool_job,args=("update",),daemon=True).start()
                if self.settings.get("auto_core") and self.settings.get("release_repo") and time.time()-self.core.last>86400 and not self.running:
                    self.core.start()
    @contextmanager
    def transfer(self,*args,**kwargs):
        # urllib responses may block inside read() after the last UI closes.
        if self.shutdown.is_set(): raise Paused()
        with request(*args,**kwargs) as response:
            sock=getattr(getattr(getattr(response,"fp",None),"raw",None),"_sock",None)
            with self.lock:
                if self.shutdown.is_set(): raise Paused()
                if sock is not None:self.sockets.add(sock)
            try:
                yield response
            finally:
                with self.lock:self.sockets.discard(sock)

    def close(self):
        self.shutdown.set()
        with self.lock:
            for stop in self.running.values(): stop.set()
            sockets=list(self.sockets)
        for sock in sockets:
            try:sock.shutdown(socket.SHUT_RDWR)
            except OSError:pass
        deadline=time.monotonic()+8
        while (self.running or self.tool_lock.locked()) and time.monotonic()<deadline:
            time.sleep(.05)
        self.checkpoint()
    def run(self,j,stop):
        try:
            Path(j["folder"]).mkdir(parents=True,exist_ok=True)
            if j["kind"]=="file": self.download(j,stop)
            elif j["kind"]=="media": self.media(j,stop)
            else: self.convert(j,stop)
            self.update(j,status="Tamamlandı",progress=100,speed=0,message="")
        except Paused:
            self.update(j,status="Duraklatıldı",speed=0,message="İşlem duraklatıldı.")
        except Exception as ex:
            if stop.is_set(): self.update(j,status="Duraklatıldı",speed=0,message="İşlem duraklatıldı.")
            else: self.update(j,status="Hata",speed=0,message=str(ex)[-ERROR_LIMIT:])
        finally:
            with self.lock:
                self.running.pop(j["id"],None); self.checkpoint()
    def probe(self,url):
        try:
            with self.transfer(url,{"Range":"bytes=0-0"}) as r:
                m=re.fullmatch(r"bytes 0-0/(\d+)",r.headers.get("Content-Range",""))
                total=int(m.group(1)) if r.status==206 and m else int(r.headers.get("Content-Length","0") or 0) if r.status==200 else 0
                etag=r.headers.get("ETag","")
                validator=etag if etag and not etag.startswith("W/") else r.headers.get("Last-Modified","")
                filename=r.headers.get_filename() or urllib.parse.unquote(urllib.parse.urlsplit(r.geturl()).path.rsplit("/",1)[-1])
                return total, bool(r.status==206 and m and validator), validator, safe_name(filename) if filename else None
        except urllib.error.HTTPError as e:
            if e.code not in (400,405,416,501): raise
            with self.transfer(url) as r:
                return int(r.headers.get("Content-Length","0") or 0),False,"",r.headers.get_filename()
    def download(self,j,stop):
        total,ranged,validator,name=self.probe(j["url"])
        if stop.is_set(): raise Paused()
        self.update(j,size=total,name=name or j["name"],done=0,progress=0)
        root=self.parts/j["id"]; root.mkdir(exist_ok=True)
        limiter=Limiter(j["limit"],stop)
        if ranged and total and not (root/"single.part").exists():
            count=min(j["parallel"],max(1,(total+1024*1024-1)//(1024*1024)))
            meta={"size":total,"validator":validator,"count":count,"url":j["url"]}
            old=load_json(root/"meta.json",{})
            if old!=meta:
                for p in root.glob("*.part"): p.unlink()
            save_json(root/"meta.json",meta)
            try:
                self.ranged(j,stop,root,total,count,validator,limiter)
            except RangeError:
                if stop.is_set(): raise Paused()
                for p in root.glob("*.part"): p.unlink()
                self.single(j,stop,root,total,limiter)
        else:
            self.single(j,stop,root,total,limiter)
        shutil.rmtree(root,ignore_errors=True)
    def progress(self,j,total,done,start,initial):
        self.update(j,size=total,done=done,progress=min(99.9,done*100/total) if total else 0,
            speed=max(0,(done-initial)/max(.1,time.monotonic()-start)))
    def ranged(self,j,stop,root,total,count,validator,limiter):
        bounds=[(i*total//count, (i+1)*total//count-1) for i in range(count)]
        files=[root/f"{i}.part" for i in range(count)]
        sizes=[]
        for p,(a,b) in zip(files,bounds):
            n=p.stat().st_size if p.exists() else 0
            if n>b-a+1: p.unlink(); n=0
            sizes.append(n)
        initial=sum(sizes); lock=threading.Lock(); start=time.monotonic(); fail=threading.Event()
        throttled=threading.Event()
        def worker(i):
            a,b=bounds[i]; p=files[i]
            if sizes[i]==b-a+1: return
            for attempt in range(3):
                if stop.is_set():raise Paused()
                try:
                    if throttled.is_set(): return
                    offset=a+sizes[i]
                    with self.transfer(j["url"],{"Range":f"bytes={offset}-{b}","If-Range":validator}) as r:
                        if r.status!=206 or r.headers.get("Content-Range")!=f"bytes {offset}-{b}/{total}":
                            fail.set(); raise RangeError("Sunucu parça isteğini desteklemiyor.")
                        with p.open("ab") as f:
                            while sizes[i]<b-a+1:
                                if stop.is_set(): raise Paused()
                                if fail.is_set(): raise RangeError()
                                block=r.read(min(CHUNK,b-a+1-sizes[i]))
                                if not block: raise IOError("Eksik parça.")
                                limiter.wait(len(block)); f.write(block)
                                with lock:
                                    sizes[i]+=len(block); self.progress(j,total,sum(sizes),start,initial)
                    return
                except (Paused,RangeError): raise
                except (OSError,urllib.error.URLError) as exc:
                    if isinstance(exc, urllib.error.HTTPError) and exc.code == 429:
                        throttled.set()
                        try: return rate_limit_delay(exc)
                        finally: exc.close()
                    if stop.is_set(): raise Paused()
                    if attempt==2: raise
                    if stop.wait(.5*(attempt+1)): raise Paused()
        # Keep the original bounds, validator and files. Only reduce concurrency.
        workers=count
        serial_limits=0
        while True:
            throttled.clear()
            delays=[]
            with cf.ThreadPoolExecutor(max_workers=workers) as pool:
                fs=[pool.submit(worker,i) for i,(a,b) in enumerate(bounds) if sizes[i]<b-a+1]
                for f in cf.as_completed(fs):
                    try: delay=f.result()
                    except Exception:
                        fail.set()
                        raise
                    if delay is not None: delays.append(delay)
            if not delays: break
            if stop.wait(max(delays)): raise Paused()
            if workers==1:
                serial_limits+=1
                if serial_limits>=3:
                    # Some origins reject every nonzero range even on one connection.
                    # Keep the parts until a complete alternative transfer succeeds.
                    self.update(j,message="Sunucu parçaları reddetti. Tek bağlantı deneniyor.")
                    return self.single(j,stop,root,total,limiter)
            workers=max(1,workers//2)
            self.update(j,message=f"HTTP 429 · {workers} bağlantıyla devam ediliyor.")
        if stop.is_set(): raise Paused()
        self.finish_file(j,files,total,stop)
    def single(self,j,stop,root,total,limiter):
        p = root/"single.part"
        meta = root/"single.json"
        for attempt in range(3):
            if stop.is_set(): raise Paused()
            saved = load_json(meta,{})
            offset = p.stat().st_size if p.is_file() else 0
            headers = {}
            if (isinstance(saved,dict) and saved.get("url")==j["url"]
                    and saved.get("validator") and 0 < offset < saved.get("size",0)):
                headers = {"Range":f"bytes={offset}-","If-Range":saved["validator"]}
            delay = .5*(attempt+1)
            try:
                with self.transfer(j["url"],headers) as response:
                    h = response.headers
                    etag = h.get("ETag","")
                    validator = etag if etag and not etag.startswith("W/") else h.get("Last-Modified","")
                    length = int(h.get("Content-Length","0") or 0)
                    if response.status == 206:
                        if not headers: raise RangeError("Beklenmedik kısmi yanıt.")
                        total = saved["size"]
                        if (h.get("Content-Range")!=f"bytes {offset}-{total-1}/{total}"
                                or (validator and validator!=saved["validator"])
                                or (length and length!=total-offset)):
                            meta.unlink(missing_ok=True)
                            raise IOError("Parça doğrulanamadı.")
                        mode = "ab"
                    elif response.status == 200:
                        # Range ignored or entity changed: never append a full body.
                        if offset:
                            self.update(j,message="Sunucu devamı onaylamadı. Baştan indiriliyor.")
                        offset,total,mode = 0,length,"wb"
                    else:
                        raise IOError("Beklenmedik indirme yanıtı.")
                    start=time.monotonic()
                    done=offset
                    with p.open(mode) as f:
                        if mode=="wb":
                            save_json(meta,dict(url=j["url"],validator=validator,size=total))
                        while True:
                            if stop.is_set(): raise Paused()
                            block=response.read(CHUNK)
                            if not block: break
                            limiter.wait(len(block)); f.write(block); done+=len(block)
                            self.progress(j,total,done,start,offset)
                    if total and done!=total: raise IOError("Dosya eksik.")
                break
            except urllib.error.HTTPError as exc:
                exc.close()
                if attempt==2: raise
                if headers and exc.code in (400,405,416,501):
                    meta.unlink(missing_ok=True)
                elif exc.code==429: delay=rate_limit_delay(exc)
                elif exc.code not in (408,500,502,503,504): raise
            except (OSError,http.client.IncompleteRead):
                if attempt==2: raise
            if stop.wait(delay): raise Paused()
        self.finish_file(j,[p],total,stop)
    def mark_internet(self,path):
        if not WINDOWS: return
        try:
            Path(str(path)+":Zone.Identifier").write_bytes(
                b"[ZoneTransfer]\r\nZoneId=3\r\n")
        except OSError as exc:
            # FAT/exFAT volumes may not support alternate data streams.
            if getattr(exc,"winerror",None) not in (1,50,87,123): raise
            self.tool_status = "Disk internet işaretini desteklemiyor."

    def finish_file(self,j,files,total,stop):
        size=sum(p.stat().st_size for p in files)
        if total and size!=total: raise IOError(f"Dosya eksik: {size}/{total} bayt.")
        folder=Path(j["folder"])
        temp=folder/(".novadm-"+j["id"]+".tmp")
        try:
            with temp.open("wb") as dst:
                for p in files:
                    with p.open("rb") as src:
                        while True:
                            if stop.is_set(): raise Paused()
                            b=src.read(CHUNK)
                            if not b: break
                            dst.write(b)
            self.mark_internet(temp)
            with self.lock:
                dest=unique_path(folder,j["name"]); os.replace(temp,dest)
                self.update(j,output=str(dest),size=size,done=size,name=dest.name)
        finally:
            temp.unlink(missing_ok=True)
    def tool(self,name):
        local=self.tools/(name+(".exe" if WINDOWS else ""))
        if local.is_file(): return str(local)
        return shutil.which(name)
    @staticmethod
    def stop_tree(proc):
        if proc.poll() is not None:
            return
        if WINDOWS:
            taskkill = Path(os.environ.get("SystemRoot", r"C:\Windows"))/"System32"/"taskkill.exe"
            try:
                result = subprocess.run([str(taskkill), "/PID", str(proc.pid), "/T", "/F"],
                    creationflags=subprocess.CREATE_NO_WINDOW, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, timeout=5)
                if result.returncode and proc.poll() is None:
                    proc.terminate()
            except (OSError, subprocess.TimeoutExpired):
                if proc.poll() is None: proc.terminate()
        else:
            try: os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError: pass
        try: proc.wait(5)
        except subprocess.TimeoutExpired: proc.kill(); proc.wait()

    def process(self,cmd,stop,callback):
        proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding="utf-8",errors="replace",bufsize=1,
           start_new_session=not WINDOWS, creationflags=subprocess.CREATE_NO_WINDOW if WINDOWS else 0)
        tail=deque(maxlen=5)
        error_lines=[]
        def read():
            for line in proc.stdout:
                line=line.strip()
                if not line: continue
                callback(line)
                if line.startswith(PROGRESS_MARKER): continue
                # Keep the latest error and its continuation, even after a noisy exit.
                if line.startswith("ERROR:"):
                    error_lines[:] = [line[:ERROR_LIMIT]]
                elif error_lines:
                    if len(error_lines)<5: error_lines.append(line[:ERROR_LIMIT])
                else:
                    tail.append(line[-ERROR_LIMIT:])
        th=threading.Thread(target=read,daemon=True); th.start()
        while proc.poll() is None:
            if stop.wait(.15):
                self.stop_tree(proc)
                th.join(2)
                if not th.is_alive(): proc.stdout.close()
                raise Paused()
        th.join(2); proc.stdout.close()
        if proc.returncode:
            message = "\n".join(error_lines)[:ERROR_LIMIT] if error_lines else "\n".join(tail)[-ERROR_LIMIT:]
            raise RuntimeError(message or "Araç hata verdi.")
    def probe_media(self,path,*,duration=False):
        probe=self.tool("ffprobe")
        if not probe: raise RuntimeError("FFprobe bulunamadı. FFmpeg modülünü yenile.")
        if self.shutdown.is_set():raise Paused()
        proc=subprocess.Popen([probe,"-v","error",*(["-show_entries","format=duration"] if duration else ["-show_streams"]),"-of","json",str(path)],
          stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding="utf-8",errors="replace",start_new_session=not WINDOWS,
          creationflags=subprocess.CREATE_NO_WINDOW if WINDOWS else 0)
        deadline=time.monotonic()+30
        while True:
            try:
                output,err=proc.communicate(timeout=.25)
                break
            except subprocess.TimeoutExpired:
                if self.shutdown.is_set() or time.monotonic()>=deadline:
                    self.stop_tree(proc)
                    proc.communicate()
                    if self.shutdown.is_set():raise Paused()
                    raise RuntimeError("FFprobe zaman aşımı.")
        if proc.returncode: raise RuntimeError("Medya doğrulanamadı: "+err[-350:])
        info=json.loads(output)
        if duration:
            return int(float(info.get("format",{}).get("duration",0))*1_000_000)
        return info.get("streams",[])
    @staticmethod
    def video_streams(streams):
        return [s for s in streams if s.get("codec_type")=="video" and not s.get("disposition",{}).get("attached_pic")]
    @staticmethod
    def display_height(stream):
        rotation=next((x.get("rotation",0) for x in stream.get("side_data_list",[]) if "rotation" in x),stream.get("tags",{}).get("rotate",0))
        try: rotated=abs(int(float(rotation)))%180==90
        except (ValueError,TypeError): rotated=False
        return int(stream.get("width" if rotated else "height",0) or 0)
    def ffmpeg_progress(self,ff,src,j):
        try: duration=self.probe_media(src,duration=True)
        except (OSError,ValueError,TypeError,OverflowError,RuntimeError): duration=0
        self.update(j,progress=0,indeterminate=duration<=0,message="")
        last=0
        def report(line):
            nonlocal last
            if duration>0 and re.fullmatch(r"out_time_us=[0-9]+",line):
                pct=min(99.9,round(int(line.split("=")[1])*100/duration,1))
                if pct>last:
                    last=pct
                    self.update(j,progress=pct)
        cmd=[ff,"-nostdin","-hide_banner","-loglevel","error","-nostats",
             "-stats_period","0.1","-progress","pipe:1","-y","-i",str(src)]
        return cmd,report
    def prepare_media_output(self,p,j,stop,final_dir):
        ff=self.tool("ffmpeg")
        streams=self.probe_media(p)
        video=self.video_streams(streams)
        audio=[x for x in streams if x.get("codec_type")=="audio"]
        mode=j["mode"]; fmt=j["audio_format"]
        final_dir.mkdir(exist_ok=True)
        def execute(args,dest):
            cmd,report=self.ffmpeg_progress(ff,p,j)
            self.process([*cmd,*args,str(dest)],stop,report)
            return dest
        if mode=="audio":
            if not audio: raise RuntimeError("Kaynakta ses akışı bulunamadı.")
            if fmt=="original":
                if not video: return p  # identical downloaded bytes, no transcoding
                codec=audio[0].get("codec_name","")
                ext={"aac":"m4a","alac":"m4a","mp3":"mp3","opus":"opus","vorbis":"ogg","flac":"flac"}.get(codec,"mka")
                if codec.startswith("pcm_"): ext="wav"
                out=final_dir/(p.stem+"."+ext)
                try: return execute(["-map","0:a:0","-vn","-c:a","copy"],out)
                except RuntimeError:
                    out.unlink(missing_ok=True)
                    return execute(["-map","0:a:0","-vn","-c:a","copy"],final_dir/(p.stem+".mka"))
            if fmt=="alac":
                return execute(["-map","0:a:0","-vn","-c:a","alac"],final_dir/(p.stem+".m4a"))
            if video: raise RuntimeError("Ses çıktısında beklenmeyen video akışı var.")
            return p
        if not video: raise RuntimeError("Kaynakta video akışı bulunamadı.")
        cap=int(j["quality"])
        height=self.display_height(video[0])
        if height<=0: raise RuntimeError("Video çözünürlüğü belirlenemedi.")
        if p.suffix.lower()==".mp4" and height<=cap: return p
        out=final_dir/(p.stem+".mp4")
        mapping=["-map","0:v:0","-map","0:a:0?","-movflags","+faststart"]
        if height<=cap:
            try: execute([*mapping,"-c","copy"],out)
            except RuntimeError: out.unlink(missing_ok=True)
        if not out.exists():
            args=[*mapping,"-c:v","libx264","-preset","fast","-crf","20","-c:a","aac","-b:a","192k"]
            if height>cap: args+=["-vf",f"scale=-2:{cap}"]
            execute(args,out)
        final_video=self.video_streams(self.probe_media(out))
        if not final_video or not 0<self.display_height(final_video[0])<=cap:
            out.unlink(missing_ok=True)
            raise RuntimeError("Video çözünürlüğü sınırı doğrulanamadı.")
        return out
    def media(self,j,stop):
        y=self.tool("yt-dlp"); ff=self.tool("ffmpeg")
        if not y: raise RuntimeError("Önce Modüller bölümünden yt-dlp kur.")
        if not ff or not self.tool("ffprobe"): raise RuntimeError("Ses ve video için FFmpeg ve FFprobe kur.")
        # Preserve the default for unknown legacy quality values.
        mode=j["mode"]; fmt=j["audio_format"]; quality=j["quality"]
        if mode=="video" and quality not in VIDEO_QUALITIES: quality="1080"
        if mode=="audio" and fmt in LOSSY_AUDIO and quality not in AUDIO_QUALITIES: quality="320"
        quality,fmt=normalize_media(mode,quality,fmt); self.update(j,quality=quality,audio_format=fmt)
        opts=media_download_options(mode,quality,fmt)
        media_dir=self.parts/j["id"]/"media"; media_dir.mkdir(parents=True,exist_ok=True)
        # Keep the source identity in private staging directories, never in the
        # delivered filename. Existing unfinished pre-0.3.1 jobs can still resume.
        legacy_layout=any(p.is_file() and p.name!="archive.txt" for p in media_dir.iterdir())
        if legacy_layout:
            template=str(media_dir/"%(title).160B [%(id)s].%(ext)s")
        else:
            template=str(media_dir/"%(extractor_key)s"/"%(id)s"/"%(title).160B.%(ext)s")
        cmd=[y,"--ignore-config","--newline","--progress","--progress-delta","0.5","--progress-template",f"download:{PROGRESS_MARKER} %(progress)j","--continue","--no-overwrites","--windows-filenames","--ffmpeg-location",str(Path(ff).parent),
          "--yes-playlist" if j["playlist"] else "--no-playlist","--download-archive",str(media_dir/"archive.txt"),"-o",template,*opts]
        if mode=="video":
            # Keep one retry budget across extraction, transfers and fragments.
            cmd+=["--retries","0","--fragment-retries","0","--extractor-retries","0",
                  "--file-access-retries","0","--abort-on-unavailable-fragments","--abort-on-error"]
        if j["limit"]: cmd+=["--limit-rate",f"{j['limit']}K"]
        deno=self.tool("deno")
        if deno: cmd+=["--js-runtimes","deno:"+deno]
        def line(s):
            if s.startswith(PROGRESS_MARKER):
                try:
                    v=json.loads(s[len(PROGRESS_MARKER):])
                    n=int(v.get("downloaded_bytes") or 0)
                    total=int(v.get("total_bytes") or v.get("total_bytes_estimate") or 0)
                    speed=float(v.get("speed") or 0)
                    pct=min(99.9,100*n/total) if total>0 else j.get("progress",0)
                    self.update(j,done=n,size=total,progress=pct,speed=speed,indeterminate=False)
                    return
                except (ValueError,TypeError,AttributeError): return
            m=re.search(r"\[download\]\s+([\d.]+)%",s)
            if m: self.update(j,progress=min(99.9,float(m.group(1))))
            if s.startswith(("[ExtractAudio]","[Merger]","[VideoRemuxer]","[Fixup")):
                self.update(j,status="Dönüştürülüyor",speed=0,indeterminate=True)
            self.update(j,message=s[-500:])
        delays=VIDEO_RETRY_DELAYS if mode=="video" else ()
        for attempt in range(len(delays)+1):
            if stop.is_set() or self.shutdown.is_set(): raise Paused()
            if attempt:
                self.update(j,message="",speed=0,indeterminate=False)
            try:
                self.process(cmd+["--",j["url"]],stop,line)
                break
            except (RuntimeError, OSError, http.client.IncompleteRead) as error:
                if stop.is_set() or self.shutdown.is_set(): raise Paused()
                if attempt>=len(delays) or not transient_video_error(error):
                    raise
                delay=delays[attempt]
                self.update(j,status="İndiriliyor",speed=0,indeterminate=False,
                            message=f"Yeniden denenecek · {attempt+1}/{len(delays)} · {delay} s")
                if stop.wait(delay): raise Paused()
        if stop.is_set(): raise Paused()
        outputs=sorted(p for p in media_dir.rglob("*") if p.is_file() and p.suffix.lower() in MEDIA_EXTENSIONS)
        if not outputs: raise RuntimeError("İndirilen medya dosyası bulunamadı.")
        final_dir=self.parts/j["id"]/"final"
        if final_dir.exists(): shutil.rmtree(final_dir)
        final_dir.mkdir()
        prepared=[]
        self.update(j,status="Dönüştürülüyor",speed=0,indeterminate=True)
        for index,p in enumerate(outputs):
            if stop.is_set(): raise Paused()
            # Each source gets its own conversion directory, so different media
            # with identical titles cannot overwrite each other in a playlist.
            target=self.prepare_media_output(p,j,stop,final_dir/str(index))
            name=target.name
            if p.parent==media_dir:
                # Old staging files used title + one generated [id] suffix.
                # Strip only the last such suffix, preserving bracketed title text.
                stem=re.sub(r" \[[^\[\]]+\]$","",target.stem)
                name=stem+target.suffix
            prepared.append((target,name))
        moved=[]
        with self.lock:
            for p,name in prepared:
                dest=unique_path(j["folder"],name); shutil.move(p,dest)
                self.mark_internet(dest)
                moved.append(dest)
            self.update(j,output=str(moved[0] if len(moved)==1 else Path(j["folder"])),name=moved[0].name if len(moved)==1 else f"{len(moved)} medya dosyası",size=sum(p.stat().st_size for p in moved))
        shutil.rmtree(self.parts/j["id"],ignore_errors=True)
    def convert(self,j,stop):
        src=Path(j["source"]); ext=j["ext"]; folder=Path(j["folder"])
        if not src.is_file(): raise FileNotFoundError("Kaynak dosya artık mevcut değil.")
        temp=folder/(".novadm-"+j["id"]+"."+ext)
        try:
            if j["kind"]=="rename":
                with src.open("rb") as a,temp.open("wb") as b:
                    while True:
                        if stop.is_set(): raise Paused()
                        block=a.read(CHUNK)
                        if not block: break
                        b.write(block)
            else:
                ff=self.tool("ffmpeg")
                if not ff: raise RuntimeError("Önce Araçlar bölümünden FFmpeg kur.")
                cmd,report=self.ffmpeg_progress(ff,src,j)
                if ext in {"mp3","wav","flac","aac","m4a","ogg"}: cmd+=["-vn"]
                if ext in {"jpg","png","webp"}: cmd+=["-frames:v","1"]
                cap=j.get("video_cap","source")
                if cap!="source":
                    if cap not in VIDEO_QUALITIES: raise ValueError("Geçersiz video çözünürlüğü.")
                    cmd+=["-map","0:V:0","-map","0:a:0?","-vf",f"scale=-2:'max(2,trunc(min(ih,{cap})/2)*2)'"]
                self.process(cmd+[str(temp)],stop,report)
                if cap!="source":
                    streams=self.video_streams(self.probe_media(temp))
                    if not streams or not 0<self.display_height(streams[0])<=int(cap):
                        raise RuntimeError("Video çözünürlüğü sınırı doğrulanamadı.")
            if stop.is_set(): raise Paused()
            with self.lock:
                dest=unique_path(folder,src.stem+"."+ext); os.replace(temp,dest)
                self.update(j,output=str(dest),name=dest.name,size=dest.stat().st_size)
        finally: temp.unlink(missing_ok=True)
    def prepare_media(self):
        missing=[]
        for action,names in (("yt-dlp",["yt-dlp"]),("ffmpeg",["ffmpeg","ffprobe"]),("deno",["deno"])):
            if self.shutdown.is_set():return
            if all((self.tools/(name+".exe")).is_file() for name in names):continue
            self.tool_job(action)
            if not all((self.tools/(name+".exe")).is_file() for name in names): missing.append(action)
        self.tool_status=("Modüller bölümünden tekrar dene · "+", ".join(missing)) if missing else "Medya araçları hazır."

    def start_tool(self,action):
        if action not in ("yt-dlp","ffmpeg","deno","update"): raise ValueError("Geçersiz araç.")
        if self.tool_lock.locked(): raise ValueError("Araç işlemi zaten devam ediyor.")
        if any(j["kind"] in ("media","convert") and j["id"] in self.running for j in self.jobs):
            raise ValueError("Araç güncellemesi için medya işlemlerinin tamamlanmasını bekle.")
        threading.Thread(target=self.tool_job,args=(action,),daemon=True).start()
    def tool_job(self,action):
        if not self.tool_lock.acquire(False): return
        try:
            if action=="update":
                y=self.tool("yt-dlp")
                if not y: raise RuntimeError("yt-dlp kurulu değil.")
                self.tool_status="yt-dlp güncelleniyor…"
                self.process([y,"-U"],self.shutdown,lambda s:setattr(self,"tool_status",s[-250:]))
                self.tool_status="yt-dlp güncelleme kontrolü tamamlandı."
                self.last_update=time.time(); save_json(self.root/"update.json",{"last":self.last_update})
            else:
                if not WINDOWS: raise RuntimeError("Otomatik modül kurulumu Windows x64 içindir. Bu sistemde araçları PATH üzerinden kullan.")
                repo,asset={"yt-dlp":("yt-dlp/yt-dlp","yt-dlp.exe"),"ffmpeg":("GyanD/codexffmpeg","ffmpeg-8.1.1-essentials_build.zip"),"deno":("denoland/deno","deno-x86_64-pc-windows-msvc.zip")}[action]
                self.tool_status=f"{action} sürümü kontrol ediliyor…"
                if action=="ffmpeg":
                    item={"browser_download_url":f"https://github.com/{repo}/releases/download/8.1.1/{asset}",
                          "digest":"sha256:6f58ce889f59c311410f7d2b18895b33c03456463486f3b1ebc93d97a0f54541"}
                else:
                    api=f"https://api.github.com/repos/{repo}/releases/latest"
                    with self.transfer(api,{"Accept":"application/vnd.github+json"}) as r: release=json.load(r)
                    item=next((a for a in release.get("assets",[]) if a["name"]==asset),None)
                    if not item or not item.get("digest","").startswith("sha256:"): raise RuntimeError("Doğrulanabilir SHA-256 bilgisi bulunamadı.")
                archive=self.tools/(asset+".download"); digest=hashlib.sha256(); n=0
                try:
                    with self.transfer(item["browser_download_url"],timeout=45) as r,archive.open("wb") as f:
                        while True:
                            b=r.read(CHUNK)
                            if not b: break
                            if self.shutdown.is_set(): raise Paused()
                            f.write(b); digest.update(b); n+=len(b)
                            self.tool_status=f"{action} indiriliyor · {n/1048576:.1f} MB"
                            if n>500*1024*1024: raise RuntimeError("Araç paketi boyut sınırını aştı.")
                    if digest.hexdigest()!=item["digest"].split(":",1)[1]: raise RuntimeError("Araç paketi özeti eşleşmedi.")
                    if action=="yt-dlp": os.replace(archive,self.tools/"yt-dlp.exe")
                    else:
                        with zipfile.ZipFile(archive) as z:
                            for name in (("deno.exe",) if action=="deno" else ("ffmpeg.exe","ffprobe.exe")):
                                member=next((x for x in z.namelist() if x==name or x.endswith("/bin/"+name)),None)
                                if not member: raise RuntimeError(name+" bulunamadı.")
                                tmp=self.tools/(name+".tmp")
                                with z.open(member) as a,tmp.open("wb") as b: shutil.copyfileobj(a,b)
                                os.replace(tmp,self.tools/name)
                    self.tool_status=f"{action} hazır."
                finally: archive.unlink(missing_ok=True)
        except Exception as ex: self.tool_status="Hata: "+str(ex)[-400:]
        finally: self.tool_lock.release()

def open_folder(path):
    if WINDOWS: os.startfile(str(path))
    elif sys.platform=="darwin": subprocess.Popen(["open",str(path)])
    else: subprocess.Popen(["xdg-open",str(path)])
