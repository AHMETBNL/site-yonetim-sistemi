# Site Yönetim Sistemi

Python **Django** ve **PostgreSQL** (yerel geliştirme için opsiyonel **SQLite** destekli) ile geliştirilmiş, **%100 Türkçe** arayüzlü ve **Mobile-First (Önce Mobil)** tasarıma sahip tam kapsamlı Site Yönetim Sistemi web uygulaması.

---

## Özellikler

- **Kurumsal Mobile-First Arayüz:**
  - Mobilde sabit alt navigasyon barı, kolay dokunulan Offcanvas hamburger menü, kart bazlı liste görünümleri ve tam genişlikli aksiyon butonları.
  - Masaüstünde sabit sol yan menü (`#1E293B` koyu lacivert/arduvaz), KPI özet kartları ve filtreli tablolar.
  - Durum renkleri: Zümrüt yeşili (`#10B981`) ödendi/çözüldü, kehribar (`#F59E0B`) işlemde/önemli, kırmızı (`#EF4444`) ödenmedi/yeni/acil.
- **Rol Bazlı Yetkilendirme (RBAC) ve Veri Gizliliği:**
  - Tek `/login/` ekranından rolüne göre otomatik yönlendirme.
  - `@role_required` decorator koruması ve Türkçe HTTP 403 / 404 hata sayfaları.
  - Site sakini yalnızca kendi dairesine ait aidatları ve kendi bildirdiği ortak alan arızalarını görebilir.

### Paneller ve Roller

| Rol | Panel URL | Temel Yetkiler |
|---|---|---|
| **Yönetici (`yonetici`)** | `/yonetici/` | KPI özeti, daire ve kullanıcı yönetimi, toplu/tekli aidat tanımlama ve tek tıkla ödeme durumu güncelleme, arızalara görevli atama, duyuru CRUD, güvenlik kayıtlarını salt okunur izleme. |
| **Site Sakini (`sakin`)** | `/sakin/` | Ödenmemiş aidat özeti, son duyuru, yalnızca kendi dairesinin aidatları, zorunlu 8 kategorili ortak alan arıza bildirimi ve takibi, site duyuruları. |
| **Apartman Görevlisi (`gorevli`)** | `/personel/` | Kendisine atanan ortak alan arızalarını kart halinde görme, *İşleme Al* ve kısa çözüm notu ile *Çözüldü Olarak İşaretle* işlemleri. |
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

### 4. Veritabanı Migration ve Demo Verileri Yükleyin

```bash
python manage.py check
python manage.py migrate
python manage.py seed_data
```

*(Windows'ta `python` kısayolu aktif değilse `.\.venv\Scripts\python.exe` kullanın.)*

### 5. Uygulamayı Çalıştırın

```bash
python manage.py runserver
```

Tarayıcıdan `http://127.0.0.1:8000/login/` adresini açın.

---

## Demo Test Hesapları (`seed_data`)

Tüm demo hesaplar için ortak şifre: **`Site2026!`**

| Kullanıcı Adı | Rol | Açıklama |
|---|---|---|
| `yonetici` | Yönetici | Ahmet Yılmaz (`/yonetici/`) |
| `sakin1` | Site Sakini | Mehmet Kaya - A Blok Daire 1 (`/sakin/`) |
| `sakin2` | Site Sakini | Ayşe Demir - A Blok Daire 2 (`/sakin/`) |
| `sakin3` | Site Sakini | Can Öztürk - B Blok Daire 1 (`/sakin/`) |
| `sakin4` | Site Sakini | Zeynep Şahin - B Blok Daire 2 (`/sakin/`) |
| `gorevli` | Apartman Görevlisi | Hasan Arslan (`/personel/`) |
| `guvenlik` | Güvenlik Personeli | Ali Yıldız (`/personel/`) |

---

## Testleri Çalıştırma

```bash
python manage.py test -v 2
```
