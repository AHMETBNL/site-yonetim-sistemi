from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import CustomUser
from yonetim.models import (
    Aidat,
    Daire,
    Duyuru,
    OrtakAlanArizasi,
    SakinPlaka,
    ZiyaretciKaydi,
)


class Command(BaseCommand):
    help = (
        'Sunum ve takım paylaşımı için 4 rol, 20 daire (A/B Blok 1-10) ve '
        'Dashboard grafiklerini dolduran temiz demo veritabanını oluşturur.'
    )

    @transaction.atomic
    def handle(self, *args, **options):
        # Mevcut verileri temizle (sıfırdan temiz sunum verisi)
        ZiyaretciKaydi.objects.all().delete()
        SakinPlaka.objects.all().delete()
        OrtakAlanArizasi.objects.all().delete()
        Aidat.objects.all().delete()
        Duyuru.objects.all().delete()
        Daire.objects.all().delete()
        CustomUser.objects.all().delete()

        # 1. 4 Demo Kullanıcı (hepsinin şifresi: 5151)
        yonetici = CustomUser(
            username='admin',
            first_name='Site',
            last_name='Yöneticisi',
            phone='0532 100 00 01',
            role=CustomUser.Role.YONETICI,
            is_staff=True,
            is_superuser=True,
            is_active=True,
        )
        yonetici.set_password('5151')
        yonetici.save()

        guvenlik = CustomUser(
            username='guvenlik1',
            first_name='Ali',
            last_name='Demir',
            phone='0532 100 00 02',
            role=CustomUser.Role.GUVENLIK,
            is_active=True,
        )
        guvenlik.set_password('5151')
        guvenlik.save()

        sakin = CustomUser(
            username='sakin1',
            first_name='Mehmet',
            last_name='Kaya',
            phone='0532 100 00 03',
            role=CustomUser.Role.SAKIN,
            is_active=True,
        )
        sakin.set_password('5151')
        sakin.save()

        gorevli = CustomUser(
            username='gorevli1',
            first_name='Hasan',
            last_name='Yıldız',
            phone='0532 100 00 04',
            role=CustomUser.Role.GOREVLI,
            is_active=True,
        )
        gorevli.set_password('5151')
        gorevli.save()

        # 2. A Blok (1-10) ve B Blok (1-10) -> Toplam 20 temiz daire
        daire_map = {}
        for blok in ('A Blok', 'B Blok'):
            for no in range(1, 11):
                daire_map[(blok, no)] = Daire.objects.create(
                    blok=blok,
                    daire_no=no,
                    sakin=sakin if (blok == 'A Blok' and no == 1) else None,
                )

        # 3. sakin1 için kayıtlı plaka (20 PAU 305 - Beyaz Sedan)
        SakinPlaka.objects.create(
            sakin=sakin,
            plaka='20 PAU 305',
            arac_bilgisi='Beyaz Sedan',
            kaydeden_guvenlik=guvenlik,
        )

        # 4. A Blok ve B Blok için 7 Ödenmiş + 3 Ödenmemiş/Gecikmiş örnek aidat
        simdi = timezone.now()
        aidat_senaryo = [
            # A Blok: 4 ödenmiş (6.000 ₺), 2 ödenmemiş (3.000 ₺)
            (('A Blok', 1), 'Kasım 2026', Decimal('1500.00'), True, 'Kasım ayı genel gider aidatı'),
            (('A Blok', 1), 'Aralık 2026', Decimal('1500.00'), False, 'Aralık ayı genel gider aidatı'),
            (('A Blok', 2), 'Aralık 2026', Decimal('1500.00'), True, ''),
            (('A Blok', 3), 'Aralık 2026', Decimal('1500.00'), True, ''),
            (('A Blok', 4), 'Aralık 2026', Decimal('1500.00'), True, ''),
            (('A Blok', 5), 'Aralık 2026', Decimal('1500.00'), False, 'Gecikmiş dönem ödemesi'),
            # B Blok: 3 ödenmiş (4.950 ₺), 1 ödenmemiş (1.650 ₺)
            (('B Blok', 1), 'Aralık 2026', Decimal('1650.00'), True, ''),
            (('B Blok', 2), 'Aralık 2026', Decimal('1650.00'), True, ''),
            (('B Blok', 3), 'Aralık 2026', Decimal('1650.00'), True, ''),
            (('B Blok', 4), 'Aralık 2026', Decimal('1650.00'), False, 'Gecikmiş dönem ödemesi'),
        ]
        for (blok, no), donem, tutar, odendi, aciklama in aidat_senaryo:
            Aidat.objects.create(
                daire=daire_map[(blok, no)],
                donem=donem,
                tutar=tutar,
                odendi_mi=odendi,
                odeme_tarihi=(simdi - timedelta(days=3)) if odendi else None,
                aciklama=aciklama,
            )

        # 5. Farklı durumlarda (cozuldu, islemde, yeni) 3 ortak alan arızası
        OrtakAlanArizasi.objects.create(
            daire=daire_map[('A Blok', 1)],
            bildiren_kullanici=sakin,
            kategori=OrtakAlanArizasi.Kategori.KORIDOR_AYDINLATMA,
            konum_detay='A Blok 2. Kat Koridor',
            aciklama='Merdiven sensörlü lambası yanıp sönüyor.',
            durum=OrtakAlanArizasi.Durum.COZULDU,
            atanan_gorevli=gorevli,
            cozum_notu='Sensörlü LED armatür yenisiyle değiştirildi ve test edildi.',
        )
        OrtakAlanArizasi.objects.create(
            daire=daire_map[('A Blok', 1)],
            bildiren_kullanici=sakin,
            kategori=OrtakAlanArizasi.Kategori.ASANSOR,
            konum_detay='A Blok Ana Asansör',
            aciklama='Asansör kapısı kapanırken yavaş hareket ediyor.',
            durum=OrtakAlanArizasi.Durum.ISLEMDE,
            atanan_gorevli=gorevli,
        )
        OrtakAlanArizasi.objects.create(
            daire=daire_map[('B Blok', 2)],
            bildiren_kullanici=sakin,
            kategori=OrtakAlanArizasi.Kategori.OTOPARK_KAPI,
            konum_detay='Site Ana Otopark Girişi',
            aciklama='Otopark bariyeri uzaktan kumandaya geç tepki veriyor.',
            durum=OrtakAlanArizasi.Durum.YENI,
            atanan_gorevli=gorevli,
        )

        # 6. 1 adet aktif site duyurusu
        Duyuru.objects.create(
            baslik='Aralık Ayı Genel Bakım ve Aidat Hatırlatması',
            icerik=(
                'Değerli site sakinlerimiz, bu hafta sonu 10:00-13:00 saatleri arasında '
                'asansör ve hidrofor periyodik bakımı yapılacaktır. Aidat ödemelerinizi '
                'ay sonuna kadar tamamlamanızı rica ederiz.'
            ),
            onem_derecesi=Duyuru.OnemDerecesi.ONEMLI,
            olusturan=yonetici,
            yayin_tarihi=simdi - timedelta(hours=4),
            aktif_mi=True,
        )

        # 7. 3 adet kapı giriş-çıkış kaydı (2 araç, 1 yaya)
        ZiyaretciKaydi.objects.create(
            giris_tipi=ZiyaretciKaydi.GirisTipi.ARAC,
            ad_soyad=sakin.ad_soyad,
            plaka='20 PAU 305',
            daire=daire_map[('A Blok', 1)],
            ziyaret_nedeni=ZiyaretciKaydi.ZiyaretNedeni.MISAFIR,
            aciklama='Kayıtlı sakin aracı girişi',
            kaydeden_guvenlik=guvenlik,
        )
        ZiyaretciKaydi.objects.create(
            giris_tipi=ZiyaretciKaydi.GirisTipi.YAYA,
            ad_soyad='Yaya Kurye',
            plaka='',
            daire=daire_map[('B Blok', 3)],
            ziyaret_nedeni=ZiyaretciKaydi.ZiyaretNedeni.KURYE,
            aciklama='Kargo teslimatı',
            kaydeden_guvenlik=guvenlik,
        )
        ZiyaretciKaydi.objects.create(
            giris_tipi=ZiyaretciKaydi.GirisTipi.ARAC,
            ad_soyad='Teknik Servis Ekibi',
            plaka='20 SRV 412',
            daire=daire_map[('A Blok', 4)],
            ziyaret_nedeni=ZiyaretciKaydi.ZiyaretNedeni.SERVIS,
            aciklama='Kombi bakım servisi',
            cikis_saati=simdi - timedelta(minutes=25),
            kaydeden_guvenlik=guvenlik,
        )

        self.stdout.write(
            self.style.SUCCESS(
                'Temiz demo veritabanı hazırlandı: 4 kullanıcı (şifre: 5151), '
                '20 daire (A/B Blok 1-10), 1 plaka (20 PAU 305), 10 aidat (7 ödenmiş / 3 ödenmemiş), '
                '3 arıza, 1 aktif duyuru ve 3 kapı giriş kaydı.'
            )
        )
