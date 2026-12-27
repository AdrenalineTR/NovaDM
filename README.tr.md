# NovaDM

[English](README.md) · [Türkçe](README.tr.md)

## Windows 10 / 11 · 64 bit · 0.4.5

**[Windows kurulumunu indir (.exe)](https://raw.githubusercontent.com/AdrenalineTR/NovaDM/main/windows/NovaDM-Setup-0.4.5-x64.exe)** · 10,1 MB

**[Windows tam paketini indir (.zip)](https://raw.githubusercontent.com/AdrenalineTR/NovaDM/main/windows/NovaDM-0.4.5-Windows-x64.zip)** · 10,5 MB · Kurulum, dört tarayıcı uzantısı ve yedi dilde resimli rehber

Tek bir dosya indirmen yeterli. ZIP aynı EXE’yi içerir. Kurulum dosyası dijital olarak imzalanmamıştır. [SHA-256 değerleri](windows/SHA256SUMS.txt)

**0.4.4’ten geçiyorsan** güç düğmesinden veya sistem tepsisinden NovaDM’yi kapat ve kurulum dosyasını çalıştır. İki test yaması da dahildir. Tarayıcı uzantını yeniden kurmana gerek yok. Eski FFmpeg sürümünü değiştirmek için bir kez **Modüller → FFmpeg & FFprobe → Kur / yenile** seçeneğini kullan.

**0.4.5’teki yenilikler** · Sistem tepsisi simgesi etkinse **X** ile pencereyi kapattığında indirmeler sürer. Tamamen kapatmak için simgeye sağ tıklayıp **Çıkış**’ı seç. Süresi bilinen dönüşümlerde ilerleme yüzdesi gösterilir. HTTP 429 yanıtında indirilen parçalar korunur ve bağlantı sayısı azaltılır. Tek sayılı video yükseklikleri düzeltildi. Listede değişen satırlar güncellenir. Oturum anahtarı artık URL’de görünmez.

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

## Resimli kurulum · 0.4.5

İlk açılışta internet gerekir. Python pakete dahildir.

**Ayarlar → Dil → Kaydet**  
Uygulama Windows dilini, uzantı tarayıcı dilini kullanır. Menü adları sürüme göre değişebilir.

### 1. Kurulumu başlat

**[NovaDM-Setup-0.4.5-x64.exe](https://raw.githubusercontent.com/AdrenalineTR/NovaDM/main/windows/NovaDM-Setup-0.4.5-x64.exe)**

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

0.4.7 geliştirme sürümünün kaynak kodu bu depoda yer alır. Yukarıdaki indirme bağlantıları yayımlanmış sürüme aittir. Otomatik derlenen deneme paketleri imzasızdır.
