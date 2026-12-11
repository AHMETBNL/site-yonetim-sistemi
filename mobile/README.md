# Site Yönetim Sistemi — Flutter Mobil Uygulaması

Site Yönetim Sistemi Django REST API (`/api/...`) altyapısı ile tam entegre çalışan, 4 farklı kullanıcı rolünü (**Yönetici**, **Site Sakini**, **Apartman Görevlisi**, **Güvenlik Personeli**) destekleyen %100 Türkçe Flutter mobil uygulaması.

---

## 1. Django Backend Sunucusunu Başlatma

Mobil uygulama yerel ağdaki veya emülatördeki isteklere yanıt alabilmesi için Django sunucusunu `0.0.0.0:8000` üzerinden başlatın:

```powershell
cd "c:\Users\ahmet\Documents\VScode Project\site-yonetim-sistemi"
.\.venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000
```

*(Linux/macOS için: `python3 manage.py runserver 0.0.0.0:8000`)*

> **Not:** `config/settings.py` içinde `ALLOWED_HOSTS = ['*']` ve `CORS_ALLOW_ALL_ORIGINS = True` ayarlıdır.

---

## 2. API Adresini (`baseUrl`) Ortama Göre Ayarlama

`mobile/lib/core/constants/api_constants.dart` dosyasındaki `baseUrl` sabitini çalıştırdığınız ortama göre güncelleyin:

| Ortam | Kullanılacak `baseUrl` |
|---|---|
| **Android Emülatör** *(Varsayılan)* | `http://10.0.2.2:8000/api` |
| **iOS Simülatör / Masaüstü (Windows / macOS / Chrome)** | `http://127.0.0.1:8000/api` |
| **Fiziksel Telefon (Aynı Wi-Fi Ağı)** | `http://<BILGISAYARIN_YEREL_IP_ADRESI>:8000/api` *(ör. `http://192.168.1.35:8000/api`)* |

### Bilgisayarınızın Yerel Wi-Fi IP Adresini Öğrenme
- **Windows:** PowerShell veya CMD içinde `ipconfig` komutunu çalıştırın; kablosuz ağ adaptörü altındaki **IPv4 Address** değerini alın.
- **macOS / Linux:** `ifconfig` veya `ip addr` çıktısından yerel IP adresinizi (`192.168.x.x`) alın.
- Windows Güvenlik Duvarı `8000` portunu engelliyorsa gelen bağlantılara izin verin.

---

## 3. Mobil Uygulamayı Kurma ve Çalıştırma

### Ön Koşul (Windows)
`flutter_secure_storage` gibi eklentilerle derleme yaparken Windows üzerinde **Geliştirici Modu (Developer Mode)** açık olmalıdır (`start ms-settings:developers`).

### Bağımlılıkları Yükleme ve Çalıştırma

```powershell
cd "c:\Users\ahmet\Documents\VScode Project\site-yonetim-sistemi\mobile"
flutter pub get
flutter analyze
flutter run
```

Cihaz listesini görmek için `flutter devices` komutunu kullanabilirsiniz (ör. `flutter run -d emulator-5554` veya fiziksel cihaz ID'si).

---

## 4. Kullanılan Paketler ve Klasör Yapısı

- **`dio`:** JWT `Bearer` token ekleme ve `401` durumunda otomatik `refresh` token yenileme interceptor'ı.
- **`flutter_secure_storage`:** `access` ve `refresh` token'ların şifreli saklanması.
- **`provider`:** Uygulama geneli oturum ve rol yönlendirme durumu (`AuthProvider`).
- **`intl`:** Türkçe tarih/saat ve `₺` para birimi biçimlendirme.
