# NovaDM

[English](README.md) · [Türkçe](README.tr.md)

## NovaDM Mobile · Android 0.2.1 ön sürüm

**[Reklamsız APK’yı indir](https://raw.githubusercontent.com/AdrenalineTR/NovaDM/main/android/NovaDM-Android-0.2.1.apk)** · **[Resimli kurulum ve kullanım rehberi](docs/android/tr/README.md)** · [SHA-256](android/NovaDM-Android-0.2.1.apk.sha256)

Android 10 ve üzeri ARM64 telefonlar için. Yeni imza nedeniyle 0.2.0’ın yanına ayrı kurulur. İlk medya işleminde yaklaşık 193 MB araç indirilir.

**Dosya indir**, **Video ve ses indir** ve **Medya dönüştürücü** sekmelerinden birini seç. Telefonda dönüştürdüğün dosyanın kayıt yerini işlem bitince belirle. Bağlantıdan indirmeler Download / NovaDM klasörüne gider.

<details>
<summary>Medya dönüştürücüyü göster</summary>

![Medya dönüştürücü sekmesi](docs/android/tr/convert.svg)

</details>

## Windows

**Windows 10 ve 11 (64 bit) için ücretsiz indirme yöneticisi ve medya dönüştürücü**

İndirme ilerlemesini ve dönüştürme durumunu gerçek zamanlı izleyebilirsin. NovaDM, indirme tamamlandığında medya dosyasını seçtiğin biçime otomatik olarak dönüştürebilir. FFmpeg ile bilgisayarındaki dosyaları da dönüştürebilir veya videodan ses çıkarabilirsin.

**7 dil desteği** · Türkçe, İngilizce, Almanca, Fransızca, İspanyolca, İtalyanca ve Rusça.

[Yayımlanan sürümleri kontrol et](https://github.com/AdrenalineTR/NovaDM/releases)

## Resimli kurulum · 0.4.0

İlk açılışta internet gerekir. Python pakete dahildir.

**Ayarlar → Dil → Kaydet**  
Uygulama Windows dilini, uzantı tarayıcı dilini kullanır. Menü adları sürüme göre değişebilir.

### 1. Kurulumu başlat

**NovaDM-Setup-0.4.0-x64.exe**

Açık NovaDM’yi güç düğmesiyle kapat. ZIP’i çıkarıp EXE’yi çalıştır. Kurulumdan sonra USB’yi çıkarabilirsin.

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

### 5. Modüller · NovaDM

**Kontrol et → Kur**

Güncelleme hazırsa indirmeleri duraklatıp kurulumu onayla. Uzantı değiştiyse Chrome’da yeniden yükle.

![Modüller · NovaDM](docs/tr/update.svg)

