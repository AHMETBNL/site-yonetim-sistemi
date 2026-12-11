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
    GuvenlikZiyaretciCikisAPIView,
    GuvenlikZiyaretciListCreateAPIView,
)
from api.views.sakin import (
    SakinAidatListAPIView,
    SakinArizaListCreateAPIView,
    SakinDuyuruListAPIView,
    SakinOzetAPIView,
)
from api.views.yonetici import (
    YoneticiAidatListCreateAPIView,
    YoneticiAidatOdemeDurumuAPIView,
    YoneticiArizaAtaAPIView,
    YoneticiArizaListAPIView,
    YoneticiArizaNotDuzenleAPIView,
    YoneticiDaireListCreateAPIView,
    YoneticiDashboardAPIView,
    YoneticiDuyuruDetailAPIView,
    YoneticiDuyuruListCreateAPIView,
    YoneticiKullaniciListCreateAPIView,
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
    path('yonetici/aidatlar/', YoneticiAidatListCreateAPIView.as_view(), name='yonetici-aidatlar'),
    path(
        'yonetici/aidatlar/<int:pk>/odeme-durumu/',
        YoneticiAidatOdemeDurumuAPIView.as_view(),
        name='yonetici-aidat-odeme-durumu',
    ),
    path('yonetici/arizalar/', YoneticiArizaListAPIView.as_view(), name='yonetici-arizalar'),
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
    path('yonetici/ziyaretciler/', YoneticiZiyaretciListAPIView.as_view(), name='yonetici-ziyaretciler'),
    # Site Sakini
    path('sakin/ozet/', SakinOzetAPIView.as_view(), name='sakin-ozet'),
    path('sakin/aidatlar/', SakinAidatListAPIView.as_view(), name='sakin-aidatlar'),
    path('sakin/arizalar/', SakinArizaListCreateAPIView.as_view(), name='sakin-arizalar'),
    path('sakin/duyurular/', SakinDuyuruListAPIView.as_view(), name='sakin-duyurular'),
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
]
