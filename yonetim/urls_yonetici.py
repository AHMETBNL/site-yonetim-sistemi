from django.urls import path

from yonetim.views import yonetici

app_name = 'yonetici'

urlpatterns = [
    path('', yonetici.dashboard, name='dashboard'),
    path('kullanicilar-daireler/', yonetici.kullanici_daire_list, name='kullanici_daire_list'),
    path('daire/ekle/', yonetici.daire_ekle, name='daire_ekle'),
    path('daire/<int:pk>/sakin-ata/', yonetici.daire_sakin_ata, name='daire_sakin_ata'),
    path('kullanici/ekle/', yonetici.kullanici_ekle, name='kullanici_ekle'),
    path('aidatlar/', yonetici.aidat_list, name='aidat_list'),
    path('aidatlar/pdf/', yonetici.aidat_pdf, name='aidat_pdf'),
    path('aidat/toplu-olustur/', yonetici.aidat_toplu_olustur, name='aidat_toplu_olustur'),
    path('aidat/ekle/', yonetici.aidat_tekli_ekle, name='aidat_tekli_ekle'),
    path('aidat/<int:pk>/durum-degistir/', yonetici.aidat_durum_degistir, name='aidat_durum_degistir'),
    path('arizalar/', yonetici.ariza_list, name='ariza_list'),
    path('ariza/<int:pk>/ata/', yonetici.ariza_gorevli_ata, name='ariza_gorevli_ata'),
    path('ariza/<int:pk>/cozum-notu-duzenle/', yonetici.ariza_cozum_notu_duzenle, name='ariza_cozum_notu_duzenle'),
    path('duyurular/', yonetici.duyuru_list, name='duyuru_list'),
    path('duyurular/<int:pk>/duzenle/', yonetici.duyuru_duzenle, name='duyuru_duzenle'),
    path('duyurular/<int:pk>/durum-degistir/', yonetici.duyuru_durum_degistir, name='duyuru_durum_degistir'),
    path('duyurular/<int:pk>/sil/', yonetici.duyuru_sil, name='duyuru_sil'),
    path('guvenlik-kayitlari/', yonetici.guvenlik_kayitlari, name='guvenlik_kayitlari'),
]
