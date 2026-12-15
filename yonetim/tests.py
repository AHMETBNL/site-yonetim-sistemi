from datetime import timedelta
from decimal import Decimal

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import CustomUser
from yonetim.models import Aidat, Daire, Duyuru, OrtakAlanArizasi, SakinPlaka, ZiyaretciKaydi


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

    def test_setup_initial_data_komutu_ve_admin_girisi(self):
        call_command('setup_initial_data', reset=True)
        # İdempotentlik kontrolü
        call_command('setup_initial_data')

        self.assertEqual(CustomUser.objects.count(), 1)
        admin_user = CustomUser.objects.get(username='admin')
        self.assertEqual(admin_user.ad_soyad, 'Site Yöneticisi')
        self.assertEqual(admin_user.role, CustomUser.Role.YONETICI)
        self.assertTrue(admin_user.is_staff)
        self.assertTrue(admin_user.is_superuser)
        self.assertTrue(admin_user.check_password('5151'))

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

        # admin / 5151 ile yönetici girişi
        self.client.logout()
        giris_yanit = self.client.post(
            reverse('login'),
            {'username': 'admin', 'password': '5151'},
        )
        self.assertRedirects(giris_yanit, reverse('yonetici:dashboard'))

    def test_web_panellerde_sakin_plaka_yonetimi_ve_gorunumu(self):
        # Güvenlik web panelinden 1 sakine 2 plaka tanımlar
        self.client.force_login(self.guvenlik)
        r1 = self.client.post(
            reverse('personel:sakin_plaka_ekle'),
            {'daire_id': self.daire1.id, 'plaka': '34 web 111', 'arac_bilgisi': 'Ford Focus'},
            follow=True,
        )
        self.assertContains(r1, '34 WEB 111')
        self.client.post(
            reverse('personel:sakin_plaka_ekle'),
            {'daire_id': self.daire1.id, 'plaka': '34 web 222'},
            follow=True,
        )
        self.assertEqual(SakinPlaka.objects.filter(sakin=self.sakin1).count(), 2)

        # Kayıtlı sakin plakasıyla araç girişi
        giris = self.client.post(
            reverse('personel:ziyaretci_ekle'),
            {
                'giris_tipi': ZiyaretciKaydi.GirisTipi.ARAC,
                'plaka': '34 web 111',
                'ziyaret_nedeni': ZiyaretciKaydi.ZiyaretNedeni.MISAFIR,
            },
            follow=True,
        )
        self.assertContains(giris, 'Kayıtlı Sakin Aracı')

        # Yönetici kullanıcı & daire listesinde her iki plaka rozetini görmeli
        self.client.force_login(self.yonetici)
        yonetici_sayfa = self.client.get(reverse('yonetici:kullanici_daire_list'))
        self.assertContains(yonetici_sayfa, '34 WEB 111')
        self.assertContains(yonetici_sayfa, '34 WEB 222')

        # Site sakini kendi ana sayfasında her iki plakayı görmeli
        self.client.force_login(self.sakin1)
        sakin_sayfa = self.client.get(reverse('sakin:dashboard'))
        self.assertContains(sakin_sayfa, 'Kayıtlı Araçlarım / Plakalarım')
        self.assertContains(sakin_sayfa, '34 WEB 111')
        self.assertContains(sakin_sayfa, '34 WEB 222')

        # Güvenlik plaka kaydını silebilmeli
        self.client.force_login(self.guvenlik)
        sp2 = SakinPlaka.objects.get(plaka='34 WEB 222')
        self.client.post(reverse('personel:sakin_plaka_sil', args=[sp2.id]), follow=True)
        self.assertEqual(SakinPlaka.objects.filter(sakin=self.sakin1).count(), 1)

    def test_yonetici_aidat_pdf_raporu_ve_filtreler(self):
        Aidat.objects.create(
            daire=self.daire1,
            donem='Şubat 2027',
            tutar=Decimal('1250.50'),
            odendi_mi=True,
            odeme_tarihi=timezone.now(),
        )
        Aidat.objects.create(
            daire=self.daire2,
            donem='Mart 2027',
            tutar=Decimal('900.00'),
            odendi_mi=False,
        )

        # Sakin yetkisiz olmalı (403)
        self.client.force_login(self.sakin1)
        self.assertEqual(self.client.get(reverse('yonetici:aidat_pdf')).status_code, 403)

        # Yönetici filtreli PDF indirebilmeli
        self.client.force_login(self.yonetici)
        yanit = self.client.get(
            reverse('yonetici:aidat_pdf'),
            {'blok': 'A Blok', 'durum': 'odendi'},
        )
        self.assertEqual(yanit.status_code, 200)
        self.assertEqual(yanit['Content-Type'], 'application/pdf')
        self.assertIn('attachment; filename="site-aidat-raporu-', yanit['Content-Disposition'])
        self.assertTrue(yanit.content.startswith(b'%PDF-'))
        self.assertGreater(len(yanit.content), 1000)

        # Boş sonuç döndüren filtrede de geçerli PDF üretilmeli
        bos_yanit = self.client.get(reverse('yonetici:aidat_pdf'), {'donem': 'Olmayan Dönem'})
        self.assertEqual(bos_yanit.status_code, 200)
        self.assertTrue(bos_yanit.content.startswith(b'%PDF-'))

    def test_duyuru_pasife_al_ve_guncel_tarihle_tekrar_yayinla(self):
        eski_tarih = timezone.now() - timedelta(days=30)
        yeni_tarih = timezone.now() - timedelta(days=2)

        eski_duyuru = Duyuru.objects.create(
            baslik='Eski Aylık Aidat Hatırlatması',
            icerik='Ödemelerinizi ayın 15ine kadar yapınız.',
            onem_derecesi=Duyuru.OnemDerecesi.ONEMLI,
            olusturan=self.yonetici,
            yayin_tarihi=eski_tarih,
            aktif_mi=True,
        )
        yeni_duyuru = Duyuru.objects.create(
            baslik='Güncel Bakım Duyurusu',
            icerik='Asansör bakımı yapılacaktır.',
            onem_derecesi=Duyuru.OnemDerecesi.NORMAL,
            olusturan=self.yonetici,
            yayin_tarihi=yeni_tarih,
            aktif_mi=True,
        )

        # Yönetici eski duyuruyu pasife alır
        self.client.force_login(self.yonetici)
        pasif_yanit = self.client.post(
            reverse('yonetici:duyuru_durum_degistir', args=[eski_duyuru.pk]),
            {'aksiyon': 'pasife_al'},
            follow=True,
        )
        self.assertContains(pasif_yanit, 'duyurusu pasife alındı.')
        eski_duyuru.refresh_from_db()
        self.assertFalse(eski_duyuru.aktif_mi)
        self.assertEqual(eski_duyuru.yayin_tarihi, eski_tarih)

        # Yönetici listesinde hem Yayında hem Pasif görünür; dashboard aktif duyuru sayısı 1 olur
        self.assertContains(pasif_yanit, 'Pasif')
        self.assertContains(pasif_yanit, 'Yayında')
        dash_yanit = self.client.get(reverse('yonetici:dashboard'))
        self.assertEqual(dash_yanit.context['aktif_duyuru_sayisi'], 1)

        # Site sakini pasife alınan duyuruyu görmez
        self.client.force_login(self.sakin1)
        sakin_duyuru = self.client.get(reverse('sakin:duyurular'))
        self.assertContains(sakin_duyuru, yeni_duyuru.baslik)
        self.assertNotContains(sakin_duyuru, eski_duyuru.baslik)
        sakin_dash = self.client.get(reverse('sakin:dashboard'))
        self.assertEqual(sakin_dash.context['son_duyuru'], yeni_duyuru)

        # Yönetici pasif duyuruyu tekrar yayınlar -> tarih güncel zamana çekilir
        self.client.force_login(self.yonetici)
        tekrar_yanit = self.client.post(
            reverse('yonetici:duyuru_durum_degistir', args=[eski_duyuru.pk]),
            {'aksiyon': 'tekrar_yayinla'},
            follow=True,
        )
        self.assertContains(tekrar_yanit, 'güncel tarihle tekrar yayınlandı.')
        eski_duyuru.refresh_from_db()
        self.assertTrue(eski_duyuru.aktif_mi)
        self.assertGreater(eski_duyuru.yayin_tarihi, yeni_tarih)

        # Site sakininde tekrar yayınlanan duyuru güncel tarihle en üstte görünür
        self.client.force_login(self.sakin1)
        sakin_duyuru_sonra = self.client.get(reverse('sakin:duyurular'))
        duyuru_idleri = list(sakin_duyuru_sonra.context['duyurular'].values_list('id', flat=True))
        self.assertEqual(duyuru_idleri, [eski_duyuru.id, yeni_duyuru.id])

    def test_sakin_plaka_web_guncelleme_ve_yonetici_crud(self):
        # Yönetici web üzerinden plaka ekler, günceller ve siler
        self.client.force_login(self.yonetici)
        self.client.post(
            reverse('yonetici:sakin_plaka_ekle'),
            {'sakin_id': self.sakin1.pk, 'plaka': '34 abc 500', 'arac_bilgisi': 'Opel Astra'},
        )
        sp = SakinPlaka.objects.get(plaka='34 ABC 500')
        self.client.post(
            reverse('yonetici:sakin_plaka_ekle'),
            {'sakin_id': self.sakin1.pk, 'plaka': '34 xyz 600', 'arac_bilgisi': 'Honda Civic'},
        )

        # Yönetici plaka günceller
        self.client.post(
            reverse('yonetici:sakin_plaka_guncelle', args=[sp.pk]),
            {'plaka': '34 yeni 501', 'arac_bilgisi': 'Toyota Corolla'},
        )
        sp.refresh_from_db()
        self.assertEqual(sp.plaka, '34 YENI 501')
        self.assertEqual(sp.arac_bilgisi, 'Toyota Corolla')

        # Mükerrer plakaya güncelleme reddedilmeli
        self.client.post(
            reverse('yonetici:sakin_plaka_guncelle', args=[sp.pk]),
            {'plaka': '34 xyz 600', 'arac_bilgisi': 'Çakışan'},
        )
        sp.refresh_from_db()
        self.assertEqual(sp.plaka, '34 YENI 501')

        # Güvenlik de plakayı güncelleyebilir
        self.client.force_login(self.guvenlik)
        self.client.post(
            reverse('personel:sakin_plaka_guncelle', args=[sp.pk]),
            {'plaka': '34 guv 707', 'arac_bilgisi': 'Fiat Egea'},
        )
        sp.refresh_from_db()
        self.assertEqual(sp.plaka, '34 GUV 707')
        self.assertEqual(sp.arac_bilgisi, 'Fiat Egea')

        # Yönetici silebilir
        self.client.force_login(self.yonetici)
        self.client.post(reverse('yonetici:sakin_plaka_sil', args=[sp.pk]))
        self.assertFalse(SakinPlaka.objects.filter(pk=sp.pk).exists())

        # AJAX / JSON canlı modal yükleme ve CRUD doğrulaması (Yönetici + Güvenlik)
        json_yanit = self.client.get(
            reverse('yonetici:sakin_plakalari_json', args=[self.sakin1.pk])
        )
        self.assertEqual(json_yanit.status_code, 200)
        json_veri = json_yanit.json()
        self.assertEqual(len(json_veri['plakalar']), 1)
        self.assertEqual(json_veri['plakalar'][0]['plaka'], '34 XYZ 600')

        ajax_ekle = self.client.post(
            reverse('yonetici:sakin_plaka_ekle'),
            {'sakin_id': self.sakin1.pk, 'plaka': '34 ajx 999', 'arac_bilgisi': 'BMW 320'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(ajax_ekle.status_code, 200)
        self.assertTrue(ajax_ekle.json()['ok'])
        self.assertEqual(len(ajax_ekle.json()['data']['plakalar']), 2)

        yeni_sp = SakinPlaka.objects.get(plaka='34 AJX 999')
        self.client.force_login(self.guvenlik)
        g_json = self.client.get(
            reverse('personel:sakin_plakalari_json', args=[self.sakin1.pk])
        )
        self.assertEqual(g_json.status_code, 200)
        self.assertEqual(len(g_json.json()['plakalar']), 2)

        g_ajax_del = self.client.post(
            reverse('personel:sakin_plaka_sil', args=[yeni_sp.pk]),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(g_ajax_del.status_code, 200)
        self.assertEqual(len(g_ajax_del.json()['data']['plakalar']), 1)

    def test_kullanici_ekle_sifre_tekrari_ve_hatada_form_koruma(self):
        self.client.force_login(self.yonetici)

        # Uyuşmayan şifrelerde sayfa 200 döner ve girilen bilgiler formda korunur
        hata_yanit = self.client.post(
            reverse('yonetici:kullanici_ekle'),
            {
                'first_name': 'Kemal',
                'last_name': 'Sunal',
                'username': 'kemal_sakin',
                'phone': '05331234567',
                'role': CustomUser.Role.SAKIN,
                'daire': self.daire1.pk,
                'password': 'GucluSifre1',
                'password_confirm': 'FarkliSifre2',
            },
        )
        self.assertEqual(hata_yanit.status_code, 200)
        self.assertFalse(CustomUser.objects.filter(username='kemal_sakin').exists())
        self.assertContains(hata_yanit, 'Şifreler birbiriyle eşleşmiyor.')
        self.assertContains(hata_yanit, 'value="Kemal"')
        self.assertContains(hata_yanit, 'value="Sunal"')
        self.assertContains(hata_yanit, 'value="kemal_sakin"')
        self.assertContains(hata_yanit, 'value="05331234567"')

        # Geçerli ve eşleşen şifrelerle kullanıcı oluşturulur
        ok_yanit = self.client.post(
            reverse('yonetici:kullanici_ekle'),
            {
                'first_name': 'Kemal',
                'last_name': 'Sunal',
                'username': 'kemal_sakin',
                'phone': '05331234567',
                'role': CustomUser.Role.SAKIN,
                'password': 'GucluSifre1',
                'password_confirm': 'GucluSifre1',
            },
        )
        self.assertRedirects(ok_yanit, reverse('yonetici:kullanici_daire_list'))
        self.assertTrue(CustomUser.objects.filter(username='kemal_sakin').exists())

    def test_kvkk_giris_cikis_loglarinda_isim_gizleme(self):
        SakinPlaka.objects.create(sakin=self.sakin1, plaka='34 KVK 001')
        kayit_arac = ZiyaretciKaydi.objects.create(
            giris_tipi=ZiyaretciKaydi.GirisTipi.ARAC,
            ad_soyad='Gizli Ziyaretci Ismi',
            plaka='34 KVK 001',
            daire=self.daire1,
            ziyaret_nedeni=ZiyaretciKaydi.ZiyaretNedeni.MISAFIR,
            kaydeden_guvenlik=self.guvenlik,
        )
        ZiyaretciKaydi.objects.create(
            giris_tipi=ZiyaretciKaydi.GirisTipi.YAYA,
            ad_soyad='Gizli Yaya Ismi',
            plaka='',
            daire=self.daire2,
            ziyaret_nedeni=ZiyaretciKaydi.ZiyaretNedeni.MISAFIR,
            kaydeden_guvenlik=self.guvenlik,
        )

        # Güvenlik panelinde kişisel isimler gizli, kategori rozetleri görünür olmalı
        self.client.force_login(self.guvenlik)
        g_yanit = self.client.get(reverse('personel:panel'))
        self.assertNotContains(g_yanit, 'Gizli Ziyaretci Ismi')
        self.assertNotContains(g_yanit, 'Gizli Yaya Ismi')
        self.assertContains(g_yanit, '34 KVK 001')
        self.assertContains(g_yanit, 'Kayıtlı Sakin Aracı')
        self.assertContains(g_yanit, 'Yaya')
        self.assertContains(g_yanit, 'Misafir')

        # Çıkış sonrası Son Çıkış Yapanlar listesinde de isim gizli kalmalı
        self.client.post(reverse('personel:ziyaretci_cikis', args=[kayit_arac.pk]))
        g_sonra = self.client.get(reverse('personel:panel'))
        self.assertNotContains(g_sonra, 'Gizli Ziyaretci Ismi')

        # Yönetici güvenlik kayıtları ve dashboard ekranında da isim gizli olmalı
        self.client.force_login(self.yonetici)
        y_log = self.client.get(reverse('yonetici:guvenlik_kayitlari'))
        self.assertNotContains(y_log, 'Gizli Ziyaretci Ismi')
        self.assertNotContains(y_log, 'Gizli Yaya Ismi')
        self.assertContains(y_log, '34 KVK 001')
        self.assertContains(y_log, 'Kayıtlı Sakin Aracı')

        y_dash = self.client.get(reverse('yonetici:dashboard'))
        self.assertNotContains(y_dash, 'Gizli Yaya Ismi')
        self.assertContains(y_dash, 'Yaya')

    def test_yonetici_site_sakini_silme_ve_koruma_kontrolleri(self):
        # Sakine bağlı plaka, daire ve arıza kaydı oluştur (ProtectedError olmamalı)
        SakinPlaka.objects.create(sakin=self.sakin1, plaka='34 SIL 001', arac_bilgisi='Clio')
        SakinPlaka.objects.create(sakin=self.sakin1, plaka='34 SIL 002')
        ariza = OrtakAlanArizasi.objects.create(
            daire=self.daire1,
            bildiren_kullanici=self.sakin1,
            kategori=OrtakAlanArizasi.Kategori.ASANSOR,
            konum_detay='A Blok Asansör',
            aciklama='Arıza kaydı sakin silinse de kalmalı',
        )

        # Sakin yetkisiz (403)
        self.client.force_login(self.sakin2)
        self.assertEqual(
            self.client.post(reverse('yonetici:kullanici_sil', args=[self.sakin1.pk])).status_code,
            403,
        )

        self.client.force_login(self.yonetici)

        # Yönetici kendini silemez
        self_resp = self.client.post(
            reverse('yonetici:kullanici_sil', args=[self.yonetici.pk]),
            follow=True,
        )
        self.assertContains(self_resp, 'Kendi hesabınızı silemezsiniz.')
        self.assertTrue(CustomUser.objects.filter(pk=self.yonetici.pk).exists())

        # Başka bir yönetici silinemez
        diger_yonetici = CustomUser.objects.create_user(
            username='yonetici_t2',
            password=self.sifre,
            role=CustomUser.Role.YONETICI,
            is_staff=True,
            is_superuser=True,
        )
        admin_resp = self.client.post(
            reverse('yonetici:kullanici_sil', args=[diger_yonetici.pk]),
            follow=True,
        )
        self.assertContains(admin_resp, 'Yönetici rolündeki hesaplar silinemez.')
        self.assertTrue(CustomUser.objects.filter(pk=diger_yonetici.pk).exists())

        # Görevli hesabı bu akıştan silinemez
        gor_resp = self.client.post(
            reverse('yonetici:kullanici_sil', args=[self.gorevli1.pk]),
            follow=True,
        )
        self.assertContains(gor_resp, 'Bu işlem yalnızca site sakini hesapları için geçerlidir.')
        self.assertTrue(CustomUser.objects.filter(pk=self.gorevli1.pk).exists())

        # Site sakini güvenle silinir; plakalar temizlenir, daire boşalır, arıza korunur
        sil_resp = self.client.post(
            reverse('yonetici:kullanici_sil', args=[self.sakin1.pk]),
            follow=True,
        )
        self.assertContains(sil_resp, 'site sakini silindi')
        self.assertFalse(CustomUser.objects.filter(pk=self.sakin1.pk).exists())
        self.assertEqual(SakinPlaka.objects.filter(sakin_id=self.sakin1.pk).count(), 0)
        self.daire1.refresh_from_db()
        self.assertIsNone(self.daire1.sakin)
        ariza.refresh_from_db()
        self.assertIsNone(ariza.bildiren_kullanici)

    def test_web_koyu_tema_butonu_ve_flicker_onleme_scripti(self):
        # Giriş ekranı
        login_resp = self.client.get(reverse('login'))
        self.assertEqual(login_resp.status_code, 200)
        self.assertContains(login_resp, 'site_yonetim_theme')
        self.assertContains(login_resp, 'data-theme-toggle')

        # Yönetici, Sakin ve Güvenlik panellerinde tema geçiş butonu görünür olmalı
        for kullanici, url_name in (
            (self.yonetici, 'yonetici:dashboard'),
            (self.sakin1, 'sakin:dashboard'),
            (self.guvenlik, 'personel:panel'),
        ):
            self.client.force_login(kullanici)
            resp = self.client.get(reverse(url_name))
            self.assertEqual(resp.status_code, 200)
            self.assertContains(resp, 'site_yonetim_theme')
            self.assertContains(resp, 'data-theme-toggle')

    def test_sistem_tasarimi_geri_don_toplamlar_ve_aciklama_notlari(self):
        # Yönetici alt sayfalarında Geri Dön bağlantısı ve kullanıcı adı görünür olmalı
        self.client.force_login(self.yonetici)
        for url_name in (
            'yonetici:kullanici_daire_list',
            'yonetici:aidat_list',
            'yonetici:ariza_list',
            'yonetici:duyuru_list',
            'yonetici:guvenlik_kayitlari',
        ):
            r = self.client.get(reverse(url_name))
            self.assertEqual(r.status_code, 200)
            self.assertContains(r, 'Geri Dön')
            self.assertContains(r, self.yonetici.ad_soyad)

        # Toplu aidat isteğe bağlı açıklama notu + Toplamlar + kırmızı ödenmemiş vurgusu
        self.client.post(
            reverse('yonetici:aidat_toplu_olustur'),
            {
                'donem': 'Nisan 2027',
                'tutar': '2000.00',
                'aciklama': 'Bahar bakım ve genel gider notu',
            },
        )
        a1 = Aidat.objects.get(daire=self.daire1, donem='Nisan 2027')
        self.assertEqual(a1.aciklama, 'Bahar bakım ve genel gider notu')
        self.client.post(reverse('yonetici:aidat_durum_degistir', args=[a1.pk]))

        aidat_sayfa = self.client.get(reverse('yonetici:aidat_list'))
        self.assertContains(aidat_sayfa, 'Toplamlar')
        self.assertContains(aidat_sayfa, 'Ödenen Toplam Tutar')
        self.assertContains(aidat_sayfa, 'Ödenmeyen / Gecikmiş Toplam')
        self.assertContains(aidat_sayfa, 'table-row-unpaid')
        self.assertContains(aidat_sayfa, 'Bahar bakım ve genel gider notu')

        # PDF çıktısı yönetici adı ve toplamlar ile hatasız üretilmeli
        pdf_resp = self.client.get(reverse('yonetici:aidat_pdf'))
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertTrue(pdf_resp.content.startswith(b'%PDF-'))

        # Site sakini alt sayfalarında Geri Dön bağlantısı olmalı
        self.client.force_login(self.sakin1)
        for url_name in ('sakin:aidatlarim', 'sakin:arizalar', 'sakin:duyurular'):
            sr = self.client.get(reverse(url_name))
            self.assertEqual(sr.status_code, 200)
            self.assertContains(sr, 'Geri Dön')

        # Güvenlik ziyaretçi kaydında isteğe bağlı açıklama notu kaydedilir, isim gizli kalır
        self.client.force_login(self.guvenlik)
        self.client.post(
            reverse('personel:ziyaretci_ekle'),
            {
                'giris_tipi': ZiyaretciKaydi.GirisTipi.YAYA,
                'ad_soyad': 'Sakli Misafir',
                'daire': self.daire1.pk,
                'ziyaret_nedeni': ZiyaretciKaydi.ZiyaretNedeni.MISAFIR,
                'aciklama': 'Ön kayıtlı misafir notu',
            },
        )
        g_sayfa = self.client.get(reverse('personel:panel'))
        self.assertContains(g_sayfa, 'Ön kayıtlı misafir notu')
        self.assertNotContains(g_sayfa, 'Sakli Misafir')

    def test_analitik_grafikler_demo_verisi_ve_tek_tikla_giris(self):
        # DEMO_QUICK_LOGIN=True iken 4 rol butonu ve şifre göz ikonu görünür, False iken gizlenir
        with override_settings(DEMO_QUICK_LOGIN=True):
            r_acik = self.client.get(reverse('login'))
            self.assertContains(r_acik, 'Tek Tıkla Demo Girişi')
            self.assertContains(r_acik, 'data-toggle-password')
            self.assertContains(r_acik, 'data-demo-username="admin"')
            self.assertNotContains(r_acik, 'Ahmetbnl')
            self.assertContains(r_acik, 'data-demo-username="guvenlik1"')
            self.assertContains(r_acik, 'data-demo-username="sakin1"')
            self.assertContains(r_acik, 'data-demo-username="gorevli1"')

        with override_settings(DEMO_QUICK_LOGIN=False):
            r_kapali = self.client.get(reverse('login'))
            self.assertNotContains(r_kapali, 'Tek Tıkla Demo Girişi')

        # setup_demo_data komutu 4 rol (admin), 20 daire ve grafik verilerini doğru oluşturur
        call_command('setup_demo_data')
        self.assertEqual(CustomUser.objects.count(), 4)
        self.assertFalse(CustomUser.objects.filter(username='Ahmetbnl').exists())
        self.assertEqual(CustomUser.objects.get(username='admin').ad_soyad, 'Site Yöneticisi')
        self.assertEqual(Daire.objects.count(), 20)
        self.assertTrue(SakinPlaka.objects.filter(plaka='20 PAU 305').exists())

        for u_name in ('admin', 'guvenlik1', 'sakin1', 'gorevli1'):
            self.client.logout()
            login_resp = self.client.post(
                reverse('login'), {'username': u_name, 'password': '5151'}
            )
            self.assertEqual(login_resp.status_code, 302)

        # Yönetici dashboard yalnızca 2 finansal grafiği gösterir (sağdaki 2 grafik kaldırıldı)
        self.client.force_login(CustomUser.objects.get(username='admin'))
        dash = self.client.get(reverse('yonetici:dashboard'))
        self.assertEqual(dash.status_code, 200)
        self.assertContains(dash, 'chartAidatPie')
        self.assertContains(dash, 'chartBlokBar')
        self.assertNotContains(dash, 'chartArizaPie')
        self.assertNotContains(dash, 'chartKapiBar')
        self.assertEqual(dash.context['analitik']['aidat_dagilim']['odenen_yuzde'], 70)
        self.assertEqual(dash.context['analitik']['aidat_dagilim']['odenmeyen_yuzde'], 30)

        # Çözülen arıza silme kuralları (yeni/işlemde engellenir, çözüldü silinir)
        yeni_ariza = OrtakAlanArizasi.objects.filter(durum=OrtakAlanArizasi.Durum.YENI).first()
        cozuldu_ariza = OrtakAlanArizasi.objects.filter(durum=OrtakAlanArizasi.Durum.COZULDU).first()

        # Yetkisiz sakin 403 alır
        self.client.force_login(CustomUser.objects.get(username='sakin1'))
        self.assertEqual(
            self.client.post(reverse('yonetici:ariza_sil', args=[cozuldu_ariza.pk])).status_code,
            403,
        )

        # Yönetici yeni arızayı silemez
        self.client.force_login(CustomUser.objects.get(username='admin'))
        r_yeni = self.client.post(
            reverse('yonetici:ariza_sil', args=[yeni_ariza.pk]),
            follow=True,
        )
        self.assertContains(r_yeni, 'Yalnızca çözüldü durumundaki ortak alan arızaları silinebilir.')
        self.assertTrue(OrtakAlanArizasi.objects.filter(pk=yeni_ariza.pk).exists())

        # Yönetici çözüldü arızayı silebilir
        r_cozuldu = self.client.post(
            reverse('yonetici:ariza_sil', args=[cozuldu_ariza.pk]),
            follow=True,
        )
        self.assertContains(r_cozuldu, 'çözülmüş arıza kaydı silindi.')
        self.assertFalse(OrtakAlanArizasi.objects.filter(pk=cozuldu_ariza.pk).exists())

    def test_tum_bloklar_metni_ve_duyuru_onemli_checkbox_otomatik_tarih(self):
        # Görev 1: Aidatlar ekranında sabit "160 Daire" metni görünmemeli
        self.client.force_login(self.yonetici)
        aidat_get = self.client.get(reverse('yonetici:aidat_list'))
        self.assertEqual(aidat_get.status_code, 200)
        self.assertContains(aidat_get, '<option value="">Tüm Bloklar</option>')
        self.assertNotContains(aidat_get, '160 Daire')

        # Görev 2 & 3: Duyuru formunda Önemli Duyuru onay kutusu olmalı, manuel tarih ve önem select olmamalı
        duyuru_get = self.client.get(reverse('yonetici:duyuru_list'))
        self.assertEqual(duyuru_get.status_code, 200)
        self.assertContains(duyuru_get, 'Önemli Duyuru')
        self.assertContains(duyuru_get, 'name="onemli_mi"')
        self.assertNotContains(duyuru_get, 'name="yayin_tarihi"')
        self.assertNotContains(duyuru_get, 'name="onem_derecesi"')

        # Onay kutusu işaretlenmeden oluşturulan duyuru 'normal' kaydedilir ve "Normal" rozeti göstermez
        onceki_zaman = timezone.now() - timedelta(seconds=2)
        self.client.post(
            reverse('yonetici:duyuru_list'),
            {'baslik': 'Sade Bilgilendirme', 'icerik': 'Genel site notu.'},
        )
        normal_duyuru = Duyuru.objects.get(baslik='Sade Bilgilendirme')
        self.assertEqual(normal_duyuru.onem_derecesi, Duyuru.OnemDerecesi.NORMAL)
        self.assertGreaterEqual(normal_duyuru.yayin_tarihi, onceki_zaman)

        y_liste = self.client.get(reverse('yonetici:duyuru_list'))
        self.assertNotContains(y_liste, 'badge-normal-soft')
        self.assertNotContains(y_liste, '>Normal<')

        self.client.force_login(self.sakin1)
        s_liste = self.client.get(reverse('sakin:duyurular'))
        self.assertContains(s_liste, 'Sade Bilgilendirme')
        self.assertNotContains(s_liste, 'badge-normal-soft')
        self.assertNotContains(s_liste, 'Normal')
        s_dash = self.client.get(reverse('sakin:dashboard'))
        self.assertNotContains(s_dash, 'badge-normal-soft')

        # Onay kutusu işaretli oluşturulan duyuru 'onemli' kaydedilir ve "Önemli" rozeti gösterir
        self.client.force_login(self.yonetici)
        self.client.post(
            reverse('yonetici:duyuru_list'),
            {
                'baslik': 'Kritik Bakım',
                'icerik': 'Su kesintisi yapılacaktır.',
                'onemli_mi': 'on',
            },
        )
        onemli_duyuru = Duyuru.objects.get(baslik='Kritik Bakım')
        self.assertEqual(onemli_duyuru.onem_derecesi, Duyuru.OnemDerecesi.ONEMLI)

        y_liste2 = self.client.get(reverse('yonetici:duyuru_list'))
        self.assertContains(y_liste2, 'badge-onemli')
        self.assertContains(y_liste2, 'Önemli')

        # Eski tarihli bir duyuru düzenlenince tarih otomatik güncellenir; eski 'acil' kayıtları işaretli açılır
        eski_tarih = timezone.now() - timedelta(days=15)
        acil_duyuru = Duyuru.objects.create(
            baslik='Eski Acil Duyuru',
            icerik='Eski içerik',
            onem_derecesi=Duyuru.OnemDerecesi.ACIL,
            olusturan=self.yonetici,
            yayin_tarihi=eski_tarih,
        )
        edit_get = self.client.get(reverse('yonetici:duyuru_duzenle', args=[acil_duyuru.pk]))
        self.assertEqual(edit_get.status_code, 200)
        self.assertNotContains(edit_get, 'name="yayin_tarihi"')
        self.assertTrue(edit_get.context['form'].fields['onemli_mi'].initial)

        self.client.post(
            reverse('yonetici:duyuru_duzenle', args=[acil_duyuru.pk]),
            {
                'baslik': 'Güncel Önemli Duyuru',
                'icerik': 'Yeni içerik',
                'onemli_mi': 'on',
            },
        )
        acil_duyuru.refresh_from_db()
        self.assertEqual(acil_duyuru.onem_derecesi, Duyuru.OnemDerecesi.ONEMLI)
        self.assertGreater(acil_duyuru.yayin_tarihi, eski_tarih)
