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

        self.daire1 = Daire.objects.create(blok='A Blok', daire_no=1, sakin=self.sakin1)
        self.daire2 = Daire.objects.create(blok='B Blok', daire_no=2, sakin=self.sakin2)

    def test_login_ekraninda_demo_kutusu_yok(self):
        yanit = self.client.get(reverse('login'))
        self.assertEqual(yanit.status_code, 200)
        self.assertNotContains(yanit, 'Demo Test Hesapları')
        self.assertNotContains(yanit, 'Site2026!')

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
        misafir_yanit = self.client.get(reverse('yonetici:dashboard'))
        self.assertEqual(misafir_yanit.status_code, 302)
        self.assertIn(reverse('login'), misafir_yanit.url)

        self.client.force_login(self.sakin1)
        self.assertEqual(self.client.get(reverse('yonetici:dashboard')).status_code, 403)
        self.assertEqual(self.client.get(reverse('personel:panel')).status_code, 403)

        self.client.force_login(self.gorevli1)
        self.assertEqual(self.client.get(reverse('yonetici:dashboard')).status_code, 403)
        self.assertEqual(self.client.get(reverse('sakin:dashboard')).status_code, 403)
        self.assertEqual(
            self.client.post(reverse('personel:ziyaretci_ekle'), {}).status_code,
            403,
        )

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

        self.client.post(reverse('yonetici:aidat_durum_degistir', args=[aidat.pk]))
        aidat.refresh_from_db()
        self.assertTrue(aidat.odendi_mi)
        self.assertIsNotNone(aidat.odeme_tarihi)

        self.client.post(reverse('yonetici:aidat_durum_degistir', args=[aidat.pk]))
        aidat.refresh_from_db()
        self.assertFalse(aidat.odendi_mi)
        self.assertIsNone(aidat.odeme_tarihi)

    def test_blok_filtreleri_kullanici_daire_ve_aidat(self):
        Aidat.objects.create(daire=self.daire1, donem='Şubat 2027', tutar=Decimal('1111.00'))
        Aidat.objects.create(daire=self.daire2, donem='Şubat 2027', tutar=Decimal('2222.00'))

        self.client.force_login(self.yonetici)

        daire_yanit = self.client.get(reverse('yonetici:kullanici_daire_list'), {'blok': 'B Blok'})
        self.assertEqual(daire_yanit.status_code, 200)
        self.assertEqual(list(daire_yanit.context['daireler']), [self.daire2])

        aidat_yanit = self.client.get(reverse('yonetici:aidat_list'), {'blok': 'A Blok'})
        self.assertEqual(aidat_yanit.status_code, 200)
        self.assertEqual(list(aidat_yanit.context['aidatlar']), [Aidat.objects.get(daire=self.daire1)])
        self.assertContains(aidat_yanit, '1111,00')
        self.assertNotContains(aidat_yanit, '2222,00')

    def test_ariza_8_secenek_gorevli_ve_cozum_notu_duzenleme(self):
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

        # Yönetici görevli1'e atasın
        self.client.force_login(self.yonetici)
        self.client.post(
            reverse('yonetici:ariza_gorevli_ata', args=[ariza.pk]),
            {'atanan_gorevli': self.gorevli1.pk},
        )
        ariza.refresh_from_db()
        self.assertEqual(ariza.atanan_gorevli, self.gorevli1)

        # Çözülmemiş arızanın çözüm notu düzenlenemez
        yanit_erken = self.client.post(
            reverse('yonetici:ariza_cozum_notu_duzenle', args=[ariza.pk]),
            {'cozum_notu': 'Erken not'},
            follow=True,
        )
        self.assertContains(yanit_erken, 'Yalnızca çözüldü durumundaki arızaların çözüm notu düzenlenebilir.')
        ariza.refresh_from_db()
        self.assertEqual(ariza.cozum_notu, '')

        # Başka görevli (gorevli2) bu arızayı güncelleyemez (404)
        self.client.force_login(self.gorevli2)
        self.assertEqual(
            self.client.post(
                reverse('personel:ariza_durum_guncelle', args=[ariza.pk]),
                {'aksiyon': 'islemde'},
            ).status_code,
            404,
        )

        # gorevli1 işleme alır ve çözer
        self.client.force_login(self.gorevli1)
        self.client.post(
            reverse('personel:ariza_durum_guncelle', args=[ariza.pk]),
            {'aksiyon': 'islemde'},
        )
        ariza.refresh_from_db()
        self.assertEqual(ariza.durum, OrtakAlanArizasi.Durum.ISLEMDE)

        # İşlemde durumundayken çözüm notu düzenleme endpoint'i reddetmeli
        self.client.post(
            reverse('personel:ariza_cozum_notu_duzenle', args=[ariza.pk]),
            {'cozum_notu': 'Henüz çözülmedi'},
        )
        ariza.refresh_from_db()
        self.assertEqual(ariza.cozum_notu, '')

        # Çözüldü olarak işaretle
        self.client.post(
            reverse('personel:ariza_durum_guncelle', args=[ariza.pk]),
            {'aksiyon': 'cozuldu', 'cozum_notu': 'İlk çözüm notu'},
        )
        ariza.refresh_from_db()
        self.assertEqual(ariza.durum, OrtakAlanArizasi.Durum.COZULDU)
        self.assertEqual(ariza.cozum_notu, 'İlk çözüm notu')

        # gorevli2 başkasının arızasının çözüm notunu düzenleyemez (404)
        self.client.force_login(self.gorevli2)
        self.assertEqual(
            self.client.post(
                reverse('personel:ariza_cozum_notu_duzenle', args=[ariza.pk]),
                {'cozum_notu': 'Yetkisiz not'},
            ).status_code,
            404,
        )

        # gorevli1 kendi çözdüğü arızanın notunu düzenler
        self.client.force_login(self.gorevli1)
        yanit_gorevli_edit = self.client.post(
            reverse('personel:ariza_cozum_notu_duzenle', args=[ariza.pk]),
            {'cozum_notu': 'Görevli tarafından düzeltilmiş not'},
            follow=True,
        )
        self.assertContains(yanit_gorevli_edit, 'Çözüm notu güncellendi.')
        ariza.refresh_from_db()
        self.assertEqual(ariza.durum, OrtakAlanArizasi.Durum.COZULDU)
        self.assertEqual(ariza.cozum_notu, 'Görevli tarafından düzeltilmiş not')

        # Yönetici de çözülmüş arızanın çözüm notunu düzenleyebilir
        self.client.force_login(self.yonetici)
        yanit_yonetici_edit = self.client.post(
            reverse('yonetici:ariza_cozum_notu_duzenle', args=[ariza.pk]),
            {'cozum_notu': 'Yönetici tarafından son düzenleme'},
            follow=True,
        )
        self.assertContains(yanit_yonetici_edit, 'Çözüm notu güncellendi.')
        ariza.refresh_from_db()
        self.assertEqual(ariza.durum, OrtakAlanArizasi.Durum.COZULDU)
        self.assertEqual(ariza.cozum_notu, 'Yönetici tarafından son düzenleme')

    def test_guvenlik_ziyaretci_giris_ve_tek_tikla_cikis(self):
        self.client.force_login(self.guvenlik)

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

        self.client.post(reverse('personel:ziyaretci_cikis', args=[kayit.pk]))
        kayit.refresh_from_db()
        self.assertFalse(kayit.iceride_mi)
        self.assertIsNotNone(kayit.cikis_saati)

    def test_setup_initial_data_komutu_ve_ahmetbnl_girisi(self):
        call_command('setup_initial_data', reset=True)
        # İdempotentlik kontrolü
        call_command('setup_initial_data')

        self.assertEqual(CustomUser.objects.count(), 1)
        ahmet = CustomUser.objects.get(username='Ahmetbnl')
        self.assertEqual(ahmet.role, CustomUser.Role.YONETICI)
        self.assertTrue(ahmet.is_staff)
        self.assertTrue(ahmet.is_superuser)
        self.assertTrue(ahmet.check_password('5151'))

        # Tüm demo veriler temizlenmiş olmalı
        self.assertEqual(Aidat.objects.count(), 0)
        self.assertEqual(OrtakAlanArizasi.objects.count(), 0)
        self.assertEqual(Duyuru.objects.count(), 0)
        self.assertEqual(ZiyaretciKaydi.objects.count(), 0)

        # 4 blok x 40 daire = 160 boş daire, sayısal sıralama [1..40]
        self.assertEqual(Daire.objects.count(), 160)
        self.assertEqual(Daire.objects.filter(sakin__isnull=False).count(), 0)
        for blok in ('A Blok', 'B Blok', 'C Blok', 'D Blok'):
            nolar = list(Daire.objects.filter(blok=blok).values_list('daire_no', flat=True))
            self.assertEqual(nolar, list(range(1, 41)))

        # Ahmetbnl / 5151 ile yönetici girişi
        self.client.logout()
        giris_yanit = self.client.post(
            reverse('login'),
            {'username': 'Ahmetbnl', 'password': '5151'},
        )
        self.assertRedirects(giris_yanit, reverse('yonetici:dashboard'))
