import pathlib,zlib,lzma,hashlib,zipfile,sys
p=pathlib.Path(sys.argv[1])/'NovaDM-Setup-0.4.17-x64.exe'
runtime=pathlib.Path(sys.argv[2])
b=p.read_bytes()
assert zlib.crc32(b[512:-4])==int.from_bytes(b[-4:],'little')
n=b.index(b'NullsoftInst')+20
a=lzma.LZMADecompressor(format=lzma.FORMAT_RAW,filters=[dict(id=lzma.FILTER_LZMA1,dict_size=int.from_bytes(b[n+1:n+5],'little'))]).decompress(b[n+5:-4])
for i in ('NovaDM.exe','NovaDMBridge.exe','NovaDMPicker.exe','engine.py','main.py','native_bridge.py','python314.dll','python314.zip','python314._pth','index.html','app.js','style.css','lang.js','updater.py'):
 assert (runtime/i).read_bytes() in a,i
assert b'coffeeProfile="adrenalinetr"' in a
out=p.parent/'NovaDM-0.4.17-Windows-x64.zip'
from pathlib import Path
with zipfile.ZipFile(out,'w') as z:
 z.write(p,p.name)
 for target,src in [('chromium','chromium'),('opera','chromium'),('firefox','firefox')]:
  for f in pathlib.Path('extensions',src).glob('*'):
   if f.is_file():z.write(f,'extensions/'+target+'/'+f.name)
 for name in ['NovaDM-yandex.crx','NovaDM-firefox.zip']:z.write('extensions/'+name)
 for f in Path('manuals').glob('*/*'):
  if f.suffix in ('.html','.svg'):z.write(f,'Guides/'+f.parent.name+'/'+f.name)
 z.write('manuals/tr/chrome.svg','Chrome-Kurulum.svg')
 z.writestr('OKU.txt',('''NovaDM 0.4.17 • Windows 10/11 x64
Guides / tr, en, de, fr, es, it, ru / index.html
ZIP dosyasını çıkarın. NovaDM açıksa sol alttaki güç simgesiyle kapatın.
NovaDM-Setup-0.4.17-x64.exe dosyasını çalıştırın.
İlk açılışta internet gerekir. Python ayrıca kurulmaz.
Uzantı 0.4.12 için Chrome’da chrome://extensions sayfasından NovaDM’yi yeniden yükleyin ve YouTube’u yenileyin. Farklı klasör kullanıyorsanız önce chromium dosyalarını güncelleyin.
Eski FFmpeg kuruluysa Modüller → FFmpeg & FFprobe → Kur / yenile ile 8.1.1 sürümüne geçin.
X pencereyi tepsiye gönderir. Tamamen kapatmak için tepsiden Çıkış seçin.
Kurulum dijital olarak imzalanmamıştır. Uygulama güncellemeleri şimdilik elle kurulur.
Chrome için Chrome-Kurulum.svg görselini açın. USB çıkarıldığında uzantının
çalışması için bilgisayara kurulan Uzantilar\\chromium klasörünü seçin.
Opera klasörü chromium ile aynıdır. Firefox paketi geçicidir. Yandex mağaza dışı paketi engelleyebilir.
Rehber https://github.com/AdrenalineTR/NovaDM/blob/main/README.tr.md
Kahve desteği gönüllüdür. Önerilen tutar 3 €. Ödeme tutarını ve para birimini onaylamadan önce kontrol edin.
''').encode('utf-8-sig'))
with zipfile.ZipFile(out) as z:assert z.testzip()==None and z.read(p.name)==b
print(len(b),out.stat().st_size)

import json, io
with zipfile.ZipFile(out) as package:
 for browser in ('chromium', 'opera', 'firefox'):
  prefix = f'extensions/{browser}/'
  assert json.loads(package.read(prefix+'manifest.json'))['version']=='0.4.12'
  assert package.read(prefix+'content.js')==Path('extensions/src/content.js').read_bytes()
 for archive in ('NovaDM-firefox.zip', 'NovaDM-yandex.crx'):
  with zipfile.ZipFile(io.BytesIO(package.read('extensions/'+archive))) as ext:
   assert ext.testzip() is None
   assert json.loads(ext.read('manifest.json'))['version']=='0.4.12'
   assert ext.read('content.js')==Path('extensions/src/content.js').read_bytes()
print('Verified extension 0.4.12 and preview code for Chromium, Opera, Firefox and Yandex')
