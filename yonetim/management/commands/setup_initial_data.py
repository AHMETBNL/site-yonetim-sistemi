from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import CustomUser
from yonetim.models import Aidat, Daire, Duyuru, OrtakAlanArizasi, ZiyaretciKaydi


class Command(BaseCommand):
    help = 'Site Yönetim Sistemi için genel yönetici (admin) ve 4 blok x 40 daire (160 daire) kurulumunu yapar.'

    BLOKLAR = ('A Blok', 'B Blok', 'C Blok', 'D Blok')
    DAIRE_BASLANGIC = 1
    DAIRE_BITIS = 40

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Tüm demo/mevcut verileri (kullanıcılar, daireler, aidatlar, arızalar, duyurular, ziyaretçiler) temizleyip sıfırdan kurar.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options['reset']:
            ZiyaretciKaydi.objects.all().delete()
            Duyuru.objects.all().delete()
            OrtakAlanArizasi.objects.all().delete()
            Aidat.objects.all().delete()
            Daire.objects.all().delete()
            CustomUser.objects.all().delete()
            self.stdout.write(
                self.style.WARNING('Veritabanındaki tüm eski/demo kayıtlar temizlendi.')
            )

        # 1. Genel kurumsal yönetici hesabı: admin / 5151
        yonetici, created = CustomUser.objects.get_or_create(
            username='admin',
            defaults={
                'first_name': 'Site',
                'last_name': 'Yöneticisi',
                'role': CustomUser.Role.YONETICI,
                'is_staff': True,
                'is_superuser': True,
                'is_active': True,
            },
        )
        yonetici.first_name = 'Site'
        yonetici.last_name = 'Yöneticisi'
        yonetici.role = CustomUser.Role.YONETICI
        yonetici.is_staff = True
        yonetici.is_superuser = True
        yonetici.is_active = True
        yonetici.set_password('5151')
        yonetici.save()

        # 2. 4 Blok x 40 Daire (Toplam 160 boş daire)
        mevcut_daireler = set(Daire.objects.values_list('blok', 'daire_no'))
        eklenecek_daireler = []
        for blok in self.BLOKLAR:
            for no in range(self.DAIRE_BASLANGIC, self.DAIRE_BITIS + 1):
                if (blok, no) not in mevcut_daireler:
                    eklenecek_daireler.append(Daire(blok=blok, daire_no=no, sakin=None))

        if eklenecek_daireler:
            Daire.objects.bulk_create(eklenecek_daireler)

        toplam_daire = Daire.objects.count()
        self.stdout.write(
            self.style.SUCCESS(
                f'Kurulum tamamlandı: 1 yönetici ({yonetici.username}) ve {len(self.BLOKLAR)} blokta '
                f'toplam {toplam_daire} daire hazırlandı (yeni eklenen: {len(eklenecek_daireler)}).'
            )
        )
