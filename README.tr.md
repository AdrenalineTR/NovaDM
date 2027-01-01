# NovaDM

[English](README.md) · [Türkçe](README.tr.md)

**Windows 0.4.16 inceleme aşamasında.** Uzantı 0.4.10, YouTube önizlemelerinde ses ve altyazı kontrollerinin altına sürüklenebilir tek bir düğme ekler. [Sürüm notları](RELEASE-NOTES-0.4.16.md) · Aşağıdaki indirme bağlantıları hâlâ 0.4.15 içindir.

## Windows 10 / 11 · 64 bit · 0.4.15

**[Windows kurulumunu indir (.exe)](https://github.com/AdrenalineTR/NovaDM/releases/download/v0.4.15/NovaDM-Setup-0.4.15-x64.exe)**

**[Windows tam paketini indir (.zip)](https://github.com/AdrenalineTR/NovaDM/releases/download/v0.4.15/NovaDM-0.4.15-Windows-x64.zip)** · Kurulum, tarayıcı uzantıları ve yedi dilde resimli rehber

**[Deneme sürümü](https://github.com/AdrenalineTR/NovaDM/releases/tag/v0.4.15) · Kurulum dosyası dijital olarak imzalanmadı.** Windows “Bilinmeyen yayımcı” uyarısı gösterebilir. Otomatik uygulama güncellemeleri kapalıdır. Güncellemek için sistem tepsisindeki NovaDM simgesine sağ tıkla, **Çıkış**’ı seç ve yeni kurulumu elle çalıştır. 0.4.9 uzantısını kullanmaya devam edebilirsin.

[24 saniyelik tanıtımı izle](https://raw.githubusercontent.com/AdrenalineTR/NovaDM/main/docs/preview/demo.mp4) · [Sürümün kaynak kodu](https://github.com/AdrenalineTR/NovaDM/tree/v0.4.15) · [Hata veya öneri bildir](https://github.com/AdrenalineTR/NovaDM/issues)

<details>
<summary>EXE veya ZIP dosyasının SHA-256 değerini doğrula</summary>

İndirme klasöründe PowerShell aç ve indirdiğin dosyaya ait komutu çalıştır.

```powershell
Get-FileHash .\NovaDM-Setup-0.4.15-x64.exe -Algorithm SHA256
Get-FileHash .\NovaDM-0.4.15-Windows-x64.zip -Algorithm SHA256
```

**EXE** için beklenen değer `3a533982ca4f365dbb79a1fa853c9f798b4c06252fd1cb9bd1cd30cd79567e4e`

**ZIP** için beklenen değer `e960d406b16c8ce6dd108693022aedde4d353e79316cddec180e40c205257cb3`

Değerler eşleşmezse kurulumu çalıştırma. Özet dosya bütünlüğünü kontrol eder. Yayımcının kimliğini doğrulamaz.

[EXE ve ZIP özetleri](https://github.com/AdrenalineTR/NovaDM/releases/download/v0.4.15/SHA256SUMS.txt)
</details>

**0.4.15’teki düzeltme** · İndirme hatalarında artık son `ERROR:` satırı önce görünür. `NDM_PROGRESS` satırları yüzdeyi günceller ve hata mesajına karışmaz. [Önceki sürüm 0.4.14](https://github.com/AdrenalineTR/NovaDM/releases/tag/v0.4.14)

## NovaDM Mobile · Android 0.2.1 ön sürüm

**[Reklamsız APK’yı indir](https://raw.githubusercontent.com/AdrenalineTR/NovaDM/main/android/NovaDM-Android-0.2.1.apk)** · **[Resimli kurulum ve kullanım rehberi](docs/android/tr/README.md)** · [SHA-256](android/NovaDM-Android-0.2.1.apk.sha256)

Android 10 ve üzeri ARM64 telefonlar için. Yeni imza nedeniyle 0.2.0’ın yanına ayrı kurulur. İlk medya işleminde yaklaşık 193 MB araç indirilir.

**Dosya indir**, **Video ve ses indir** ve **Medya dönüştürücü** sekmelerinden birini seç. Telefonda dönüştürdüğün dosyanın kayıt yerini işlem bitince belirle. Bağlantıdan indirmeler Download / NovaDM klasörüne gider.

<details>
<summary>Medya dönüştürücüyü göster</summary>

![Medya dönüştürücü sekmesi](docs/android/tr/convert.svg)

</details>

## Windows özellikleri

**Windows 10 ve 11 (64 bit) için ücretsiz indirme yöneticisi ve medya dönüştürücü**

İndirme ilerlemesini ve dönüştürme durumunu gerçek zamanlı izleyebilirsin. NovaDM, indirme tamamlandığında medya dosyasını seçtiğin biçime otomatik olarak dönüştürebilir. FFmpeg ile bilgisayarındaki dosyaları da dönüştürebilir veya videodan ses çıkarabilirsin.

**7 dil desteği** · Türkçe, İngilizce, Almanca, Fransızca, İspanyolca, İtalyanca ve Rusça.

## NovaDM ekran görüntüleri

0.4.14 arayüzünde örnek verilerle indirme takibi ve yerel dosyaların dönüştürülmesi.

![İndirme hızı, ilerleme ve duraklatma düğmeleri](docs/preview/tr-home.png)

![Yerel WebM dosyasını MP4’e dönüştürme ve çözünürlük seçimi](docs/preview/tr-convert.png)

## Resimli kurulum · 0.4.15

İlk açılışta internet gerekir. Python pakete dahildir.

**Ayarlar → Dil → Kaydet**  
Uygulama ilk açılışta kurulumda seçilen dili, uzantı tarayıcı dilini kullanır. Menü adları sürüme göre değişebilir.

### 1. Kurulumu başlat

**[NovaDM-Setup-0.4.15-x64.exe](https://github.com/AdrenalineTR/NovaDM/releases/download/v0.4.15/NovaDM-Setup-0.4.15-x64.exe)**

Açık NovaDM’yi güç düğmesiyle kapat. ZIP indirdiysen önce arşivi çıkar. Ardından EXE’yi çalıştır. Kurulumdan sonra USB’yi çıkarabilirsin.

![Kurulumu başlat](docs/tr/setup.svg)

### 2. Modüller

**Kur / yenile**

İlk açılışta araçların indirilmesini bekle. Eksik araç varsa yanındaki düğmeyi kullan.

![Modüller](docs/tr/tools.svg)

### 3. Chrome’a NovaDM ekle

**chrome://extensions/ → Geliştirici modu → Paketlenmemiş öğe yükle**

Klasör penceresine aşağıdaki yolu yapıştır. Bilgisayardaki chromium klasörünü seç. Açık medya sekmelerini yenile.

`%LOCALAPPDATA%\Programs\NovaDM\Uzantilar`

![Chrome’a NovaDM ekle](docs/tr/chrome.svg)

### 4. Tarayıcı uzantıları

**Uygulamayı aç ve bağlan / Kodla bağlan**

Chrome’daki NovaDM simgesinden bağlan. Gerekirse uygulamadan kodu kopyala ve uzantıya gir. Kodu paylaşma.

![Tarayıcı uzantıları](docs/tr/pair.svg)

### 5. NovaDM’yi güncelleme

Bu sayfanın üstündeki son kurulum dosyasını indir. Güvenilen yayıncı sertifikası tanımlanana kadar uygulama içinden yeni sürüm kurulumu kapalıdır. FFmpeg ve FFprobe için 8.1.1 sürümü kullanılır.

## Windows kaynak kodu ve belgeler

[Kaynak kodu](NovaDM/) · [Derleme ve test](BUILD.md) · [Gizlilik](PRIVACY.md) · [Kod imzalama politikası](SIGNING.md)
