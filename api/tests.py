from datetime import timedelta
from decimal import Decimal

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import CustomUser
from yonetim.models import Aidat, Daire, Duyuru, OrtakAlanArizasi, SakinPlaka, ZiyaretciKaydi


class RestApiTestCase(APITestCase):
    def setUp(self):
        self.sifre = 'Site2026!'
        self.yonetici = CustomUser.objects.create_user(
            username='api_yonetici',
            password=self.sifre,
            first_name='Ahmet',
            last_name='Yılmaz',
            phone='05320000001',
            role=CustomUser.Role.YONETICI,
        )
        self.sakin1 = CustomUser.objects.create_user(
            username='api_sakin1',
            password=self.sifre,
            first_name='Mehmet',
            last_name='Kaya',
            phone='05320000002',
            role=CustomUser.Role.SAKIN,
        )
        self.sakin2 = CustomUser.objects.create_user(
            username='api_sakin2',
            password=self.sifre,
            first_name='Ayşe',
            last_name='Demir',
            phone='05320000003',
            role=CustomUser.Role.SAKIN,
        )
        self.gorevli1 = CustomUser.objects.create_user(
            username='api_gorevli1',
            password=self.sifre,
            first_name='Hasan',
            last_name='Arslan',
            phone='05320000004',
            role=CustomUser.Role.GOREVLI,
        )
        self.gorevli2 = CustomUser.objects.create_user(
            username='api_gorevli2',
            password=self.sifre,
            first_name='Veli',
            last_name='Korkmaz',
            role=CustomUser.Role.GOREVLI,
        )
        self.guvenlik = CustomUser.objects.create_user(
            username='api_guvenlik',
            password=self.sifre,
            first_name='Ali',
            last_name='Yıldız',
            phone='05320000005',
            role=CustomUser.Role.GUVENLIK,
        )

        # Sayısal sıralama testi için 10 önce, 2 sonra oluşturulur
        self.daire_a10 = Daire.objects.create(blok='A Blok', daire_no=10)
        self.daire_a2 = Daire.objects.create(blok='A Blok', daire_no=2, sakin=self.sakin1)
        self.daire_b1 = Daire.objects.create(blok='B Blok', daire_no=1, sakin=self.sakin2)

    def _login_and_auth(self, username):
        resp = self.client.post(
            reverse('api:auth-login'),
            {'username': username, 'password': self.sifre},
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")
        return resp.data

    def test_auth_login_refresh_ve_me(self):
        # Yetkisiz me isteği 401 dönmeli
        self.assertEqual(
            self.client.get(reverse('api:auth-me')).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        # Sakin girişinde bağlı daire bilgisi gelmeli
        sakin_data = self._login_and_auth(self.sakin1.username)
        self.assertEqual(sakin_data['user']['role'], 'sakin')
        self.assertEqual(sakin_data['user']['daire']['blok'], 'A Blok')
        self.assertEqual(sakin_data['user']['daire']['daire_no'], 2)

        me_resp = self.client.get(reverse('api:auth-me'))
        self.assertEqual(me_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(me_resp.data['username'], self.sakin1.username)

        # Yönetici girişinde daire None olmalı
        yonetici_data = self._login_and_auth(self.yonetici.username)
        self.assertEqual(yonetici_data['user']['role'], 'yonetici')
        self.assertIsNone(yonetici_data['user']['daire'])

        # Refresh token çalışmalı
        self.client.credentials()
        refresh_resp = self.client.post(
            reverse('api:auth-refresh'),
            {'refresh': yonetici_data['refresh']},
            format='json',
        )
        self.assertEqual(refresh_resp.status_code, status.HTTP_200_OK)
        self.assertIn('access', refresh_resp.data)

    def test_rol_bazli_403_korumalari(self):
        self._login_and_auth(self.sakin1.username)
        self.assertEqual(
            self.client.get(reverse('api:yonetici-dashboard')).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.get(reverse('api:gorevli-arizalar')).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.get(reverse('api:guvenlik-ziyaretciler')).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self._login_and_auth(self.gorevli1.username)
        self.assertEqual(
            self.client.get(reverse('api:sakin-ozet')).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self._login_and_auth(self.guvenlik.username)
        self.assertEqual(
            self.client.get(reverse('api:yonetici-aidatlar')).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_yonetici_tum_endpoint_akislari(self):
        self._login_and_auth(self.yonetici.username)

        # Daire listesi ?blok=A ile sayısal (2, 10) sıralı gelmeli
        daire_resp = self.client.get(reverse('api:yonetici-daireler'), {'blok': 'A'})
        self.assertEqual(daire_resp.status_code, status.HTTP_200_OK)
        self.assertEqual([d['daire_no'] for d in daire_resp.data], [2, 10])

        # Yeni daire oluşturma
        yeni_daire = self.client.post(
            reverse('api:yonetici-daireler'),
            {'blok': 'C Blok', 'daire_no': 1},
            format='json',
        )
        self.assertEqual(yeni_daire.status_code, status.HTTP_201_CREATED)

        # Yeni kullanıcı oluşturup boş daire_a10'a atama
        yeni_kullanici = self.client.post(
            reverse('api:yonetici-kullanicilar'),
            {
                'username': 'api_sakin_yeni',
                'password': 'Sifre2026!',
                'first_name': 'Zeynep',
                'last_name': 'Şahin',
                'phone': '05329999999',
                'role': 'sakin',
                'daire_id': self.daire_a10.id,
            },
            format='json',
        )
        self.assertEqual(yeni_kullanici.status_code, status.HTTP_201_CREATED)
        self.daire_a10.refresh_from_db()
        self.assertEqual(self.daire_a10.sakin.username, 'api_sakin_yeni')

        # Toplu aidat oluşturma (4 daireye) ve ödeme durumu değiştirme
        toplu_resp = self.client.post(
            reverse('api:yonetici-aidatlar'),
            {'toplu': True, 'donem': 'Mart 2027', 'tutar': '1600.00'},
            format='json',
        )
        self.assertEqual(toplu_resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(toplu_resp.data['olusturulan_sayisi'], 4)

        aidat = Aidat.objects.first()
        toggle_resp = self.client.patch(
            reverse('api:yonetici-aidat-odeme-durumu', args=[aidat.id]),
            format='json',
        )
        self.assertEqual(toggle_resp.status_code, status.HTTP_200_OK)
        self.assertTrue(toggle_resp.data['odendi_mi'])
        self.assertIsNotNone(toggle_resp.data['odeme_tarihi'])

        # Duyuru CRUD
        duyuru_olustur = self.client.post(
            reverse('api:yonetici-duyurular'),
            {
                'baslik': 'API Duyurusu',
                'icerik': 'Test duyuru içeriği',
                'onem_derecesi': 'acil',
            },
            format='json',
        )
        self.assertEqual(duyuru_olustur.status_code, status.HTTP_201_CREATED)
        duyuru_id = duyuru_olustur.data['id']

        duyuru_guncelle = self.client.patch(
            reverse('api:yonetici-duyuru-detay', args=[duyuru_id]),
            {'baslik': 'Güncel API Duyurusu'},
            format='json',
        )
        self.assertEqual(duyuru_guncelle.status_code, status.HTTP_200_OK)
        self.assertEqual(duyuru_guncelle.data['baslik'], 'Güncel API Duyurusu')

        # Dashboard KPI
        dash_resp = self.client.get(reverse('api:yonetici-dashboard'))
        self.assertEqual(dash_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(dash_resp.data['odenmeyen_aidat_sayisi'], 3)
        self.assertEqual(dash_resp.data['aktif_duyuru_sayisi'], 1)

        # Duyuru silme
        self.assertEqual(
            self.client.delete(reverse('api:yonetici-duyuru-detay', args=[duyuru_id])).status_code,
            status.HTTP_204_NO_CONTENT,
        )

    def test_sakin_gorevli_yonetici_ariza_akisi(self):
        # Sakin kendi dairesine ait aidat ve arızaları görür
        Aidat.objects.create(daire=self.daire_a2, donem='Nisan 2027', tutar=Decimal('1400.00'))
        Aidat.objects.create(daire=self.daire_b1, donem='Nisan 2027', tutar=Decimal('8888.00'))
        Duyuru.objects.create(baslik='Genel Duyuru', icerik='İçerik', olusturan=self.yonetici)

        self._login_and_auth(self.sakin1.username)
        ozet = self.client.get(reverse('api:sakin-ozet'))
        self.assertEqual(ozet.status_code, status.HTTP_200_OK)
        self.assertEqual(ozet.data['odenmemis_aidat_sayisi'], 1)
        self.assertEqual(Decimal(ozet.data['odenmemis_aidat_toplami']), Decimal('1400.00'))

        aidatlar = self.client.get(reverse('api:sakin-aidatlar'))
        self.assertEqual(len(aidatlar.data), 1)
        self.assertEqual(Decimal(aidatlar.data[0]['tutar']), Decimal('1400.00'))

        # Geçersiz kategori reddedilmeli
        bad_ariza = self.client.post(
            reverse('api:sakin-arizalar'),
            {'kategori': 'serbest', 'konum_detay': 'Kat 1', 'aciklama': 'Deneme'},
            format='json',
        )
        self.assertEqual(bad_ariza.status_code, status.HTTP_400_BAD_REQUEST)

        # Geçerli arıza oluşturma
        ok_ariza = self.client.post(
            reverse('api:sakin-arizalar'),
            {
                'kategori': OrtakAlanArizasi.Kategori.ASANSOR,
                'konum_detay': 'A Blok Asansör',
                'aciklama': 'Kapı sensörü takılıyor.',
            },
            format='json',
        )
        self.assertEqual(ok_ariza.status_code, status.HTTP_201_CREATED)
        ariza_id = ok_ariza.data['id']

        # Yönetici görevliye atar, çözülmeden not düzenlemeyi reddeder
        self._login_and_auth(self.yonetici.username)
        self.assertEqual(
            self.client.patch(
                reverse('api:yonetici-ariza-not-duzenle', args=[ariza_id]),
                {'cozum_notu': 'Erken'},
                format='json',
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        ata_resp = self.client.patch(
            reverse('api:yonetici-ariza-ata', args=[ariza_id]),
            {'atanan_gorevli': self.gorevli1.id},
            format='json',
        )
        self.assertEqual(ata_resp.status_code, status.HTTP_200_OK)

        # Başka görevli (gorevli2) göremez/düzenleyemez
        self._login_and_auth(self.gorevli2.username)
        self.assertEqual(len(self.client.get(reverse('api:gorevli-arizalar')).data), 0)
        self.assertEqual(
            self.client.patch(
                reverse('api:gorevli-ariza-durum', args=[ariza_id]),
                {'durum': 'islemde'},
                format='json',
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # gorevli1 işleme alır, çözer ve çözüm notunu düzenler
        self._login_and_auth(self.gorevli1.username)
        self.assertEqual(
            self.client.patch(
                reverse('api:gorevli-ariza-durum', args=[ariza_id]),
                {'durum': 'islemde'},
                format='json',
            ).data['durum'],
            'islemde',
        )
        coz_resp = self.client.patch(
            reverse('api:gorevli-ariza-durum', args=[ariza_id]),
            {'durum': 'cozuldu', 'cozum_notu': 'İlk not'},
            format='json',
        )
        self.assertEqual(coz_resp.data['durum'], 'cozuldu')

        not_edit_resp = self.client.patch(
            reverse('api:gorevli-ariza-not-duzenle', args=[ariza_id]),
            {'cozum_notu': 'Güncel görevli notu'},
            format='json',
        )
        self.assertEqual(not_edit_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(not_edit_resp.data['ariza']['cozum_notu'], 'Güncel görevli notu')

        # Yönetici de çözülmüş arızanın notunu düzenleyebilir
        self._login_and_auth(self.yonetici.username)
        y_not_resp = self.client.patch(
            reverse('api:yonetici-ariza-not-duzenle', args=[ariza_id]),
            {'cozum_notu': 'Yönetici düzeltmesi'},
            format='json',
        )
        self.assertEqual(y_not_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(y_not_resp.data['ariza']['cozum_notu'], 'Yönetici düzeltmesi')

    def test_guvenlik_ziyaretci_ve_yonetici_log_okuma(self):
        self._login_and_auth(self.guvenlik.username)

        # Daire listesi sayısal sıralı gelmeli
        daireler = self.client.get(reverse('api:guvenlik-daireler'), {'blok': 'A'})
        self.assertEqual([d['daire_no'] for d in daireler.data], [2, 10])

        # Araçlı giriş plakasız reddedilmeli
        hata_resp = self.client.post(
            reverse('api:guvenlik-ziyaretciler'),
            {
                'giris_tipi': 'arac',
                'ad_soyad': 'Burak Yılmaz',
                'plaka': '',
                'daire': self.daire_a2.id,
                'ziyaret_nedeni': 'misafir',
            },
            format='json',
        )
        self.assertEqual(hata_resp.status_code, status.HTTP_400_BAD_REQUEST)

        # Geçerli araçlı giriş + plaka büyük harf
        giris_resp = self.client.post(
            reverse('api:guvenlik-ziyaretciler'),
            {
                'giris_tipi': 'arac',
                'ad_soyad': 'Burak Yılmaz',
                'plaka': '34 xyz 123',
                'daire': self.daire_a2.id,
                'ziyaret_nedeni': 'misafir',
            },
            format='json',
        )
        self.assertEqual(giris_resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(giris_resp.data['plaka'], '34 XYZ 123')
        ziyaretci_id = giris_resp.data['id']

        # Aktif içeridekiler ve arama
        aktif = self.client.get(
            reverse('api:guvenlik-ziyaretciler'),
            {'aktif': 'true', 'search': 'XYZ'},
        )
        self.assertEqual(len(aktif.data), 1)

        # Yönetici salt okunur logları aramayla görebilmeli
        self._login_and_auth(self.yonetici.username)
        y_log = self.client.get(reverse('api:yonetici-ziyaretciler'), {'search': '34 XYZ'})
        self.assertEqual(len(y_log.data), 1)

        # Güvenlik çıkış işler
        self._login_and_auth(self.guvenlik.username)
        cikis_resp = self.client.patch(
            reverse('api:guvenlik-ziyaretci-cikis', args=[ziyaretci_id]),
            format='json',
        )
        self.assertEqual(cikis_resp.status_code, status.HTTP_200_OK)
        self.assertFalse(cikis_resp.data['iceride_mi'])
        self.assertIsNotNone(cikis_resp.data['cikis_saati'])

    def test_sakin_plaka_1n_yonetim_ve_arac_tanima(self):
        # 1. Güvenlik sakin1 adına iki farklı plaka tanımlar (1:N)
        self._login_and_auth(self.guvenlik.username)

        p1 = self.client.post(
            reverse('api:guvenlik-plakalar'),
            {
                'daire_id': self.daire_a2.id,
                'plaka': '34 abc 101',
                'arac_bilgisi': 'Beyaz Renault Megane',
            },
            format='json',
        )
        self.assertEqual(p1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(p1.data['plaka'], '34 ABC 101')
        self.assertEqual(p1.data['plaka_id'], p1.data['id'])
        self.assertEqual(p1.data['sakin'], self.sakin1.id)

        p2 = self.client.post(
            reverse('api:guvenlik-plakalar'),
            {
                'sakin': self.sakin1.id,
                'plaka': '34 def 202',
                'arac_bilgisi': 'Siyah VW Golf',
            },
            format='json',
        )
        self.assertEqual(p2.status_code, status.HTTP_201_CREATED)
        self.assertEqual(SakinPlaka.objects.filter(sakin=self.sakin1).count(), 2)

        # Mükerrer plaka reddedilmeli
        dup = self.client.post(
            reverse('api:guvenlik-plakalar'),
            {'sakin': self.sakin2.id, 'plaka': '34 abc 101'},
            format='json',
        )
        self.assertEqual(dup.status_code, status.HTTP_400_BAD_REQUEST)

        # Arama çalışmalı
        arama = self.client.get(reverse('api:guvenlik-plakalar'), {'search': 'DEF'})
        self.assertEqual(len(arama.data), 1)
        self.assertEqual(arama.data[0]['plaka'], '34 DEF 202')

        # 2. Güvenlik kayıtlı plakayla daire/ad belirtmeden araç girişi yaptığında otomatik tanımalı
        taninan_giris = self.client.post(
            reverse('api:guvenlik-ziyaretciler'),
            {
                'giris_tipi': 'arac',
                'plaka': '34 abc 101',
                'ziyaret_nedeni': 'misafir',
            },
            format='json',
        )
        self.assertEqual(taninan_giris.status_code, status.HTTP_201_CREATED)
        self.assertTrue(taninan_giris.data['kayitli_sakin_araci'])
        self.assertEqual(taninan_giris.data['sakin_plaka_id'], p1.data['id'])
        self.assertEqual(taninan_giris.data['daire'], self.daire_a2.id)
        self.assertEqual(taninan_giris.data['sakin_bilgi']['username'], self.sakin1.username)

        # 3. Yönetici daire/kullanıcı/plakalar/ziyaretciler uçlarında plakaları görebilmeli
        self._login_and_auth(self.yonetici.username)
        y_daireler = self.client.get(reverse('api:yonetici-daireler'), {'blok': 'A'})
        a2_data = [d for d in y_daireler.data if d['id'] == self.daire_a2.id][0]
        self.assertEqual(len(a2_data['sakin_bilgi']['plakalar']), 2)

        y_plakalar = self.client.get(reverse('api:yonetici-plakalar'))
        self.assertEqual(len(y_plakalar.data), 2)

        y_ziyaretciler = self.client.get(reverse('api:yonetici-ziyaretciler'), {'search': '101'})
        self.assertTrue(y_ziyaretciler.data[0]['kayitli_sakin_araci'])

        # 4. Site sakini /api/auth/me/, /api/sakin/ozet/ ve /api/sakin/plakalar/ ile sadece kendi plakalarını görür
        self._login_and_auth(self.sakin1.username)
        me_resp = self.client.get(reverse('api:auth-me'))
        self.assertEqual(len(me_resp.data['plakalar']), 2)
        ozet_resp = self.client.get(reverse('api:sakin-ozet'))
        self.assertEqual(len(ozet_resp.data['plakalar']), 2)
        sakin_plakalar = self.client.get(reverse('api:sakin-plakalar'))
        self.assertEqual(len(sakin_plakalar.data), 2)

        self._login_and_auth(self.sakin2.username)
        self.assertEqual(len(self.client.get(reverse('api:sakin-plakalar')).data), 0)

        # 5. Güvenlik hatalı plakayı silebilir; site sakini silemez (403)
        self.assertEqual(
            self.client.delete(reverse('api:guvenlik-plaka-sil', args=[p2.data['id']])).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self._login_and_auth(self.guvenlik.username)
        self.assertEqual(
            self.client.delete(reverse('api:guvenlik-plaka-sil', args=[p2.data['id']])).status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertEqual(SakinPlaka.objects.filter(sakin=self.sakin1).count(), 1)

    def test_yonetici_aidat_pdf_endpoint(self):
        Aidat.objects.create(
            daire=self.daire_a2,
            donem='Şubat 2027',
            tutar=Decimal('1500.00'),
            odendi_mi=True,
            odeme_tarihi=timezone.now(),
        )
        Aidat.objects.create(
            daire=self.daire_b1,
            donem='Şubat 2027',
            tutar=Decimal('1750.00'),
            odendi_mi=False,
        )

        # Sakin yetkisiz (403)
        self._login_and_auth(self.sakin1.username)
        self.assertEqual(
            self.client.get(reverse('api:yonetici-aidat-pdf')).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Yönetici hem Accept: application/pdf hem Accept: */* ile PDF alabilmeli
        self._login_and_auth(self.yonetici.username)
        for accept_header in ('application/pdf', '*/*'):
            resp = self.client.get(
                reverse('api:yonetici-aidat-pdf'),
                {'blok': 'B', 'odendi_mi': 'false'},
                HTTP_ACCEPT=accept_header,
            )
            self.assertEqual(resp.status_code, status.HTTP_200_OK)
            self.assertEqual(resp['Content-Type'], 'application/pdf')
            self.assertTrue(resp.content.startswith(b'%PDF-'))

    def test_duyuru_pasife_al_ve_tekrar_yayinla_api(self):
        eski_tarih = timezone.now() - timedelta(days=20)
        yeni_tarih = timezone.now() - timedelta(days=1)

        eski = Duyuru.objects.create(
            baslik='Eski Aylık İlan',
            icerik='Tekrar yayınlanacak içerik',
            onem_derecesi=Duyuru.OnemDerecesi.ONEMLI,
            olusturan=self.yonetici,
            yayin_tarihi=eski_tarih,
            aktif_mi=True,
        )
        guncel = Duyuru.objects.create(
            baslik='Güncel İlan',
            icerik='Aktif kalacak içerik',
            onem_derecesi=Duyuru.OnemDerecesi.NORMAL,
            olusturan=self.yonetici,
            yayin_tarihi=yeni_tarih,
            aktif_mi=True,
        )

        # Yönetici pasife alır
        self._login_and_auth(self.yonetici.username)
        pasif_resp = self.client.patch(
            reverse('api:yonetici-duyuru-durum', args=[eski.id]),
            {'aktif_mi': False},
            format='json',
        )
        self.assertEqual(pasif_resp.status_code, status.HTTP_200_OK)
        self.assertFalse(pasif_resp.data['aktif_mi'])

        # Yönetici listesi ikisini de döner; dashboard aktif sayısı 1 döner
        y_list = self.client.get(reverse('api:yonetici-duyurular'))
        self.assertEqual(len(y_list.data), 2)
        dash = self.client.get(reverse('api:yonetici-dashboard'))
        self.assertEqual(dash.data['aktif_duyuru_sayisi'], 1)

        # Sakin listesi ve özeti sadece aktif duyuruyu görmeli
        self._login_and_auth(self.sakin1.username)
        s_list = self.client.get(reverse('api:sakin-duyurular'))
        self.assertEqual([d['id'] for d in s_list.data], [guncel.id])

        # Yönetici pasif duyuruyu tekrar yayınlar
        self._login_and_auth(self.yonetici.username)
        tekrar_resp = self.client.patch(
            reverse('api:yonetici-duyuru-durum', args=[eski.id]),
            {'aktif_mi': True},
            format='json',
        )
        self.assertEqual(tekrar_resp.status_code, status.HTTP_200_OK)
        self.assertTrue(tekrar_resp.data['aktif_mi'])

        eski.refresh_from_db()
        self.assertTrue(eski.aktif_mi)
        self.assertGreater(eski.yayin_tarihi, yeni_tarih)

        # Sakinde en güncel olarak en üstte görünmeli
        self._login_and_auth(self.sakin1.username)
        s_list_sonra = self.client.get(reverse('api:sakin-duyurular'))
        self.assertEqual([d['id'] for d in s_list_sonra.data], [eski.id, guncel.id])
        s_ozet = self.client.get(reverse('api:sakin-ozet'))
        self.assertEqual(s_ozet.data['son_duyuru']['id'], eski.id)

    def test_sakin_plaka_put_patch_crud_ve_sifre_dogrulama_api(self):
        sp1 = SakinPlaka.objects.create(sakin=self.sakin1, plaka='34 OLD 111', arac_bilgisi='Clio')
        sp2 = SakinPlaka.objects.create(sakin=self.sakin1, plaka='34 DUP 222')

        # Sakin güncelleyemez (403)
        self._login_and_auth(self.sakin1.username)
        self.assertEqual(
            self.client.patch(
                reverse('api:yonetici-plaka-sil', args=[sp1.id]),
                {'plaka': '34 HCK 999'},
                format='json',
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Yönetici PATCH ile plaka ve araç bilgisini günceller
        self._login_and_auth(self.yonetici.username)
        y_patch = self.client.patch(
            reverse('api:yonetici-plaka-sil', args=[sp1.id]),
            {'plaka': '34 ynt 333', 'arac_bilgisi': 'Renault Megane'},
            format='json',
        )
        self.assertEqual(y_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(y_patch.data['plaka'], '34 YNT 333')
        self.assertEqual(y_patch.data['arac_bilgisi'], 'Renault Megane')

        # Çakışan plakaya güncelleme 400 döner
        y_dup = self.client.patch(
            reverse('api:yonetici-plaka-sil', args=[sp1.id]),
            {'plaka': sp2.plaka},
            format='json',
        )
        self.assertEqual(y_dup.status_code, status.HTTP_400_BAD_REQUEST)

        # Güvenlik PUT ile günceller
        self._login_and_auth(self.guvenlik.username)
        g_put = self.client.put(
            reverse('api:guvenlik-plaka-sil', args=[sp1.id]),
            {'plaka': '34 guv 444', 'arac_bilgisi': 'Ford Focus'},
            format='json',
        )
        self.assertEqual(g_put.status_code, status.HTTP_200_OK)
        self.assertEqual(g_put.data['plaka'], '34 GUV 444')
        self.assertEqual(g_put.data['arac_bilgisi'], 'Ford Focus')

        # Yönetici kullanıcı oluşturmada şifre kuralları ve eşleşme doğrulaması
        self._login_and_auth(self.yonetici.username)
        bad_pw_short = self.client.post(
            reverse('api:yonetici-kullanicilar'),
            {
                'username': 'zayif1',
                'password': 'ab1',
                'password_confirm': 'ab1',
                'first_name': 'Ali',
                'last_name': 'Can',
                'role': 'sakin',
            },
            format='json',
        )
        self.assertEqual(bad_pw_short.status_code, status.HTTP_400_BAD_REQUEST)

        bad_pw_mismatch = self.client.post(
            reverse('api:yonetici-kullanicilar'),
            {
                'username': 'uyumsuz1',
                'password': 'GucluSifre1',
                'password_confirm': 'GucluSifre2',
                'first_name': 'Ali',
                'last_name': 'Can',
                'role': 'sakin',
            },
            format='json',
        )
        self.assertEqual(bad_pw_mismatch.status_code, status.HTTP_400_BAD_REQUEST)

        ok_user = self.client.post(
            reverse('api:yonetici-kullanicilar'),
            {
                'username': 'uyumlu_sakin',
                'password': 'GucluSifre1',
                'password_confirm': 'GucluSifre1',
                'first_name': 'Ali',
                'last_name': 'Can',
                'role': 'sakin',
            },
            format='json',
        )
        self.assertEqual(ok_user.status_code, status.HTTP_201_CREATED)

    def test_yonetici_site_sakini_silme_api_ve_guvenlik_kontrolleri(self):
        SakinPlaka.objects.create(sakin=self.sakin1, plaka='34 API 111')
        SakinPlaka.objects.create(sakin=self.sakin1, plaka='34 API 222')
        ariza = OrtakAlanArizasi.objects.create(
            daire=self.daire_a2,
            bildiren_kullanici=self.sakin1,
            kategori=OrtakAlanArizasi.Kategori.ASANSOR,
            konum_detay='A Blok',
            aciklama='API sakin silme testi',
        )

        # Sakin yetkisiz -> 403
        self._login_and_auth(self.sakin2.username)
        self.assertEqual(
            self.client.delete(
                reverse('api:yonetici-kullanici-sil', args=[self.sakin1.pk])
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self._login_and_auth(self.yonetici.username)

        # Kendi hesabını silemez -> 400
        self.assertEqual(
            self.client.delete(
                reverse('api:yonetici-kullanici-sil', args=[self.yonetici.pk])
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Başka yönetici silinemez -> 403
        diger_admin = CustomUser.objects.create_user(
            username='admin_koruma',
            password=self.sifre,
            role=CustomUser.Role.YONETICI,
            is_staff=True,
            is_superuser=True,
        )
        self.assertEqual(
            self.client.delete(
                reverse('api:yonetici-kullanici-sil', args=[diger_admin.pk])
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Görevli hesabı sakin silme ucundan silinemez -> 400
        self.assertEqual(
            self.client.delete(
                reverse('api:yonetici-kullanici-sil', args=[self.gorevli1.pk])
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Site sakini silinir -> 204, plakalar temizlenir ve daire boşalır
        del_resp = self.client.delete(
            reverse('api:yonetici-kullanici-sil', args=[self.sakin1.pk])
        )
        self.assertEqual(del_resp.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(CustomUser.objects.filter(pk=self.sakin1.pk).exists())
        self.assertEqual(SakinPlaka.objects.filter(sakin_id=self.sakin1.pk).count(), 0)
        self.daire_a2.refresh_from_db()
        self.assertIsNone(self.daire_a2.sakin)
        ariza.refresh_from_db()
        self.assertIsNone(ariza.bildiren_kullanici)

    def test_aidat_ve_ziyaretci_opsiyonel_aciklama_api(self):
        self._login_and_auth(self.yonetici.username)
        aidat_resp = self.client.post(
            reverse('api:yonetici-aidatlar'),
            {
                'toplu': True,
                'donem': 'Mayıs 2027',
                'tutar': '1750.00',
                'aciklama': 'Asansör revizyon katkısı',
            },
            format='json',
        )
        self.assertEqual(aidat_resp.status_code, status.HTTP_201_CREATED)
        list_resp = self.client.get(
            reverse('api:yonetici-aidatlar'), {'donem': 'Mayıs 2027'}
        )
        self.assertEqual(list_resp.data[0]['aciklama'], 'Asansör revizyon katkısı')

        self._login_and_auth(self.guvenlik.username)
        z_resp = self.client.post(
            reverse('api:guvenlik-ziyaretciler'),
            {
                'giris_tipi': 'yaya',
                'ad_soyad': 'Test Kurye',
                'daire': self.daire_b1.id,
                'ziyaret_nedeni': 'kurye',
                'aciklama': 'Paket teslimatı',
            },
            format='json',
        )
        self.assertEqual(z_resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(z_resp.data['aciklama'], 'Paket teslimatı')

        # Yönetici dashboard API analitik verilerini (pasta + çubuk) eksiksiz döner
        self._login_and_auth(self.yonetici.username)
        dash_resp = self.client.get(reverse('api:yonetici-dashboard'))
        self.assertEqual(dash_resp.status_code, status.HTTP_200_OK)
        self.assertIn('analitik', dash_resp.data)
        analitik = dash_resp.data['analitik']
        self.assertIn('aidat_dagilim', analitik)
        self.assertIn('blok_tahsilat', analitik)

        # Çözülen ortak alan arızasını silme API kontrolleri
        yeni_ariza = OrtakAlanArizasi.objects.create(
            daire=self.daire_a2,
            bildiren_kullanici=self.sakin1,
            kategori=OrtakAlanArizasi.Kategori.ASANSOR,
            konum_detay='A Blok',
            aciklama='Henüz çözülmedi',
            durum=OrtakAlanArizasi.Durum.YENI,
        )
        cozuldu_ariza = OrtakAlanArizasi.objects.create(
            daire=self.daire_a2,
            bildiren_kullanici=self.sakin1,
            kategori=OrtakAlanArizasi.Kategori.KORIDOR_AYDINLATMA,
            konum_detay='A Blok 2. Kat',
            aciklama='Ampul değişti',
            durum=OrtakAlanArizasi.Durum.COZULDU,
            cozum_notu='Tamamlandı',
        )

        # Sakin yetkisiz -> 403
        self._login_and_auth(self.sakin1.username)
        self.assertEqual(
            self.client.delete(
                reverse('api:yonetici-ariza-sil', args=[cozuldu_ariza.pk])
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Yönetici çözülmemiş arızayı silemez -> 400
        self._login_and_auth(self.yonetici.username)
        self.assertEqual(
            self.client.delete(
                reverse('api:yonetici-ariza-sil', args=[yeni_ariza.pk])
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertTrue(OrtakAlanArizasi.objects.filter(pk=yeni_ariza.pk).exists())

        # Yönetici çözülen arızayı silebilir -> 204
        self.assertEqual(
            self.client.delete(
                reverse('api:yonetici-ariza-sil', args=[cozuldu_ariza.pk])
            ).status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertFalse(OrtakAlanArizasi.objects.filter(pk=cozuldu_ariza.pk).exists())

    def test_duyuru_api_otomatik_yayin_tarihi_guncelleme(self):
        self._login_and_auth(self.yonetici.username)
        eski_tarih = timezone.now() - timedelta(days=10)
        duyuru = Duyuru.objects.create(
            baslik='Eski API Duyurusu',
            icerik='İlk içerik',
            onem_derecesi=Duyuru.OnemDerecesi.NORMAL,
            olusturan=self.yonetici,
            yayin_tarihi=eski_tarih,
        )

        # Düzenleme isteği manuel tarih gönderse bile backend anlık zamanı atar
        patch_resp = self.client.patch(
            reverse('api:yonetici-duyuru-detay', args=[duyuru.pk]),
            {
                'baslik': 'Güncellenmiş Önemli Duyuru',
                'onem_derecesi': 'onemli',
                'yayin_tarihi': '2020-01-01T00:00:00Z',
            },
            format='json',
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        duyuru.refresh_from_db()
        self.assertEqual(duyuru.onem_derecesi, Duyuru.OnemDerecesi.ONEMLI)
        self.assertGreater(duyuru.yayin_tarihi, eski_tarih)
