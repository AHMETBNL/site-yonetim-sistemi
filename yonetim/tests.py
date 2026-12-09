from decimal import Decimal

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import CustomUser
from yonetim.models import Aidat, Daire, Duyuru, OrtakAlanArizasi, ZiyaretciKaydi


class SiteYonetimSistemiTestCase(TestCase):
    def setUp(self):
        self.sifre = 'Site2026!'
        self.yonetici = CustomUser.objects.create_user(
            username='yonetici_t',
            password=self.sifre,
            first_name='Ahmet',
            last_name='Yılmaz',
            role=CustomUser.Role.YONETICI,
        )
        self.sakin1 = CustomUser.objects.create_user(
            username='sakin_t1',
            password=self.sifre,
            first_name='Mehmet',
            last_name='Kaya',
            role=CustomUser.Role.SAKIN,
        )
        self.sakin2 = CustomUser.objects.create_user(
            username='sakin_t2',
            password=self.sifre,
            first_name='Ayşe',
            last_name='Demir',
            role=CustomUser.Role.SAKIN,
        )
        self.gorevli1 = CustomUser.objects.create_user(
            username='gorevli_t1',
            password=self.sifre,
            first_name='Hasan',
            last_name='Arslan',
            role=CustomUser.Role.GOREVLI,
        )
        self.gorevli2 = CustomUser.objects.create_user(
            username='gorevli_t2',
            password=self.sifre,
            first_name='Veli',
            last_name='Korkmaz',
            role=CustomUser.Role.GOREVLI,
        )
        self.guvenlik = CustomUser.objects.create_user(
            username='guvenlik_t',
            password=self.sifre,
            first_name='Ali',
            last_name='Yıldız',
            role=CustomUser.Role.GUVENLIK,
        )

        self.daire1 = Daire.objects.create(blok='A Blok', daire_no='1', sakin=self.sakin1)
        self.daire2 = Daire.objects.create(blok='B Blok', daire_no='2', sakin=self.sakin2)

    def test_rol_bazli_giris_yonlendirmesi(self):
        beklenenler = [
            (self.yonetici.username, reverse('yonetici:dashboard')),
            (self.sakin1.username, reverse('sakin:dashboard')),
            (self.gorevli1.username, reverse('personel:panel')),
            (self.guvenlik.username, reverse('personel:panel')),
        ]
        for kullanici_adi, hedef_url in beklenenler:
            self.client.logout()
            yanit = self.client.post(
                reverse('login'),
                {'username': kullanici_adi, 'password': self.sifre},
            )
            self.assertRedirects(yanit, hedef_url)

    def test_yetkisiz_panel_erisimleri_403_doner(self):
        # Giriş yapmayan kullanıcı login ekranına gider
        misafir_yanit = self.client.get(reverse('yonetici:dashboard'))
        self.assertEqual(misafir_yanit.status_code, 302)
        self.assertIn(reverse('login'), misafir_yanit.url)

        # Site sakini yönetici ve personel paneline erişemez
        self.client.force_login(self.sakin1)
        self.assertEqual(self.client.get(reverse('yonetici:dashboard')).status_code, 403)
        self.assertEqual(self.client.get(reverse('personel:panel')).status_code, 403)

        # Görevli yönetici ve sakin paneline, ayrıca güvenlik endpoint'ine erişemez
        self.client.force_login(self.gorevli1)
        self.assertEqual(self.client.get(reverse('yonetici:dashboard')).status_code, 403)
        self.assertEqual(self.client.get(reverse('sakin:dashboard')).status_code, 403)
        self.assertEqual(
            self.client.post(reverse('personel:ziyaretci_ekle'), {}).status_code,
            403,
        )

        # Güvenlik yönetici, sakin ve görevli aksiyonuna erişemez
        self.client.force_login(self.guvenlik)
        self.assertEqual(self.client.get(reverse('yonetici:dashboard')).status_code, 403)
        self.assertEqual(self.client.get(reverse('sakin:dashboard')).status_code, 403)

    def test_sakin_veri_gizliligi_aidat_ve_ariza(self):
        Aidat.objects.create(daire=self.daire1, donem='Aralık 2026', tutar=Decimal('1200.00'))
        Aidat.objects.create(daire=self.daire2, donem='Aralık 2026', tutar=Decimal('9999.00'))

        OrtakAlanArizasi.objects.create(
            daire=self.daire1,
            bildiren_kullanici=self.sakin1,
            kategori=OrtakAlanArizasi.Kategori.ASANSOR,
            konum_detay='A Blok Asansör Gizli1',
            aciklama='Sakin 1 arızası',
        )
        OrtakAlanArizasi.objects.create(
            daire=self.daire2,
            bildiren_kullanici=self.sakin2,
            kategori=OrtakAlanArizasi.Kategori.SU_HIDROFOR,
            konum_detay='B Blok Hidrofor Gizli2',
            aciklama='Sakin 2 arızası',
        )

        self.client.force_login(self.sakin1)
        aidat_yanit = self.client.get(reverse('sakin:aidatlarim'))
        self.assertContains(aidat_yanit, '1200,00')
        self.assertNotContains(aidat_yanit, '9999,00')

        ariza_yanit = self.client.get(reverse('sakin:arizalar'))
        self.assertContains(ariza_yanit, 'A Blok Asansör Gizli1')
        self.assertNotContains(ariza_yanit, 'B Blok Hidrofor Gizli2')
        self.assertContains(
            ariza_yanit,
            'Bu alan yalnızca site ortak alanlarındaki arızalar içindir. Daire içi arızalar site yönetiminin sorumluluğunda değildir.',
        )

    def test_toplu_aidat_olusturma_ve_odeme_durumu_degistirme(self):
        self.client.force_login(self.yonetici)

        # Önceden daire1 için Ocak 2027 mevcut olsun; toplu oluşturma mükerrer üretmemeli
        Aidat.objects.create(daire=self.daire1, donem='Ocak 2027', tutar=Decimal('1800.00'))
        yanit = self.client.post(
            reverse('yonetici:aidat_toplu_olustur'),
            {'donem': 'Ocak 2027', 'tutar': '1800.00'},
        )
        self.assertRedirects(yanit, reverse('yonetici:aidat_list'))
        self.assertEqual(Aidat.objects.filter(donem='Ocak 2027').count(), 2)

        aidat = Aidat.objects.get(daire=self.daire2, donem='Ocak 2027')
        self.assertFalse(aidat.odendi_mi)
        self.assertIsNone(aidat.odeme_tarihi)

        # Tek tıkla ödedi yap
        self.client.post(reverse('yonetici:aidat_durum_degistir', args=[aidat.pk]))
        aidat.refresh_from_db()
        self.assertTrue(aidat.odendi_mi)
        self.assertIsNotNone(aidat.odeme_tarihi)

        # Tek tıkla ödenmedi yap
        self.client.post(reverse('yonetici:aidat_durum_degistir', args=[aidat.pk]))
        aidat.refresh_from_db()
        self.assertFalse(aidat.odendi_mi)
        self.assertIsNone(aidat.odeme_tarihi)

    def test_ariza_8_secenek_ve_gorevli_akisi(self):
        self.assertEqual(len(OrtakAlanArizasi.Kategori.choices), 8)

        # Geçersiz kategori reddedilmeli
        self.client.force_login(self.sakin1)
        self.client.post(
            reverse('sakin:arizalar'),
            {
                'daire': self.daire1.pk,
                'kategori': 'gecersiz_serbest_metin',
                'konum_detay': 'A Blok',
                'aciklama': 'Test',
            },
        )
        self.assertEqual(OrtakAlanArizasi.objects.count(), 0)

        # Geçerli bildirim oluştur
        self.client.post(
            reverse('sakin:arizalar'),
            {
                'daire': self.daire1.pk,
                'kategori': OrtakAlanArizasi.Kategori.DIYAFON_KAMERA,
                'konum_detay': 'A Blok Giriş Kapısı',
                'aciklama': 'Diyafon zili çalmıyor.',
            },
        )
        ariza = OrtakAlanArizasi.objects.get()
        self.assertEqual(ariza.bildiren_kullanici, self.sakin1)
        self.assertEqual(ariza.durum, OrtakAlanArizasi.Durum.YENI)

        # Yönetici görevli1'e atasın
        self.client.force_login(self.yonetici)
        self.client.post(
            reverse('yonetici:ariza_gorevli_ata', args=[ariza.pk]),
            {'atanan_gorevli': self.gorevli1.pk},
        )
        ariza.refresh_from_db()
        self.assertEqual(ariza.atanan_gorevli, self.gorevli1)

        # Başka görevli (gorevli2) bu arızayı güncelleyemez (404)
        self.client.force_login(self.gorevli2)
        self.assertEqual(
            self.client.post(
                reverse('personel:ariza_durum_guncelle', args=[ariza.pk]),
                {'aksiyon': 'islemde'},
            ).status_code,
            404,
        )

        # gorevli1 işleme alıp çözüm notuyla çözer
        self.client.force_login(self.gorevli1)
        self.client.post(
            reverse('personel:ariza_durum_guncelle', args=[ariza.pk]),
            {'aksiyon': 'islemde'},
        )
        ariza.refresh_from_db()
        self.assertEqual(ariza.durum, OrtakAlanArizasi.Durum.ISLEMDE)

        self.client.post(
            reverse('personel:ariza_durum_guncelle', args=[ariza.pk]),
            {'aksiyon': 'cozuldu', 'cozum_notu': 'Kablo bağlantısı yenilendi.'},
        )
        ariza.refresh_from_db()
        self.assertEqual(ariza.durum, OrtakAlanArizasi.Durum.COZULDU)
        self.assertEqual(ariza.cozum_notu, 'Kablo bağlantısı yenilendi.')

    def test_guvenlik_ziyaretci_giris_ve_tek_tikla_cikis(self):
        self.client.force_login(self.guvenlik)

        # Araçlı girişte plaka boşsa kayıt oluşmamalı
        yanit_hata = self.client.post(
            reverse('personel:ziyaretci_ekle'),
            {
                'giris_tipi': ZiyaretciKaydi.GirisTipi.ARAC,
                'ad_soyad': 'Burak Yılmaz',
                'plaka': '',
                'daire': self.daire1.pk,
                'ziyaret_nedeni': ZiyaretciKaydi.ZiyaretNedeni.MISAFIR,
            },
        )
        self.assertEqual(yanit_hata.status_code, 200)
        self.assertEqual(ZiyaretciKaydi.objects.count(), 0)

        # Geçerli araçlı giriş (plaka büyük harfe çevrilmeli)
        yanit_ok = self.client.post(
            reverse('personel:ziyaretci_ekle'),
            {
                'giris_tipi': ZiyaretciKaydi.GirisTipi.ARAC,
                'ad_soyad': 'Burak Yılmaz',
                'plaka': '34 abc 777',
                'daire': self.daire1.pk,
                'ziyaret_nedeni': ZiyaretciKaydi.ZiyaretNedeni.MISAFIR,
            },
        )
        self.assertRedirects(yanit_ok, reverse('personel:panel'))
        kayit = ZiyaretciKaydi.objects.get()
        self.assertEqual(kayit.plaka, '34 ABC 777')
        self.assertTrue(kayit.iceride_mi)

        # Tek tıkla çıkış
        self.client.post(reverse('personel:ziyaretci_cikis', args=[kayit.pk]))
        kayit.refresh_from_db()
        self.assertFalse(kayit.iceride_mi)
        self.assertIsNotNone(kayit.cikis_saati)

    def test_seed_data_komutu_idempotent_calisir(self):
        call_command('seed_data', reset=True)
        call_command('seed_data')

        self.assertEqual(Daire.objects.count(), 4)
        self.assertEqual(Aidat.objects.count(), 8)
        self.assertEqual(OrtakAlanArizasi.objects.count(), 3)
        self.assertEqual(Duyuru.objects.count(), 3)
        self.assertEqual(ZiyaretciKaydi.objects.count(), 3)
