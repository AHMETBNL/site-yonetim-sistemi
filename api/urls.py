from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from api.views.auth import LoginAPIView, MeAPIView
from api.views.gorevli import (
    GorevliArizaDurumAPIView,
    GorevliArizaListAPIView,
    GorevliArizaNotDuzenleAPIView,
)
from api.views.guvenlik import (
    GuvenlikDaireListAPIView,
    GuvenlikPlakaDeleteAPIView,
    GuvenlikPlakaListCreateAPIView,
    GuvenlikZiyaretciCikisAPIView,
    GuvenlikZiyaretciListCreateAPIView,
)
from api.views.sakin import (
    SakinAidatListAPIView,
    SakinArizaListCreateAPIView,
    SakinDuyuruListAPIView,
    SakinOzetAPIView,
    SakinPlakaListAPIView,
)
from api.views.yonetici import (
    YoneticiAidatListCreateAPIView,
    YoneticiAidatOdemeDurumuAPIView,
    YoneticiAidatPdfAPIView,
    YoneticiArizaAtaAPIView,
    YoneticiArizaDeleteAPIView,
    YoneticiArizaListAPIView,
    YoneticiArizaNotDuzenleAPIView,
    YoneticiDaireListCreateAPIView,
    YoneticiDashboardAPIView,
    YoneticiDuyuruDetailAPIView,
    YoneticiDuyuruDurumAPIView,
    YoneticiDuyuruListCreateAPIView,
    YoneticiKullaniciDeleteAPIView,
    YoneticiKullaniciListCreateAPIView,
    YoneticiPlakaDeleteAPIView,
    YoneticiPlakaListCreateAPIView,
    YoneticiZiyaretciListAPIView,
)

app_name = 'api'

urlpatterns = [
    # Auth
    path('auth/login/', LoginAPIView.as_view(), name='auth-login'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='auth-refresh'),
    path('auth/me/', MeAPIView.as_view(), name='auth-me'),
    # Yönetici
    path('yonetici/dashboard/', YoneticiDashboardAPIView.as_view(), name='yonetici-dashboard'),
    path('yonetici/daireler/', YoneticiDaireListCreateAPIView.as_view(), name='yonetici-daireler'),
    path('yonetici/kullanicilar/', YoneticiKullaniciListCreateAPIView.as_view(), name='yonetici-kullanicilar'),
    path(
        'yonetici/kullanicilar/<int:pk>/',
        YoneticiKullaniciDeleteAPIView.as_view(),
        name='yonetici-kullanici-sil',
    ),
    path('yonetici/aidatlar/', YoneticiAidatListCreateAPIView.as_view(), name='yonetici-aidatlar'),
    path('yonetici/aidatlar/pdf/', YoneticiAidatPdfAPIView.as_view(), name='yonetici-aidat-pdf'),
    path(
        'yonetici/aidatlar/<int:pk>/odeme-durumu/',
        YoneticiAidatOdemeDurumuAPIView.as_view(),
        name='yonetici-aidat-odeme-durumu',
    ),
    path('yonetici/arizalar/', YoneticiArizaListAPIView.as_view(), name='yonetici-arizalar'),
    path(
        'yonetici/arizalar/<int:pk>/',
        YoneticiArizaDeleteAPIView.as_view(),
        name='yonetici-ariza-sil',
    ),
    path('yonetici/arizalar/<int:pk>/ata/', YoneticiArizaAtaAPIView.as_view(), name='yonetici-ariza-ata'),
    path(
        'yonetici/arizalar/<int:pk>/not-duzenle/',
        YoneticiArizaNotDuzenleAPIView.as_view(),
        name='yonetici-ariza-not-duzenle',
    ),
    path('yonetici/duyurular/', YoneticiDuyuruListCreateAPIView.as_view(), name='yonetici-duyurular'),
    path(
        'yonetici/duyurular/<int:pk>/',
        YoneticiDuyuruDetailAPIView.as_view(),
        name='yonetici-duyuru-detay',
    ),
    path(
        'yonetici/duyurular/<int:pk>/durum/',
        YoneticiDuyuruDurumAPIView.as_view(),
        name='yonetici-duyuru-durum',
    ),
    path('yonetici/ziyaretciler/', YoneticiZiyaretciListAPIView.as_view(), name='yonetici-ziyaretciler'),
    path('yonetici/plakalar/', YoneticiPlakaListCreateAPIView.as_view(), name='yonetici-plakalar'),
    path('yonetici/plakalar/<int:pk>/', YoneticiPlakaDeleteAPIView.as_view(), name='yonetici-plaka-sil'),
    # Site Sakini
    path('sakin/ozet/', SakinOzetAPIView.as_view(), name='sakin-ozet'),
    path('sakin/aidatlar/', SakinAidatListAPIView.as_view(), name='sakin-aidatlar'),
    path('sakin/arizalar/', SakinArizaListCreateAPIView.as_view(), name='sakin-arizalar'),
    path('sakin/duyurular/', SakinDuyuruListAPIView.as_view(), name='sakin-duyurular'),
    path('sakin/plakalar/', SakinPlakaListAPIView.as_view(), name='sakin-plakalar'),
    # Apartman Görevlisi
    path('gorevli/arizalar/', GorevliArizaListAPIView.as_view(), name='gorevli-arizalar'),
    path(
        'gorevli/arizalar/<int:pk>/durum/',
        GorevliArizaDurumAPIView.as_view(),
        name='gorevli-ariza-durum',
    ),
    path(
        'gorevli/arizalar/<int:pk>/not-duzenle/',
        GorevliArizaNotDuzenleAPIView.as_view(),
        name='gorevli-ariza-not-duzenle',
    ),
    # Güvenlik Personeli
    path('guvenlik/daireler/', GuvenlikDaireListAPIView.as_view(), name='guvenlik-daireler'),
    path('guvenlik/ziyaretciler/', GuvenlikZiyaretciListCreateAPIView.as_view(), name='guvenlik-ziyaretciler'),
    path(
        'guvenlik/ziyaretciler/<int:pk>/cikis/',
        GuvenlikZiyaretciCikisAPIView.as_view(),
        name='guvenlik-ziyaretci-cikis',
    ),
    path('guvenlik/plakalar/', GuvenlikPlakaListCreateAPIView.as_view(), name='guvenlik-plakalar'),
    path('guvenlik/plakalar/<int:pk>/', GuvenlikPlakaDeleteAPIView.as_view(), name='guvenlik-plaka-sil'),
]
