from django import forms
from django.contrib.auth.forms import AuthenticationForm


class GirisFormu(AuthenticationForm):
    """Türkçe etiketli giriş formu."""

    username = forms.CharField(
        label='Kullanıcı Adı',
        widget=forms.TextInput(
            attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'Kullanıcı adınızı girin',
                'autocomplete': 'username',
                'autofocus': True,
            }
        ),
    )
    password = forms.CharField(
        label='Şifre',
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                'class': 'form-control form-control-lg pe-5',
                'placeholder': 'Şifrenizi girin',
                'autocomplete': 'current-password',
            }
        ),
    )

    error_messages = {
        'invalid_login': 'Kullanıcı adı veya şifre hatalı. Lütfen bilgilerinizi kontrol edin.',
        'inactive': 'Bu hesap pasif durumdadır. Lütfen site yönetimi ile iletişime geçin.',
    }
