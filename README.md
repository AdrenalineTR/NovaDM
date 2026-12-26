# NovaDM
Ücretsiz ve açık kaynaklı indirme yöneticisi

## Resimli kurulum

**Windows 10 ve 11 · 64 bit** — Kurulum paketi Python çalışma ortamını içerir. İlk açılışta internet bağlantısı gerekir. Aşağıdaki görseller 0.3.4 için hazırlanmış temsili anlatımlardır.

[GitHub sürümlerini incele](https://github.com/AdrenalineTR/NovaDM/releases) · Kurulum dosyaları yayımlandığında ilgili sürümün **Assets** bölümünde görünür.

| Adım | Yapılacak işlem |
| --- | --- |
| <img src="docs/kurulum/kurulum.svg" width="320" alt="NovaDM x64 kurulum dosyasını aç"> | **1. Bilgisayara kur**<br>USB bellekteki `NovaDM-Setup-0.3.4-x64.exe` dosyasını aç. Önceki sürüm açıksa sol alttaki güç düğmesiyle kapat. Kurulum tamamlanınca USB’yi çıkarabilirsin. |
| <img src="docs/kurulum/moduller.svg" width="320" alt="Modüllerde medya araçlarını kontrol et"> | **2. İlk açılışı tamamla**<br>Masaüstünden NovaDM’yi aç. **Modüller** bölümünde eksik araçlar indirilirken bekle. Bir araç eksik kalırsa **Kur / yenile** seçeneğini kullan. |

### Chrome uzantısını ekleme

**3.** NovaDM’yi kurduktan sonra Chrome’da aşağıdaki adımları izle. Böylece USB belleği çıkardığında uzantı çalışmaya devam eder.

![Chrome uzantılarında geliştirici modunu açıp paketlenmemiş öğe yükleme düğmesiyle chromium klasörünü seçme](docs/kurulum/chrome.svg)

1. Chrome adres çubuğuna `chrome://extensions/` yazıp **Enter** tuşuna bas.
2. Sağ üstten **Geliştirici modu** anahtarını aç.
3. **Paketlenmemiş öğe yükle** düğmesine tıkla.
4. Klasör penceresinin adres çubuğuna aşağıdaki yolu yapıştırıp **Enter** tuşuna bas. **chromium** klasörünü seç.

   ```text
   %LOCALAPPDATA%\Programs\NovaDM\Uzantilar
   ```

5. **Klasör Seç** düğmesine bas. Uzantılar listesinde NovaDM'nin etkin olduğunu kontrol et ve açık medya sayfalarını yenile.

### Bağlantı ve güncellemeler

| Adım | Yapılacak işlem |
| --- | --- |
| <img src="docs/kurulum/baglan.svg" width="320" alt="Uygulamayı aç ve bağlan düğmesi"> | **4. Bağlan**<br>Uzantının NovaDM simgesine tıkla ve **Uygulamayı aç ve bağlan** seçeneğini kullan. Gerekirse masaüstü uygulamasındaki **Tarayıcı uzantıları → Kodu kopyala** düğmesini kullanıp uzantıda **Kodla bağlan** seçeneğini seç. Eşleştirme kodunu paylaşma. Açık medya sayfalarını yenile. |
| <img src="docs/kurulum/guncelle.svg" width="320" alt="NovaDM güncellemesini kontrol et ve kur"> | **5. Güncelle**<br>0.3.4 ve sonrasında günlük kontrol açıkken NovaDM yeni kararlı sürümleri arar. **Modüller → NovaDM → Kontrol et** ile elle de denetleyebilirsin. Paket doğrulandığında indirmeleri duraklat, **Kur** düğmesine bas ve sihirbazı tamamla. Uzantı değiştiyse tarayıcının uzantılar sayfasından yeniden yükle. |

Yalnızca indirme iznin olan içerikleri kullan. İş bilgisayarlarında kurumunun yazılım ve uzantı kurallarına uy.
