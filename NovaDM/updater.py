"""Optional self-update channel for a trusted GitHub release repository."""
import urllib.error
import hashlib, json, os, re, shutil, subprocess, sys, threading, time
from pathlib import Path
from engine import REPO, VERSION, request, save_json, load_json, WINDOWS, CHUNK

def number(tag):
    m=re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)",str(tag))
    return tuple(map(int,m.groups())) if m else (0,0,0)

def installed():
    return WINDOWS and Path(sys.executable).name.lower()=="novadm.exe" and (Path(__file__).parent/"installed.flag").is_file()

# Pin the DER SHA-256 of the approved code signing certificate at build time.
# No certificate is trusted by default, including one supplied by release metadata.
PUBLISHER_SHA256=None
def verify_installer(path,tag):
    if not PUBLISHER_SHA256 or not re.fullmatch('[0-9a-f]{64}',PUBLISHER_SHA256):
        raise RuntimeError("Yayıncı sertifikası tanımlanmadı. Güncelleme kurulamaz.")
    if not WINDOWS: raise RuntimeError("Windows imza doğrulaması kullanılamıyor.")
    ps=Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
    script=r"""
$ErrorActionPreference='Stop'
$s=Get-AuthenticodeSignature -LiteralPath $env:NOVA_INSTALLER
if ($s.Status -ne 'Valid' -or $s.SignatureType -ne 'Authenticode' -or !$s.SignerCertificate) {exit 1}
$sha=[System.Security.Cryptography.SHA256]::Create()
$id=[BitConverter]::ToString($sha.ComputeHash($s.SignerCertificate.RawData)).Replace('-','').ToLowerInvariant()
$v=[System.Diagnostics.FileVersionInfo]::GetVersionInfo($env:NOVA_INSTALLER)
if ($v.ProductName -cne 'NovaDM' -or $v.FileDescription -cne 'NovaDM Kurulumu') {exit 2}
Write-Output ($id+' '+$v.FileVersion)
"""
    check=subprocess.run([str(ps),"-NoProfile","-NonInteractive","-Command",script],
                         env={**os.environ,"NOVA_INSTALLER":str(path.resolve())},
                         stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=45,
                         creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    expected=(PUBLISHER_SHA256+" "+tag.lstrip("v")).encode("ascii")
    if check.returncode or check.stdout.strip()!=expected:
        raise RuntimeError("Güncelleme imzası, yayıncı veya sürüm doğrulanamadı.")

class CoreUpdater:
    def __init__(self,manager):
        self.manager=manager
        self.lock=threading.Lock()
        self.status=""
        self.last=float(load_json(manager.root/"core-update.json",{}).get("time",0))
        self.ready=None
    def start(self):
        if not self.lock.acquire(False): return
        threading.Thread(target=self.check,daemon=True).start()
    def check(self):
        try:
            self.ready=None
            self.status="Sürüm kontrol ediliyor…"
            self.last=time.time()
            save_json(self.manager.root/"core-update.json",{"time":self.last})
            try:
                with request(f"https://api.github.com/repos/{REPO}/releases/latest",{"Accept":"application/vnd.github+json"}) as r:
                    release=json.load(r)
            except urllib.error.HTTPError as e:
                if e.code!=404:raise
                self.status="Yayımlanmış kararlı sürüm bulunamadı."
                return
            tag=release.get("tag_name","")
            if number(tag)==(0,0,0) or release.get("draft") or release.get("prerelease"):
                raise RuntimeError("Geçerli kararlı sürüm bulunamadı.")
            if number(tag)<=number(VERSION):
                self.status="NovaDM güncel.";return
            name=f"NovaDM-Setup-{tag.lstrip('v')}-x64.exe"
            url=f"https://github.com/{REPO}/releases/download/{tag}/{name}"
            a=next((item for item in release.get("assets",[]) if item.get("name")==name),None)
            if not a or a.get("browser_download_url")!=url or not re.fullmatch("sha256:[0-9a-f]{64}",a.get("digest") or ""):
                raise RuntimeError("Doğrulanabilir kurulum paketi bulunamadı.")
            if not installed():
                self.status=f"{tag} mevcut. Kurulum paketini GitHub Releases üzerinden edin.";return
            if PUBLISHER_SHA256 is None:
                self.status=f"{tag} mevcut. Yayıncı sertifikası tanımlanmadığı için kurulum engellendi."
                return
            self.status=f"{tag} indiriliyor…"
            dest=self.manager.root/"NovaDM-update.exe"; temp=dest.with_name("NovaDM-download.exe")
            digest=hashlib.sha256(); size=0
            try:
                with request(a["browser_download_url"],timeout=45) as r,temp.open("wb") as f:
                    while True:
                        b=r.read(CHUNK)
                        if not b:break
                        if self.manager.shutdown.is_set():raise RuntimeError("İşlem durduruldu.")
                        size+=len(b)
                        if size>150*1024*1024:raise RuntimeError("Güncelleme boyut sınırını aştı.")
                        digest.update(b);f.write(b)
                expected=a["digest"].split(":",1)[1]
                if not size or digest.hexdigest()!=expected:raise RuntimeError("Güncelleme SHA-256 doğrulaması başarısız.")
                verify_installer(temp,tag)
                os.replace(temp,dest);self.ready=(dest,expected,tag);self.status=f"{tag} hazır. Kur düğmesine basabilirsin."
            finally:temp.unlink(missing_ok=True)
        except Exception as e:self.status="Hata: "+str(e)
        finally:self.lock.release()
    def install(self):
        if not self.ready or not installed() or self.lock.locked():raise RuntimeError("Kurulabilir güncelleme yok.")
        if self.manager.running:raise RuntimeError("Devam eden işlemleri önce duraklat.")
        if self.manager.tool_lock.locked():raise RuntimeError("Araç kurulumu devam ediyor.")
        source,expected,tag=self.ready
        with source.open("rb") as f:
            if hashlib.file_digest(f,"sha256").hexdigest()!=expected:raise RuntimeError("Güncelleme dosyası değişmiş.")
        verify_installer(source,tag)
        subprocess.Popen([str(source),f"/NOVAPID={os.getpid()}"],cwd=str(source.parent))
