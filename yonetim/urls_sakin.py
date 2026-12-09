from django.urls import path

from yonetim.views import sakin

app_name = 'sakin'

urlpatterns = [
    path('', sakin.dashboard, name='dashboard'),
    path('aidatlarim/', sakin.aidatlarim, name='aidatlarim'),
    path('arizalar/', sakin.arizalar, name='arizalar'),
    path('duyurular/', sakin.duyurular, name='duyurular'),
]
