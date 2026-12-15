from decimal import Decimal

from django import forms
from django.contrib.auth.password_validation import validate_password
from django.utils import timezone

from accounts.models import CustomUser
from .models import Aidat, Daire, Duyuru, OrtakAlanArizasi, SakinPlaka, ZiyaretciKaydi


class DaireForm(forms.ModelForm):
    """Yeni daire ekleme formu."""

    class Meta:
        model = Daire
        fields = ['blok', 'daire_no', 'sakin']
        widgets = {
            'blok': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Örn: A Blok'}
            ),
            'daire_no': forms.NumberInput(
                attrs={'class': 'form-control', 'min': 1, 'placeholder': 'Örn: 1'}
            ),
            'sakin': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['sakin'].queryset = CustomUser.objects.filter(
            role=CustomUser.Role.SAKIN,
            is_active=True,
        ).order_by('first_name', 'last_name', 'username')
        self.fields['sakin'].required = False
        self.fields['sakin'].empty_label = '— Boş Daire / Atanmadı —'

    def clean_blok(self):
        return self.cleaned_data['blok'].strip()

    def full_clean(self):
        super().full_clean()
        for field_name in self.errors:
            if field_name in self.fields:
                css = self.fields[field_name].widget.attrs.get('class', '')
                if 'is-invalid' not in css:
                    self.fields[field_name].widget.attrs['class'] = f'{css} is-invalid'.strip()


class KullaniciOlusturForm(forms.ModelForm):
    """Yöneticinin yeni site sakini, görevli, güvenlik veya yönetici ekleme formu."""

    password = forms.CharField(
        label='Şifre',
        widget=forms.PasswordInput(
            attrs={
                'class': 'form-control pe-5',
                'placeholder': 'En az 8 karakter (harf + rakam)',
                'autocomplete': 'new-password',
            }
        ),
    )
    password_confirm = forms.CharField(
        label='Şifre Tekrar',
        widget=forms.PasswordInput(
            attrs={
                'class': 'form-control pe-5',
                'placeholder': 'Şifreyi tekrar girin',
                'autocomplete': 'new-password',
            }
        ),
    )
    daire = forms.ModelChoiceField(
        label='Daire (Site Sakini İse)',
        queryset=Daire.objects.all().order_by('blok', 'daire_no'),
        required=False,
        empty_label='— Daire Seçiniz (Opsiyonel) —',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    class Meta:
        model = CustomUser
        fields = ['username', 'first_name', 'last_name', 'phone', 'role']
        widgets = {
            'username': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Örn: sakin12'}
            ),
            'first_name': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Örn: Mehmet'}
            ),
            'last_name': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Örn: Kaya'}
            ),
            'phone': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Örn: 0532 000 00 00'}
            ),
            'role': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['first_name'].required = True
        self.fields['last_name'].required = True

    def clean_password(self):
        password = self.cleaned_data.get('password') or ''
        if len(password) < 8:
            raise forms.ValidationError('Şifre en az 8 karakter olmalıdır.')
        if not any(ch.isalpha() for ch in password):
            raise forms.ValidationError('Şifre en az 1 harf içermelidir.')
        if not any(ch.isdigit() for ch in password):
            raise forms.ValidationError('Şifre en az 1 rakam içermelidir.')
        temp_user = CustomUser(
            username=self.data.get('username', ''),
            first_name=self.data.get('first_name', ''),
            last_name=self.data.get('last_name', ''),
        )
        validate_password(password, user=temp_user)
        return password

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password_confirm = cleaned_data.get('password_confirm')
        if password and password_confirm is not None and password != password_confirm:
            self.add_error('password_confirm', 'Şifreler birbiriyle eşleşmiyor.')
        return cleaned_data

    def full_clean(self):
        super().full_clean()
        for field_name in self.errors:
            if field_name in self.fields:
                css = self.fields[field_name].widget.attrs.get('class', '')
                if 'is-invalid' not in css:
                    self.fields[field_name].widget.attrs['class'] = f'{css} is-invalid'.strip()

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
            daire = self.cleaned_data.get('daire')
            if daire and user.role == CustomUser.Role.SAKIN:
                daire.sakin = user
                daire.save(update_fields=['sakin'])
        return user


class TopluAidatForm(forms.Form):
    """Tüm dairelere tek seferde aidat tanımlama formu."""

    donem = forms.CharField(
        label='Dönem',
        max_length=50,
        widget=forms.TextInput(
            attrs={'class': 'form-control', 'placeholder': 'Örn: Ocak 2027'}
        ),
    )
    tutar = forms.DecimalField(
        label='Aidat Tutarı (₺)',
        max_digits=10,
        decimal_places=2,
        min_value=Decimal('0.01'),
        widget=forms.NumberInput(
            attrs={'class': 'form-control', 'step': '0.01', 'placeholder': 'Örn: 1500.00'}
        ),
    )
    aciklama = forms.CharField(
        label='Açıklama / Not (Opsiyonel)',
        max_length=255,
        required=False,
        widget=forms.TextInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Örn: Ocak ayı genel gider ve ısınma aidatı',
            }
        ),
    )

    def clean_donem(self):
        return self.cleaned_data['donem'].strip()

    def clean_aciklama(self):
        return (self.cleaned_data.get('aciklama') or '').strip()


class TekliAidatForm(forms.ModelForm):
    """Tek bir daireye aidat tanımlama formu."""

    class Meta:
        model = Aidat
        fields = ['daire', 'donem', 'tutar', 'aciklama']
        widgets = {
            'daire': forms.Select(attrs={'class': 'form-select'}),
            'donem': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Örn: Ocak 2027'}
            ),
            'tutar': forms.NumberInput(
                attrs={'class': 'form-control', 'step': '0.01', 'placeholder': 'Örn: 1500.00'}
            ),
            'aciklama': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Örn: Ek bakım veya özel dönem notu (opsiyonel)',
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['daire'].queryset = Daire.objects.all().order_by('blok', 'daire_no')
        self.fields['daire'].empty_label = '— Daire Seçiniz —'

    def clean_donem(self):
        return self.cleaned_data['donem'].strip()


class ArizaBildirimForm(forms.ModelForm):
    """Site sakinlerinin yalnızca ortak alan arızası bildirme formu."""

    class Meta:
        model = OrtakAlanArizasi
        fields = ['daire', 'kategori', 'konum_detay', 'aciklama']
        widgets = {
            'daire': forms.Select(attrs={'class': 'form-select'}),
            'kategori': forms.Select(attrs={'class': 'form-select'}),
            'konum_detay': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Örn: A Blok 2. Kat Asansör Önü',
                }
            ),
            'aciklama': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                    'placeholder': 'Arıza hakkında kısa ve net bilgi yazın...',
                }
            ),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['kategori'].choices = [
            ('', '— Arıza Konusu Seçiniz (Zorunlu) —'),
            *OrtakAlanArizasi.Kategori.choices,
        ]
        self.fields['kategori'].required = True
        if user is not None:
            daireler = Daire.objects.filter(sakin=user)
            self.fields['daire'].queryset = daireler
            self.fields['daire'].empty_label = None
            if daireler.count() == 1:
                self.fields['daire'].initial = daireler.first()


class ArizaGorevliAtaForm(forms.Form):
    """Yöneticinin arızaya apartman görevlisi atama formu."""

    atanan_gorevli = forms.ModelChoiceField(
        label='Apartman Görevlisi',
        queryset=CustomUser.objects.none(),
        required=False,
        empty_label='— Görevli Atanmadı —',
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['atanan_gorevli'].queryset = CustomUser.objects.filter(
            role=CustomUser.Role.GOREVLI,
            is_active=True,
        ).order_by('first_name', 'last_name', 'username')


class DuyuruForm(forms.ModelForm):
    """Yöneticinin duyuru oluşturma ve düzenleme formu."""

    onemli_mi = forms.BooleanField(
        label='Önemli Duyuru',
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
    )

    class Meta:
        model = Duyuru
        fields = ['baslik', 'icerik']
        widgets = {
            'baslik': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Örn: Asansör Periyodik Bakım Duyurusu'}
            ),
            'icerik': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 4,
                    'placeholder': 'Örn: Cuma günü 10:00-12:00 saatleri arasında bakım çalışması yapılacaktır.',
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk and not self.is_bound:
            self.fields['onemli_mi'].initial = self.instance.onem_derecesi in (
                Duyuru.OnemDerecesi.ONEMLI,
                Duyuru.OnemDerecesi.ACIL,
            )

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.onem_derecesi = (
            Duyuru.OnemDerecesi.ONEMLI
            if self.cleaned_data.get('onemli_mi')
            else Duyuru.OnemDerecesi.NORMAL
        )
        instance.yayin_tarihi = timezone.now()
        if commit:
            instance.save()
        return instance


class ZiyaretciKaydiForm(forms.ModelForm):
    """Güvenlik personelinin hızlı yaya/araçlı ziyaretçi giriş formu."""

    class Meta:
        model = ZiyaretciKaydi
        fields = ['giris_tipi', 'ad_soyad', 'plaka', 'daire', 'ziyaret_nedeni', 'aciklama']
        widgets = {
            'giris_tipi': forms.Select(attrs={'class': 'form-select', 'id': 'id_giris_tipi'}),
            'ad_soyad': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Örn: Ali Yılmaz'}
            ),
            'plaka': forms.TextInput(
                attrs={
                    'class': 'form-control text-uppercase',
                    'id': 'id_plaka',
                    'placeholder': 'Örn: 34 ABC 123',
                }
            ),
            'daire': forms.Select(attrs={'class': 'form-select'}),
            'ziyaret_nedeni': forms.Select(attrs={'class': 'form-select'}),
            'aciklama': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Örn: Kargo teslimatı, ön kayıtlı misafir notu (opsiyonel)',
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['daire'].empty_label = '— Daire Seçiniz —'

    def clean(self):
        cleaned_data = super().clean()
        giris_tipi = cleaned_data.get('giris_tipi')
        plaka = (cleaned_data.get('plaka') or '').strip().upper()
        cleaned_data['plaka'] = plaka

        if giris_tipi == ZiyaretciKaydi.GirisTipi.ARAC and not plaka:
            self.add_error('plaka', 'Araçlı girişlerde plaka bilgisi zorunludur.')

        if giris_tipi == ZiyaretciKaydi.GirisTipi.YAYA:
            cleaned_data['plaka'] = ''

        return cleaned_data


class SakinPlakaForm(forms.ModelForm):
    """Site sakini için yeni araç plakası tanımlama formu."""

    class Meta:
        model = SakinPlaka
        fields = ['sakin', 'plaka', 'arac_bilgisi']
        widgets = {
            'sakin': forms.Select(attrs={'class': 'form-select', 'id': 'id_plaka_sakin'}),
            'plaka': forms.TextInput(
                attrs={
                    'class': 'form-control text-uppercase',
                    'id': 'id_yeni_plaka',
                    'placeholder': 'Örn: 34 ABC 123',
                }
            ),
            'arac_bilgisi': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Örn: Beyaz Renault Clio (Opsiyonel)',
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['sakin'].queryset = CustomUser.objects.filter(
            role=CustomUser.Role.SAKIN,
            is_active=True,
        ).order_by('first_name', 'last_name', 'username')
        self.fields['sakin'].empty_label = '— Site Sakini Seçiniz —'

    def clean_plaka(self):
        plaka = (self.cleaned_data.get('plaka') or '').strip().upper()
        if not plaka:
            raise forms.ValidationError('Plaka bilgisi zorunludur.')
        qs = SakinPlaka.objects.filter(plaka=plaka)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('Bu plaka sistemde zaten kayıtlı.')
        return plaka
