from django.contrib import admin

from .models import Aidat, Daire, Duyuru, OrtakAlanArizasi, SakinPlaka, ZiyaretciKaydi


@admin.register(Daire)
class DaireAdmin(admin.ModelAdmin):
    list_display = ('blok', 'daire_no', 'sakin')
    list_filter = ('blok',)
    search_fields = ('blok', 'daire_no', 'sakin__username', 'sakin__first_name', 'sakin__last_name')


@admin.register(Aidat)
class AidatAdmin(admin.ModelAdmin):
    list_display = ('daire', 'donem', 'tutar', 'odendi_mi', 'odeme_tarihi', 'olusturma_tarihi')
    list_filter = ('odendi_mi', 'donem', 'daire__blok')
    search_fields = ('daire__blok', 'daire__daire_no', 'donem')


@admin.register(OrtakAlanArizasi)
class OrtakAlanArizasiAdmin(admin.ModelAdmin):
    list_display = ('kategori', 'daire', 'konum_detay', 'durum', 'atanan_gorevli', 'olusturma_tarihi')
    list_filter = ('durum', 'kategori', 'daire__blok')
    search_fields = ('konum_detay', 'aciklama', 'daire__blok', 'daire__daire_no')


@admin.register(Duyuru)
class DuyuruAdmin(admin.ModelAdmin):
    list_display = ('baslik', 'onem_derecesi', 'aktif_mi', 'olusturan', 'yayin_tarihi')
    list_filter = ('aktif_mi', 'onem_derecesi', 'yayin_tarihi')
    search_fields = ('baslik', 'icerik')


@admin.register(ZiyaretciKaydi)
class ZiyaretciKaydiAdmin(admin.ModelAdmin):
    list_display = ('ad_soyad', 'giris_tipi', 'plaka', 'daire', 'ziyaret_nedeni', 'giris_saati', 'cikis_saati')
    list_filter = ('giris_tipi', 'ziyaret_nedeni', 'daire__blok')
    search_fields = ('ad_soyad', 'plaka', 'daire__blok', 'daire__daire_no')


@admin.register(SakinPlaka)
class SakinPlakaAdmin(admin.ModelAdmin):
    list_display = ('id', 'plaka', 'sakin', 'arac_bilgisi', 'kaydeden_guvenlik', 'olusturma_tarihi')
    search_fields = ('plaka', 'sakin__username', 'sakin__first_name', 'sakin__last_name', 'arac_bilgisi')
