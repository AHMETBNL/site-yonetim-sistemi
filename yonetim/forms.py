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


class KullaniciOlusturForm(forms.ModelForm):
    """Yöneticinin yeni site sakini, görevli, güvenlik veya yönetici ekleme formu."""

    password = forms.CharField(
        label='Şifre',
        widget=forms.PasswordInput(
            attrs={'class': 'form-control', 'placeholder': 'En az 8 karakter'}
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
                attrs={'class': 'form-control', 'placeholder': 'Örn: sakin5'}
            ),
            'first_name': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Ad'}
            ),
            'last_name': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Soyad'}
            ),
            'phone': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': '05XX XXX XX XX'}
            ),
            'role': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['first_name'].required = True
        self.fields['last_name'].required = True

    def clean_password(self):
        password = self.cleaned_data.get('password')
        validate_password(password)
        return password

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
            attrs={'class': 'form-control', 'step': '0.01', 'placeholder': '1500.00'}
        ),
    )

    def clean_donem(self):
        return self.cleaned_data['donem'].strip()


class TekliAidatForm(forms.ModelForm):
    """Tek bir daireye aidat tanımlama formu."""

    class Meta:
        model = Aidat
        fields = ['daire', 'donem', 'tutar']
        widgets = {
            'daire': forms.Select(attrs={'class': 'form-select'}),
            'donem': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Örn: Ocak 2027'}
            ),
            'tutar': forms.NumberInput(
                attrs={'class': 'form-control', 'step': '0.01', 'placeholder': '1500.00'}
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

    yayin_tarihi = forms.DateTimeField(
        label='Yayın Tarihi',
        widget=forms.DateTimeInput(
            attrs={'class': 'form-control', 'type': 'datetime-local'},
            format='%Y-%m-%dT%H:%M',
        ),
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'],
    )

    class Meta:
        model = Duyuru
        fields = ['baslik', 'icerik', 'onem_derecesi', 'yayin_tarihi']
        widgets = {
            'baslik': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Duyuru başlığı'}
            ),
            'icerik': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Duyuru metni...'}
            ),
            'onem_derecesi': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk and not self.is_bound:
            self.initial['yayin_tarihi'] = timezone.localtime(timezone.now()).strftime(
                '%Y-%m-%dT%H:%M'
            )
        elif self.instance.pk and not self.is_bound:
            self.initial['yayin_tarihi'] = timezone.localtime(
                self.instance.yayin_tarihi
            ).strftime('%Y-%m-%dT%H:%M')


class ZiyaretciKaydiForm(forms.ModelForm):
    """Güvenlik personelinin hızlı yaya/araçlı ziyaretçi giriş formu."""

    class Meta:
        model = ZiyaretciKaydi
        fields = ['giris_tipi', 'ad_soyad', 'plaka', 'daire', 'ziyaret_nedeni']
        widgets = {
            'giris_tipi': forms.Select(attrs={'class': 'form-select', 'id': 'id_giris_tipi'}),
            'ad_soyad': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Ziyaretçinin adı soyadı'}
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
