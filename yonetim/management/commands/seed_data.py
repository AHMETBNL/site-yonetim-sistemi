from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import CustomUser
from yonetim.models import Aidat, Daire, Duyuru, OrtakAlanArizasi, ZiyaretciKaydi


class Command(BaseCommand):
    help = 'Site Yönetim Sistemi için örnek demo verileri veritabanına ekler.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Mevcut demo kayıtlarını temizleyip yeniden oluşturur.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options['reset']:
            ZiyaretciKaydi.objects.all().delete()
            Duyuru.objects.all().delete()
            OrtakAlanArizasi.objects.all().delete()
            Aidat.objects.all().delete()
            Daire.objects.all().delete()
            CustomUser.objects.filter(is_superuser=False).delete()
            self.stdout.write(self.style.WARNING('Mevcut demo veriler temizlendi.'))

        sifre = 'Site2026!'

        # 1. Kullanıcılar: 1 Yönetici, 4 Site Sakini, 1 Apartman Görevlisi, 1 Güvenlik
        yonetici = self._kullanici_al_veya_olustur(
            username='yonetici',
            first_name='Ahmet',
            last_name='Yılmaz',
            phone='0532 100 00 01',
            role=CustomUser.Role.YONETICI,
            password=sifre,
        )

        sakinler = [
            self._kullanici_al_veya_olustur(
                username='sakin1',
                first_name='Mehmet',
                last_name='Kaya',
                phone='0533 200 00 01',
                role=CustomUser.Role.SAKIN,
                password=sifre,
            ),
            self._kullanici_al_veya_olustur(
                username='sakin2',
                first_name='Ayşe',
                last_name='Demir',
                phone='0533 200 00 02',
                role=CustomUser.Role.SAKIN,
                password=sifre,
            ),
            self._kullanici_al_veya_olustur(
                username='sakin3',
                first_name='Can',
                last_name='Öztürk',
                phone='0533 200 00 03',
                role=CustomUser.Role.SAKIN,
                password=sifre,
            ),
            self._kullanici_al_veya_olustur(
                username='sakin4',
                first_name='Zeynep',
                last_name='Şahin',
                phone='0533 200 00 04',
                role=CustomUser.Role.SAKIN,
                password=sifre,
            ),
        ]

        gorevli = self._kullanici_al_veya_olustur(
            username='gorevli',
            first_name='Hasan',
            last_name='Arslan',
            phone='0535 300 00 01',
            role=CustomUser.Role.GOREVLI,
            password=sifre,
        )

        guvenlik = self._kullanici_al_veya_olustur(
            username='guvenlik',
            first_name='Ali',
            last_name='Yıldız',
            phone='0536 400 00 01',
            role=CustomUser.Role.GUVENLIK,
            password=sifre,
        )

        # 2. 4 Daire ve Sakin Eşleştirmeleri
        daire_tanimlari = [
            ('A Blok', '1', sakinler[0]),
            ('A Blok', '2', sakinler[1]),
            ('B Blok', '1', sakinler[2]),
            ('B Blok', '2', sakinler[3]),
        ]
        daireler = []
        for blok, daire_no, sakin in daire_tanimlari:
            daire, _ = Daire.objects.update_or_create(
                blok=blok,
                daire_no=daire_no,
                defaults={'sakin': sakin},
            )
            daireler.append(daire)

        # 3. 2 Dönemlik Karışık Ödenmiş / Ödenmemiş Aidatlar
        simdi = timezone.now()
        aidat_tanimlari = [
            (daireler[0], 'Kasım 2026', Decimal('1500.00'), True, simdi - timedelta(days=25)),
            (daireler[1], 'Kasım 2026', Decimal('1500.00'), True, simdi - timedelta(days=22)),
            (daireler[2], 'Kasım 2026', Decimal('1500.00'), False, None),
            (daireler[3], 'Kasım 2026', Decimal('1500.00'), True, simdi - timedelta(days=19)),
            (daireler[0], 'Aralık 2026', Decimal('1750.00'), False, None),
            (daireler[1], 'Aralık 2026', Decimal('1750.00'), True, simdi - timedelta(days=3)),
            (daireler[2], 'Aralık 2026', Decimal('1750.00'), False, None),
            (daireler[3], 'Aralık 2026', Decimal('1750.00'), False, None),
        ]
        for daire, donem, tutar, odendi_mi, odeme_tarihi in aidat_tanimlari:
            Aidat.objects.get_or_create(
                daire=daire,
                donem=donem,
                defaults={
                    'tutar': tutar,
                    'odendi_mi': odendi_mi,
                    'odeme_tarihi': odeme_tarihi,
                },
            )

        # 4. 3 Farklı Ortak Alan Arızası
        ariza_tanimlari = [
            {
                'daire': daireler[0],
                'bildiren_kullanici': sakinler[0],
                'kategori': OrtakAlanArizasi.Kategori.ASANSOR,
                'konum_detay': 'A Blok Ana Asansör',
                'aciklama': 'Asansör 3. katta dururken hafif sarsıntı yapıyor ve kapı geç kapanıyor.',
                'durum': OrtakAlanArizasi.Durum.YENI,
                'atanan_gorevli': gorevli,
                'cozum_notu': '',
            },
            {
                'daire': daireler[1],
                'bildiren_kullanici': sakinler[1],
                'kategori': OrtakAlanArizasi.Kategori.KORIDOR_AYDINLATMA,
                'konum_detay': 'A Blok 2. Kat Merdiven Boşluğu',
                'aciklama': 'Hareket sensörlü tavan lambası yanmıyor, akşam saatlerinde karanlık kalıyor.',
                'durum': OrtakAlanArizasi.Durum.ISLEMDE,
                'atanan_gorevli': gorevli,
                'cozum_notu': '',
            },
            {
                'daire': daireler[2],
                'bildiren_kullanici': sakinler[2],
                'kategori': OrtakAlanArizasi.Kategori.OTOPARK_KAPI,
                'konum_detay': 'Site Ana Araç Giriş Bariyeri',
                'aciklama': 'Otomatik bariyer kumanda ile açıldıktan sonra kapanmada gecikme yaşanıyor.',
                'durum': OrtakAlanArizasi.Durum.COZULDU,
                'atanan_gorevli': gorevli,
                'cozum_notu': 'Fotosel sensörü temizlendi ve bariyer motor ayarı yapıldı.',
            },
        ]
        for veri in ariza_tanimlari:
            OrtakAlanArizasi.objects.get_or_create(
                daire=veri['daire'],
                kategori=veri['kategori'],
                konum_detay=veri['konum_detay'],
                defaults=veri,
            )

        # 5. 3 Duyuru
        duyuru_tanimlari = [
            {
                'baslik': 'Su Deposu Bakımı ve Kısa Süreli Kesinti',
                'icerik': (
                    'Değerli site sakinlerimiz, hidrofor ve ana su deposu yıllık temizlik çalışması '
                    'nedeniyle yarın 10:00 - 13:00 saatleri arasında su kesintisi uygulanacaktır.'
                ),
                'onem_derecesi': Duyuru.OnemDerecesi.ACIL,
                'olusturan': yonetici,
                'yayin_tarihi': simdi - timedelta(hours=3),
            },
            {
                'baslik': 'Aralık 2026 Aidat Ödemeleri Hakkında',
                'icerik': (
                    'Aralık dönemi aidat tutarları sisteme tanımlanmıştır. Ödemelerinizi ayın 15. '
                    'gününe kadar site yönetimi hesabına gerçekleştirmenizi rica ederiz.'
                ),
                'onem_derecesi': Duyuru.OnemDerecesi.ONEMLI,
                'olusturan': yonetici,
                'yayin_tarihi': simdi - timedelta(days=2),
            },
            {
                'baslik': 'Bahçe Peyzaj ve Kış Budama Çalışmaları',
                'icerik': (
                    'Site bahçe alanındaki ağaç budama ve çevre düzenleme çalışmaları bu hafta içi '
                    'tamamlanacaktır. Araçlarınızı yürüyüş yollarına park etmemeniz önemle rica olunur.'
                ),
                'onem_derecesi': Duyuru.OnemDerecesi.NORMAL,
                'olusturan': yonetici,
                'yayin_tarihi': simdi - timedelta(days=5),
            },
        ]
        for veri in duyuru_tanimlari:
            Duyuru.objects.get_or_create(
                baslik=veri['baslik'],
                defaults=veri,
            )

        # 6. 3 Ziyaretçi Kaydı (2 içeride aktif, 1 çıkış yapmış)
        ziyaretci_tanimlari = [
            {
                'ad_soyad': 'Emre Aksoy',
                'giris_tipi': ZiyaretciKaydi.GirisTipi.ARAC,
                'plaka': '34 KLM 482',
                'daire': daireler[0],
                'ziyaret_nedeni': ZiyaretciKaydi.ZiyaretNedeni.MISAFIR,
                'cikis_saati': None,
                'kaydeden_guvenlik': guvenlik,
            },
            {
                'ad_soyad': 'Murat Çelik',
                'giris_tipi': ZiyaretciKaydi.GirisTipi.YAYA,
                'plaka': '',
                'daire': daireler[2],
                'ziyaret_nedeni': ZiyaretciKaydi.ZiyaretNedeni.KURYE,
                'cikis_saati': None,
                'kaydeden_guvenlik': guvenlik,
            },
            {
                'ad_soyad': 'Serkan Polat',
                'giris_tipi': ZiyaretciKaydi.GirisTipi.ARAC,
                'plaka': '06 ZRT 915',
                'daire': daireler[1],
                'ziyaret_nedeni': ZiyaretciKaydi.ZiyaretNedeni.SERVIS,
                'cikis_saati': simdi - timedelta(hours=1),
                'kaydeden_guvenlik': guvenlik,
            },
        ]
        for veri in ziyaretci_tanimlari:
            ZiyaretciKaydi.objects.get_or_create(
                ad_soyad=veri['ad_soyad'],
                daire=veri['daire'],
                defaults=veri,
            )

        self.stdout.write(
            self.style.SUCCESS(
                'Demo veriler başarıyla yüklendi: 1 Yönetici, 4 Daire/Sakin, 1 Görevli, '
                '1 Güvenlik, 8 Aidat, 3 Ortak Alan Arızası, 3 Duyuru, 3 Ziyaretçi Kaydı.'
            )
        )

    def _kullanici_al_veya_olustur(self, username, first_name, last_name, phone, role, password):
        user, created = CustomUser.objects.get_or_create(
            username=username,
            defaults={
                'first_name': first_name,
                'last_name': last_name,
                'phone': phone,
                'role': role,
            },
        )
        if created:
            user.set_password(password)
            user.save()
        else:
            degisti = False
            for alan, deger in (
                ('first_name', first_name),
                ('last_name', last_name),
                ('phone', phone),
                ('role', role),
            ):
                if getattr(user, alan) != deger:
                    setattr(user, alan, deger)
                    degisti = True
            if degisti:
                user.save()
        return user
