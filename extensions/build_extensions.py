"""Build unpacked browser extension folders and unsigned Firefox archive."""
import json, shutil, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SRC=ROOT/"src"
VERSION="0.4.10"
for browser in ("chromium","firefox"):
    dest=ROOT/browser
    dest.mkdir(exist_ok=True)
    for p in SRC.iterdir():
        if p.is_file(): shutil.copy2(p,dest/p.name)
    manifest={"manifest_version":3,"name":"NovaDM","version":VERSION,
      "description":"NovaDM ile video, ses ve dosya bağlantılarını bilgisayarındaki indirme yöneticisine aktar.",
      "permissions":["storage","contextMenus","activeTab","nativeMessaging"],
      "host_permissions":["http://127.0.0.1/*"],
      "action":{"default_title":"NovaDM","default_popup":"popup.html","default_icon":{"16":"icon16.png","32":"icon32.png","48":"icon48.png","128":"icon128.png"}},
      "icons":{"16":"icon16.png","32":"icon32.png","48":"icon48.png","128":"icon128.png"},
      "background":{"service_worker":"background.js"} if browser=="chromium" else {"scripts":["lang.js","common.js","background.js"]},
      "content_scripts":[{"matches":["http://*/*","https://*/*"],"exclude_matches":["http://127.0.0.1/*","http://localhost/*"],"js":["lang.js","common.js","content.js"],"run_at":"document_idle","all_frames":False}]}
    if browser=="firefox": manifest["browser_specific_settings"]={"gecko":{"id":"novadm@novadm.local","strict_min_version":"128.0","data_collection_permissions":{"required":["none"]}}}
    keyfile=ROOT/"chromium-public-key.txt"
    if browser=="chromium" and keyfile.exists():manifest["key"]=keyfile.read_text().strip()
    (dest/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    with zipfile.ZipFile(ROOT/f"NovaDM-{browser}.zip","w",zipfile.ZIP_DEFLATED) as z:
        for p in sorted(dest.iterdir()):
            if p.is_file():z.write(p,p.name)
