from django.contrib.auth.models import AbstractUser
from django.db import models
from django.urls import reverse


class CustomUser(AbstractUser):
    """Rol bazlı özel kullanıcı modeli."""

    class Role(models.TextChoices):
        YONETICI = 'yonetici', 'Yönetici'
        SAKIN = 'sakin', 'Site Sakini'
        GOREVLI = 'gorevli', 'Apartman Görevlisi'
        GUVENLIK = 'guvenlik', 'Güvenlik Personeli'

    phone = models.CharField('Telefon', max_length=20, blank=True)
    role = models.CharField(
        'Rol',
        max_length=20,
        choices=Role.choices,
        default=Role.SAKIN,
        db_index=True,
    )

    class Meta:
        verbose_name = 'Kullanıcı'
        verbose_name_plural = 'Kullanıcılar'
        ordering = ['first_name', 'last_name', 'username']

    def save(self, *args, **kwargs):
        if self.is_superuser and not self.pk and self.role == self.Role.SAKIN:
            self.role = self.Role.YONETICI
        super().save(*args, **kwargs)

    @property
    def ad_soyad(self):
        tam_ad = self.get_full_name().strip()
        return tam_ad if tam_ad else self.username

    def get_panel_url(self):
        if self.role == self.Role.YONETICI:
            return reverse('yonetici:dashboard')
        if self.role == self.Role.SAKIN:
            return reverse('sakin:dashboard')
        if self.role in (self.Role.GOREVLI, self.Role.GUVENLIK):
            return reverse('personel:panel')
        return reverse('login')

    def __str__(self):
        return f'{self.ad_soyad} ({self.get_role_display()})'
