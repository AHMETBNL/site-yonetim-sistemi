"""
Site Yönetim Sistemi - Ana URL Yönlendirmeleri
"""
from django.contrib import admin
from django.urls import include, path

from accounts.views import home_view, login_view, logout_view

admin.site.site_header = 'Site Yönetim Sistemi Yönetimi'
admin.site.site_title = 'Site Yönetim Sistemi'
admin.site.index_title = 'Yönetim Paneli'

urlpatterns = [
    path('', home_view, name='home'),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('yonetici/', include('yonetim.urls_yonetici')),
    path('sakin/', include('yonetim.urls_sakin')),
    path('personel/', include('yonetim.urls_personel')),
    path('api/', include('api.urls')),
    path('admin/', admin.site.urls),
]

handler403 = 'accounts.views.custom_403_view'
handler404 = 'accounts.views.custom_404_view'
