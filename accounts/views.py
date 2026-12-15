from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .forms import GirisFormu


def home_view(request):
    """Giriş yapmış kullanıcıyı kendi paneline, misafiri giriş ekranına yönlendirir."""
    if request.user.is_authenticated:
        return redirect(request.user.get_panel_url())
    return redirect('login')


def login_view(request):
    """Tek giriş ekranı; başarılı girişte rolüne göre ilgili panele yönlendirir."""
    if request.user.is_authenticated:
        return redirect(request.user.get_panel_url())

    if request.method == 'POST':
        form = GirisFormu(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Hoş geldiniz, {user.ad_soyad}.')
            return redirect(user.get_panel_url())
    else:
        form = GirisFormu(request)

    return render(
        request,
        'accounts/login.html',
        {
            'form': form,
            'demo_quick_login': getattr(settings, 'DEMO_QUICK_LOGIN', False),
        },
    )


@require_POST
def logout_view(request):
    """Güvenli oturum kapatma."""
    logout(request)
    messages.info(request, 'Oturumunuz güvenli bir şekilde sonlandırıldı.')
    return redirect('login')


def custom_403_view(request, exception=None):
    """Yetkisiz erişim (403) hata sayfası."""
    return render(request, 'errors/403.html', status=403)


def custom_404_view(request, exception=None):
    """Sayfa bulunamadı (404) hata sayfası."""
    return render(request, 'errors/404.html', status=404)
