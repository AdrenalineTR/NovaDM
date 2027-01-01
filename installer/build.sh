#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/runtime" "$work/ext" dist
fetch(){
  curl --fail --silent --show-error --location --retry 3 "$1" -o "$work/$2"
  echo "$3  $work/$2" | sha256sum -c -
}
fetch https://www.python.org/ftp/python/3.14.11/python-3.14.11-embed-amd64.zip python.zip 52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964
deb=https://deb.debian.org/debian/pool/main/n/nsis
fetch "$deb/nsis_3.11-1_amd64.deb" compiler.deb e6eb6ffb70f0df09e95dedb2d2cf55ad3c2679f7c2ae357d0c00cc4c83178690
fetch "$deb/nsis-common_3.11-1_all.deb" data.deb 103a3284c1a5356efa0aba90fdfc391c3cde8e7df8726377cef0f98471584047
for f in "$work"/*.deb; do dpkg-deb -x "$f" "$work"; done
unzip -q "$work/python.zip" -d "$work/runtime"
rm -f "$work"/runtime/{python.exe,pythonw.exe,python.cat}
python3 extensions/build_extensions.py
z=$(python3 -c 'import ziglang;print(ziglang.__path__[0]+"/zig")')
$z rc -- installer/icon.rc $work/icon.res
cp installer/NovaDM.ico $work/runtime/NovaDM-040.ico
cp NovaDM/logo.png $work/runtime/
for a in NovaDM NovaDMBridge; do
 opt="-Wl,--subsystem,windows"
 if [ "$a" = NovaDMBridge ]; then opt="-DBRIDGE -Wl,--subsystem,console"; fi
 $z cc -target x86_64-windows-gnu -Os -nostdlib -isystem $(dirname "$z")/lib/libc/include/any-windows-any -fno-stack-protector -Wl,--entry,entry $opt installer/start.c $work/icon.res -lkernel32 -luser32 -lshell32 -o $work/runtime/$a.exe
done
$z cc -target x86_64-windows-gnu -Os -nostdlib -isystem $(dirname "$z")/lib/libc/include/any-windows-any -fno-stack-protector -Wl,--entry,entry -Wl,--subsystem,windows installer/picker.c $work/icon.res -lkernel32 -luser32 -lshell32 -lole32 -lgdi32 -lcomdlg32 -o $work/runtime/NovaDMPicker.exe
export NSISDIR=$work/usr/share/nsis
mkdir -p $work/ext
cp -r extensions/{chromium,firefox,NovaDM-firefox.zip,NovaDM-yandex.crx} $work/ext/
cp LICENSE $work/runtime/NovaDM-LICENSE.txt
touch $work/runtime/installed.flag
cp NovaDM/*.{py,js,css,html} $work/runtime/
WORK="$work" python3 - <<'PY'
import os
from pathlib import Path
work=os.environ["WORK"]
with open(Path(work)/"delete.nsh",'w') as f:
 for base,sub in [('runtime',''),('ext','Uzantilar/')]:
  root=Path(work)/base
  for p in sorted(root.rglob('*'),reverse=True):
   if p.name in ('python.exe','pythonw.exe','python.cat'):continue
   print(('Delete' if p.is_file() else 'RMDir')+' "$INSTDIR\\'+(sub+p.relative_to(root).as_posix()).replace('/','\\')+'"',file=f)
 print('RMDir "$INSTDIR\\Uzantilar"',file=f)
PY
sed "s,/tmp/nd,$work,g;s,/mnt/data,$PWD/dist,g" installer/setup.nsi > "$work/setup.nsi"
cp installer/{languages.nsh,NovaDM.ico} "$work/"
"$work/usr/bin/makensis" -V2 "$work/setup.nsi"
python3 installer/verify_package.py dist "$work/runtime"
(cd dist && sha256sum NovaDM-Setup-0.4.16-x64.exe NovaDM-0.4.16-Windows-x64.zip > SHA256SUMS.txt)

