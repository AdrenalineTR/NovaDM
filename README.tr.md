# NovaDM

[English](README.md) · [Türkçe](README.tr.md)

**Windows 0.4.17 inceleme aşamasında.** Uzantı 0.4.12, YouTube simgesinin konumunu düzeltir. [Sürüm notları](RELEASE-NOTES-0.4.17.md) · Aşağıdaki indirmeler logo yerleşiminde sorun bulunan 0.4.16 sürümüne aittir.

## Windows 10 / 11 · 64 bit · 0.4.16

**[Windows kurulumunu indir (.exe)](https://github.com/AdrenalineTR/NovaDM/releases/download/v0.4.16/NovaDM-Setup-0.4.16-x64.exe)**

**[Windows tam paketini indir (.zip)](https://github.com/AdrenalineTR/NovaDM/releases/download/v0.4.16/NovaDM-0.4.16-Windows-x64.zip)** · Kurulum, tarayıcı uzantıları ve yedi dilde resimli rehber

**[Deneme sürümü](https://github.com/AdrenalineTR/NovaDM/releases/tag/v0.4.16) · Kurulum dosyası dijital olarak imzalanmadı.** Windows “Bilinmeyen yayımcı” uyarısı gösterebilir. Otomatik uygulama güncellemeleri kapalıdır. Güncellemek için sistem tepsisindeki NovaDM simgesine sağ tıkla, **Çıkış**’ı seç ve yeni kurulumu elle çalıştır. Uzantıyı **0.4.10** sürümüne güncellemek için `chrome://extensions` üzerinden NovaDM’yi yeniden yükle ve YouTube’u yenile. Özel bir klasör kullanıyorsan önce yeni `extensions/chromium` dosyalarını o klasöre kopyala.

[24 saniyelik tanıtımı izle](https://raw.githubusercontent.com/AdrenalineTR/NovaDM/main/docs/preview/demo.mp4) · [Sürümün kaynak kodu](https://github.com/AdrenalineTR/NovaDM/tree/v0.4.16) · [Hata veya öneri bildir](https://github.com/AdrenalineTR/NovaDM/issues)

<details>
<summary>EXE veya ZIP dosyasının SHA-256 değerini doğrula</summary>

İndirme klasöründe PowerShell aç ve indirdiğin dosyaya ait komutu çalıştır.

```powershell
Get-FileHash .\NovaDM-Setup-0.4.16-x64.exe -Algorithm SHA256
Get-FileHash .\NovaDM-0.4.16-Windows-x64.zip -Algorithm SHA256
```

**EXE** için beklenen değer `97ba45595a2aa4a56c529a488a4707045021b60fe947e4d3c553a0a3ef4f2c82`

**ZIP** için beklenen değer `823f9f7b838103d468ed30494228919d192f09422bd52894dab26ae2521dca9e`

Değerler eşleşmezse kurulumu çalıştırma. Özet dosya bütünlüğünü kontrol eder. Yayımcının kimliğini doğrulamaz.

[EXE ve ZIP özetleri](https://github.com/AdrenalineTR/NovaDM/releases/download/v0.4.16/SHA256SUMS.txt)
</details>

**0.4.16 ile gelen değişiklik** · YouTube ana sayfasında yalnızca imlecin altındaki önizlemede N simgesi görünür. Ses ve altyazı düğmeleri için yer açar. Üzerine gelince sağa genişler. Sürükleyerek geçici olarak taşıyabilirsin. [Önceki sürüm 0.4.15](https://github.com/AdrenalineTR/NovaDM/releases/tag/v0.4.15)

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

## Resimli kurulum · 0.4.16

İlk açılışta internet gerekir. Python pakete dahildir.

**Ayarlar → Dil → Kaydet**  
Uygulama ilk açılışta kurulumda seçilen dili, uzantı tarayıcı dilini kullanır. Menü adları sürüme göre değişebilir.

### 1. Kurulumu başlat

**[NovaDM-Setup-0.4.16-x64.exe](https://github.com/AdrenalineTR/NovaDM/releases/download/v0.4.16/NovaDM-Setup-0.4.16-x64.exe)**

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
