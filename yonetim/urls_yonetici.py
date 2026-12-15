from django.urls import path

from yonetim.views import yonetici

app_name = 'yonetici'

urlpatterns = [
    path('', yonetici.dashboard, name='dashboard'),
    path('kullanicilar-daireler/', yonetici.kullanici_daire_list, name='kullanici_daire_list'),
    path('daire/ekle/', yonetici.daire_ekle, name='daire_ekle'),
    path('daire/<int:pk>/sakin-ata/', yonetici.daire_sakin_ata, name='daire_sakin_ata'),
    path('kullanici/ekle/', yonetici.kullanici_ekle, name='kullanici_ekle'),
    path('kullanici/<int:pk>/sil/', yonetici.kullanici_sil, name='kullanici_sil'),
    path('sakin/<int:sakin_id>/plakalar/', yonetici.sakin_plakalari_json, name='sakin_plakalari_json'),
    path('plaka/ekle/', yonetici.sakin_plaka_ekle, name='sakin_plaka_ekle'),
    path('plaka/<int:pk>/guncelle/', yonetici.sakin_plaka_guncelle, name='sakin_plaka_guncelle'),
    path('plaka/<int:pk>/sil/', yonetici.sakin_plaka_sil, name='sakin_plaka_sil'),
    path('aidatlar/', yonetici.aidat_list, name='aidat_list'),
    path('aidatlar/pdf/', yonetici.aidat_pdf, name='aidat_pdf'),
    path('aidat/toplu-olustur/', yonetici.aidat_toplu_olustur, name='aidat_toplu_olustur'),
    path('aidat/ekle/', yonetici.aidat_tekli_ekle, name='aidat_tekli_ekle'),
    path('aidat/<int:pk>/durum-degistir/', yonetici.aidat_durum_degistir, name='aidat_durum_degistir'),
    path('arizalar/', yonetici.ariza_list, name='ariza_list'),
    path('ariza/<int:pk>/ata/', yonetici.ariza_gorevli_ata, name='ariza_gorevli_ata'),
    path('ariza/<int:pk>/cozum-notu-duzenle/', yonetici.ariza_cozum_notu_duzenle, name='ariza_cozum_notu_duzenle'),
    path('ariza/<int:pk>/sil/', yonetici.ariza_sil, name='ariza_sil'),
    path('duyurular/', yonetici.duyuru_list, name='duyuru_list'),
    path('duyurular/<int:pk>/duzenle/', yonetici.duyuru_duzenle, name='duyuru_duzenle'),
    path('duyurular/<int:pk>/durum-degistir/', yonetici.duyuru_durum_degistir, name='duyuru_durum_degistir'),
    path('duyurular/<int:pk>/sil/', yonetici.duyuru_sil, name='duyuru_sil'),
    path('guvenlik-kayitlari/', yonetici.guvenlik_kayitlari, name='guvenlik_kayitlari'),
]
