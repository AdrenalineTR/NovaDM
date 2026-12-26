# NovaDM
Ücretsiz ve açık kaynaklı indirme yöneticisi

## Resimli kurulum

**Windows 10 ve 11 · 64 bit** — Kurulum paketi Python çalışma ortamını içerir. İlk açılışta internet bağlantısı gerekir. Aşağıdaki görseller 0.3.4 için hazırlanmış temsili anlatımlardır.

[GitHub sürümlerini incele](https://github.com/AdrenalineTR/NovaDM/releases) · Kurulum dosyaları yayımlandığında ilgili sürümün **Assets** bölümünde görünür.

| Adım | Yapılacak işlem |
| --- | --- |
| <img src="docs/kurulum/kurulum.svg" width="320" alt="NovaDM x64 kurulum dosyasını aç"> | **1. Bilgisayara kur**<br>USB bellekteki `NovaDM-Setup-0.3.4-x64.exe` dosyasını aç. Önceki sürüm açıksa sol alttaki güç düğmesiyle kapat. Kurulum tamamlanınca USB’yi çıkarabilirsin. |
| <img src="docs/kurulum/moduller.svg" width="320" alt="Modüllerde medya araçlarını kontrol et"> | **2. İlk açılışı tamamla**<br>Masaüstünden NovaDM’yi aç. **Modüller** bölümünde eksik araçlar indirilirken bekle. Bir araç eksik kalırsa **Kur / yenile** seçeneğini kullan. |

### Tarayıcı uzantısı

**3.** Başlat menüsünden **NovaDM → Tarayıcı uzantıları** klasörünü aç. Kısayol görünmüyorsa **Win + R** ile `%LOCALAPPDATA%\Programs\NovaDM\Uzantilar` yolunu aç. Yalnızca kullandığın tarayıcının satırını izle. Uzantısız kullanım için bağlantıyı NovaDM’de **Video ve ses** alanına yapıştırabilirsin.

| Tarayıcı | Kurulum |
| --- | --- |
| <img src="docs/kurulum/chromium.svg" width="320" alt="Chrome ve Opera için chromium klasörü"> | **Chrome** · `chrome://extensions` sayfasında **Geliştirici modu → Paketlenmemiş öğe yükle** seçeneğiyle `chromium` klasörünü seç.<br><br>**Opera** · `opera://extensions` sayfasında geliştirici modunu aç. **Load unpacked** ile aynı `chromium` klasörünü seç. |
| <img src="docs/kurulum/firefox.svg" width="320" alt="Firefox geçici eklenti dosyası"> | **Firefox** · `about:debugging#/runtime/this-firefox` sayfasında **Geçici eklenti yükle** ile `firefox\manifest.json` dosyasını seç. [Geçici eklenti](https://extensionworkshop.com/documentation/develop/temporary-installation-in-firefox/) tarayıcı yeniden başlatılınca kaldırılır. Kalıcı kurulum için Mozilla imzası gerekir. |
| <img src="docs/kurulum/yandex.svg" width="320" alt="Yandex CRX dosyası"> | **Yandex Browser** · `browser://tune` sayfasına `NovaDM-yandex.crx` dosyasını sürükle. [Yandex güvenlik ilkeleri](https://www.yandex.com/support/browser/tr/personalization/extension) mağaza dışı paketi engelleyebilir. Engellenirse bağlantıyı doğrudan NovaDM’ye yapıştır. |

### Bağlantı ve güncellemeler

| Adım | Yapılacak işlem |
| --- | --- |
| <img src="docs/kurulum/baglan.svg" width="320" alt="Uygulamayı aç ve bağlan düğmesi"> | **4. Bağlan**<br>Uzantının NovaDM simgesine tıkla ve **Uygulamayı aç ve bağlan** seçeneğini kullan. Gerekirse masaüstü uygulamasındaki **Tarayıcı uzantıları → Kodu kopyala** düğmesini kullanıp uzantıda **Kodla bağlan** seçeneğini seç. Eşleştirme kodunu paylaşma. Açık medya sayfalarını yenile. |
| <img src="docs/kurulum/guncelle.svg" width="320" alt="NovaDM güncellemesini kontrol et ve kur"> | **5. Güncelle**<br>0.3.4 ve sonrasında günlük kontrol açıkken NovaDM yeni kararlı sürümleri arar. **Modüller → NovaDM → Kontrol et** ile elle de denetleyebilirsin. Paket doğrulandığında indirmeleri duraklat, **Kur** düğmesine bas ve sihirbazı tamamla. Uzantı değiştiyse tarayıcının uzantılar sayfasından yeniden yükle. |

Yalnızca indirme iznin olan içerikleri kullan. İş bilgisayarlarında kurumunun yazılım ve uzantı kurallarına uy.
