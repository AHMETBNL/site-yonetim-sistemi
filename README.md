# Site Yönetim Sistemi

Python **Django** ve **PostgreSQL** (yerel geliştirme için opsiyonel **SQLite** destekli) ile geliştirilmiş, **%100 Türkçe** arayüzlü ve **Mobile-First (Önce Mobil)** tasarıma sahip Site Yönetim Sistemi web uygulaması.

---

## Özellikler

- **Kurumsal Mobile-First Arayüz:**
  - Mobilde sabit alt navigasyon barı, kolay dokunulan Offcanvas hamburger menü, kart bazlı liste görünümleri ve tam genişlikli aksiyon butonları.
  - Masaüstünde sabit sol yan menü (`#1E293B` koyu lacivert/arduvaz), KPI özet kartları ve filtreli tablolar.
  - Durum renkleri: Zümrüt yeşili (`#10B981`) ödendi/çözüldü, kehribar (`#F59E0B`) işlemde/önemli, kırmızı (`#EF4444`) ödenmedi/yeni/acil.
- **4 Blok × 40 Daire (160 Daire) Yapısı ve Blok Filtreleri:**
  - `A Blok`, `B Blok`, `C Blok` ve `D Blok` için 1'den 40'a kadar sayısal sıralı toplam **160 daire**.
  - Daire yönetimi, kullanıcı ekleme ve aidat yönetimi ekranlarında hızlı blok filtreleme (`Tümü / A Blok / B Blok / C Blok / D Blok`).
- **Rol Bazlı Yetkilendirme (RBAC) ve Veri Gizliliği:**
  - Tek `/login/` ekranından rolüne göre otomatik yönlendirme.
  - `@role_required` decorator koruması ve Türkçe HTTP 403 / 404 hata sayfaları.
  - Site sakini yalnızca kendi dairesine ait aidatları ve kendi bildirdiği ortak alan arızalarını görebilir.
- **Çözüm Notu Düzenleme:**
  - Durumu **Çözüldü** olan ortak alan arızalarında hem **Apartman Görevlisi** (yalnızca kendisine atanan arızalar için) hem de **Yönetici** (tüm çözülen arızalar için) Bootstrap modal üzerinden çözüm notunu sonradan güncelleyebilir.

### Paneller ve Roller

| Rol | Panel URL | Temel Yetkiler |
|---|---|---|
| **Yönetici (`yonetici`)** | `/yonetici/` | KPI özeti, daire ve kullanıcı yönetimi, blok bazlı veya toplu/tekli aidat tanımlama ve tek tıkla ödeme durumu güncelleme, arızalara görevli atama ve çözüm notu düzenleme, duyuru CRUD, güvenlik kayıtlarını salt okunur izleme. |
| **Site Sakini (`sakin`)** | `/sakin/` | Ödenmemiş aidat özeti, son duyuru, yalnızca kendi dairesinin aidatları, zorunlu 8 kategorili ortak alan arıza bildirimi ve takibi, site duyuruları. |
| **Apartman Görevlisi (`gorevli`)** | `/personel/` | Kendisine atanan ortak alan arızalarını kart halinde görme, *İşleme Al*, çözüm notu ile *Çözüldü Olarak İşaretle* ve çözülmüş arızalarda *Çözüm Notunu Düzenle*. |
| **Güvenlik Personeli (`guvenlik`)** | `/personel/` | Hızlı Yaya/Araçlı ziyaretçi giriş formu, aktif içeridekiler listesi, plaka/daire arama ve tek tıkla çıkış işleme. |

---

## Kurulum Adımları

### 1. Depoyu Klonlayın ve Sanal Ortam Oluşturun

```powershell
git clone <repo-adresi>
cd site-yonetim-sistemi
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

*(Linux/macOS için: `python3 -m venv .venv && source .venv/bin/activate`)*

### 2. Bağımlılıkları Yükleyin

```bash
pip install -r requirements.txt
```

### 3. Ortam Değişkenlerini (`.env`) Ayarlayın

Örnek dosyayı kopyalayarak kendi `.env` dosyanızı oluşturun:

```powershell
Copy-Item .env.example .env
```

- **PostgreSQL (Üretim / Varsayılan):**
  `.env` içinde `DB_ENGINE=postgres` bırakın ve `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` alanlarını kendi PostgreSQL veritabanınıza göre düzenleyin.
- **SQLite (Hızlı Yerel Geliştirme / Test):**
  Henüz PostgreSQL kurulu değilse `.env` içinde `DB_ENGINE=sqlite` yapmanız yeterlidir.

### 4. Veritabanı Migration ve Başlangıç Kurulumu

```bash
python manage.py check
python manage.py migrate
python manage.py setup_initial_data
```

Mevcut tüm verileri temizleyip yönetici hesabı ve 160 boş daireyi sıfırdan kurmak için:

```bash
python manage.py setup_initial_data --reset
```

*(Windows'ta `python` kısayolu aktif değilse `.\.venv\Scripts\python.exe` kullanın.)*

### 5. Uygulamayı Çalıştırın

```bash
python manage.py runserver
```

Tarayıcıdan `http://127.0.0.1:8000/login/` adresini açarak yönetici hesabıyla (`admin` / `5151`) giriş yapabilir, ardından Site Sakini, Apartman Görevlisi ve Güvenlik Personeli hesaplarını yönetici panelinden oluşturabilirsiniz.

---

## Testleri Çalıştırma

```bash
python manage.py test -v 2
```
