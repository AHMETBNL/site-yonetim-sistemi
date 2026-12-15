from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Daire(models.Model):
    """Site içerisindeki blok ve daire kayıtları."""

    blok = models.CharField('Blok', max_length=30)
    daire_no = models.PositiveIntegerField(
        'Daire No',
        validators=[MinValueValidator(1)],
    )
    sakin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='daireler',
        limit_choices_to={'role': 'sakin'},
        verbose_name='Site Sakini',
    )

    class Meta:
        verbose_name = 'Daire'
        verbose_name_plural = 'Daireler'
        ordering = ['blok', 'daire_no']
        constraints = [
            models.UniqueConstraint(
                fields=['blok', 'daire_no'],
                name='unique_blok_daire_no',
            ),
        ]

    def __str__(self):
        return f'{self.blok} - Daire {self.daire_no}'


class Aidat(models.Model):
    """Dairelere tanımlanan dönemsel aidat kayıtları."""

    daire = models.ForeignKey(
        Daire,
        on_delete=models.CASCADE,
        related_name='aidatlar',
        verbose_name='Daire',
    )
    donem = models.CharField('Dönem', max_length=50, db_index=True)
    tutar = models.DecimalField(
        'Tutar (₺)',
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    odendi_mi = models.BooleanField('Ödendi mi?', default=False, db_index=True)
    odeme_tarihi = models.DateTimeField('Ödeme Tarihi', null=True, blank=True)
    aciklama = models.CharField(
        'Açıklama / Not',
        max_length=255,
        blank=True,
        default='',
    )
    olusturma_tarihi = models.DateTimeField('Oluşturma Tarihi', auto_now_add=True)

    class Meta:
        verbose_name = 'Aidat'
        verbose_name_plural = 'Aidatlar'
        ordering = ['-olusturma_tarihi', 'daire__blok', 'daire__daire_no']
        constraints = [
            models.UniqueConstraint(
                fields=['daire', 'donem'],
                name='unique_daire_donem_aidat',
            ),
        ]

    def __str__(self):
        durum = 'Ödendi' if self.odendi_mi else 'Ödenmedi'
        return f'{self.daire} - {self.donem} ({self.tutar} ₺ - {durum})'


class OrtakAlanArizasi(models.Model):
    """Yalnızca site ortak alanlarına yönelik arıza bildirimleri."""

    class Kategori(models.TextChoices):
        ASANSOR = 'asansor', 'Asansör Arızası'
        KORIDOR_AYDINLATMA = 'koridor_aydinlatma', 'Koridor / Merdiven Aydınlatması'
        BAHCE_AYDINLATMA = 'bahce_aydinlatma', 'Bahçe / Çevre Aydınlatması'
        SU_HIDROFOR = 'su_hidrofor', 'Ana Su Tesisatı / Hidrofor'
        OTOPARK_KAPI = 'otopark_kapi', 'Otopark Bariyeri / Site Giriş Kapısı'
        TEMIZLIK_COP = 'temizlik_cop', 'Temizlik / Çöp Alanı Sorunu'
        DIYAFON_KAMERA = 'diyafon_kamera', 'Diyafon / Güvenlik Kamerası'
        FIZIKSEL_HASAR = 'fiziksel_hasar', 'Ortak Alan Fiziksel Hasarı'

    class Durum(models.TextChoices):
        YENI = 'yeni', 'Yeni'
        ISLEMDE = 'islemde', 'İşlemde'
        COZULDU = 'cozuldu', 'Çözüldü'

    daire = models.ForeignKey(
        Daire,
        on_delete=models.CASCADE,
        related_name='arizalar',
        verbose_name='Bildiren Daire',
    )
    bildiren_kullanici = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='bildirdigi_arizalar',
        verbose_name='Bildiren Kullanıcı',
    )
    kategori = models.CharField(
        'Arıza Konusu',
        max_length=40,
        choices=Kategori.choices,
    )
    konum_detay = models.CharField('Konum Detayı', max_length=150)
    aciklama = models.TextField('Açıklama')
    durum = models.CharField(
        'Durum',
        max_length=20,
        choices=Durum.choices,
        default=Durum.YENI,
        db_index=True,
    )
    atanan_gorevli = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='atanan_arizalar',
        limit_choices_to={'role': 'gorevli'},
        verbose_name='Atanan Görevli',
    )
    cozum_notu = models.TextField('Çözüm Notu', blank=True)
    olusturma_tarihi = models.DateTimeField('Oluşturma Tarihi', auto_now_add=True)
    guncelleme_tarihi = models.DateTimeField('Güncelleme Tarihi', auto_now=True)

    class Meta:
        verbose_name = 'Ortak Alan Arızası'
        verbose_name_plural = 'Ortak Alan Arızaları'
        ordering = ['-olusturma_tarihi']

    def __str__(self):
        return f'{self.get_kategori_display()} - {self.konum_detay} ({self.get_durum_display()})'


class Duyuru(models.Model):
    """Site yönetimi tarafından yayınlanan duyurular."""

    class OnemDerecesi(models.TextChoices):
        NORMAL = 'normal', 'Normal'
        ONEMLI = 'onemli', 'Önemli'
        ACIL = 'acil', 'Acil'

    baslik = models.CharField('Başlık', max_length=200)
    icerik = models.TextField('İçerik')
    onem_derecesi = models.CharField(
        'Önem Derecesi',
        max_length=20,
        choices=OnemDerecesi.choices,
        default=OnemDerecesi.NORMAL,
        db_index=True,
    )
    olusturan = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='duyurular',
        verbose_name='Oluşturan',
    )
    yayin_tarihi = models.DateTimeField('Yayın Tarihi', default=timezone.now)
    aktif_mi = models.BooleanField('Aktif mi?', default=True, db_index=True)

    class Meta:
        verbose_name = 'Duyuru'
        verbose_name_plural = 'Duyurular'
        ordering = ['-yayin_tarihi']

    def __str__(self):
        durum = 'Yayında' if self.aktif_mi else 'Pasif'
        return f'{self.baslik} ({self.get_onem_derecesi_display()} - {durum})'


class ZiyaretciKaydi(models.Model):
    """Güvenlik personeli tarafından kaydedilen yaya ve araç giriş-çıkışları."""

    class GirisTipi(models.TextChoices):
        YAYA = 'yaya', 'Yaya'
        ARAC = 'arac', 'Araçlı'

    class ZiyaretNedeni(models.TextChoices):
        MISAFIR = 'misafir', 'Misafir'
        KURYE = 'kurye', 'Kurye / Kargo'
        SERVIS = 'servis', 'Teknik Servis'
        DIGER = 'diger', 'Diğer'

    giris_tipi = models.CharField(
        'Giriş Tipi',
        max_length=10,
        choices=GirisTipi.choices,
        default=GirisTipi.YAYA,
    )
    ad_soyad = models.CharField('Ad Soyad', max_length=120)
    plaka = models.CharField('Plaka', max_length=20, blank=True, db_index=True)
    daire = models.ForeignKey(
        Daire,
        on_delete=models.CASCADE,
        related_name='ziyaretciler',
        verbose_name='Ziyaret Edilen Daire',
    )
    ziyaret_nedeni = models.CharField(
        'Ziyaret Nedeni',
        max_length=20,
        choices=ZiyaretNedeni.choices,
        default=ZiyaretNedeni.MISAFIR,
    )
    aciklama = models.CharField(
        'Açıklama / Not',
        max_length=255,
        blank=True,
        default='',
    )
    giris_saati = models.DateTimeField('Giriş Saati', auto_now_add=True)
    cikis_saati = models.DateTimeField('Çıkış Saati', null=True, blank=True, db_index=True)
    kaydeden_guvenlik = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='ziyaretci_kayitlari',
        limit_choices_to={'role': 'guvenlik'},
        verbose_name='Kaydeden Güvenlik',
    )

    class Meta:
        verbose_name = 'Ziyaretçi Kaydı'
        verbose_name_plural = 'Ziyaretçi Kayıtları'
        ordering = ['-giris_saati']

    @property
    def iceride_mi(self):
        return self.cikis_saati is None

    def __str__(self):
        plaka_bilgisi = f' [{self.plaka}]' if self.plaka else ''
        return f'{self.ad_soyad}{plaka_bilgisi} -> {self.daire}'


class SakinPlaka(models.Model):
    """Site sakinlerine ait kayıtlı araç plakaları (1:N normalize tablo)."""

    sakin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='plakalar',
        limit_choices_to={'role': 'sakin'},
        verbose_name='Site Sakini',
    )
    plaka = models.CharField('Plaka', max_length=20, unique=True, db_index=True)
    arac_bilgisi = models.CharField(
        'Araç Marka/Model (Opsiyonel)',
        max_length=100,
        blank=True,
    )
    kaydeden_guvenlik = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='kaydettigi_plakalar',
        verbose_name='Kaydeden Personel',
    )
    olusturma_tarihi = models.DateTimeField('Oluşturma Tarihi', auto_now_add=True)

    class Meta:
        db_table = 'yonetim_sakinplaka'
        verbose_name = 'Site Sakini Plakası'
        verbose_name_plural = 'Site Sakini Plakaları'
        ordering = ['id']

    def save(self, *args, **kwargs):
        self.plaka = (self.plaka or '').strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'#{self.id} {self.plaka} ({self.sakin.ad_soyad})'
