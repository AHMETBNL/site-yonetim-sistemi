from django.urls import path

from yonetim.views import personel

app_name = 'personel'

urlpatterns = [
    path('', personel.panel, name='panel'),
    path('ariza/<int:pk>/guncelle/', personel.ariza_durum_guncelle, name='ariza_durum_guncelle'),
    path('ariza/<int:pk>/cozum-notu-duzenle/', personel.ariza_cozum_notu_duzenle, name='ariza_cozum_notu_duzenle'),
    path('ziyaretci/ekle/', personel.ziyaretci_ekle, name='ziyaretci_ekle'),
    path('ziyaretci/<int:pk>/cikis/', personel.ziyaretci_cikis, name='ziyaretci_cikis'),
    path('sakin/<int:sakin_id>/plakalar/', personel.sakin_plakalari_json, name='sakin_plakalari_json'),
    path('plaka/ekle/', personel.sakin_plaka_ekle, name='sakin_plaka_ekle'),
    path('plaka/<int:pk>/guncelle/', personel.sakin_plaka_guncelle, name='sakin_plaka_guncelle'),
    path('plaka/<int:pk>/sil/', personel.sakin_plaka_sil, name='sakin_plaka_sil'),
]
