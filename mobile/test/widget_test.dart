import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:intl/date_symbol_data_local.dart';
import 'package:provider/provider.dart';

import 'package:site_yonetim_mobile/core/navigation/app_navigator.dart';
import 'package:site_yonetim_mobile/core/network/api_client.dart';
import 'package:site_yonetim_mobile/core/storage/token_storage.dart';
import 'package:site_yonetim_mobile/core/theme/app_theme.dart';
import 'package:site_yonetim_mobile/main.dart';
import 'package:site_yonetim_mobile/models/aidat_model.dart';
import 'package:site_yonetim_mobile/models/ariza_model.dart';
import 'package:site_yonetim_mobile/models/dashboard_model.dart';
import 'package:site_yonetim_mobile/models/duyuru_model.dart';
import 'package:site_yonetim_mobile/models/sakin_plaka_model.dart';
import 'package:site_yonetim_mobile/models/user_model.dart';
import 'package:site_yonetim_mobile/models/ziyaretci_model.dart';
import 'package:site_yonetim_mobile/providers/auth_provider.dart';
import 'package:site_yonetim_mobile/providers/theme_provider.dart';
import 'package:site_yonetim_mobile/screens/guvenlik/guvenlik_screen.dart';
import 'package:site_yonetim_mobile/screens/sakin/tabs/sakin_home_tab.dart';
import 'package:site_yonetim_mobile/screens/yonetici/tabs/yonetici_aidatlar_tab.dart';
import 'package:site_yonetim_mobile/screens/yonetici/tabs/yonetici_arizalar_tab.dart';
import 'package:site_yonetim_mobile/screens/yonetici/tabs/yonetici_dashboard_tab.dart';
import 'package:site_yonetim_mobile/screens/yonetici/tabs/yonetici_duyurular_tab.dart';
import 'package:site_yonetim_mobile/screens/yonetici/tabs/yonetici_yonetim_tab.dart';
import 'package:site_yonetim_mobile/services/guvenlik_service.dart';
import 'package:site_yonetim_mobile/services/sakin_service.dart';
import 'package:site_yonetim_mobile/services/yonetici_service.dart';
import 'package:site_yonetim_mobile/widgets/cozum_notu_dialog.dart';

class _FakeTokenStorage extends TokenStorage {
  String? _access;
  String? _refresh;

  @override
  Future<void> saveTokens({
    required String access,
    required String refresh,
  }) async {
    _access = access;
    _refresh = refresh;
  }

  @override
  Future<void> saveAccessToken(String access) async {
    _access = access;
  }

  @override
  Future<String?> getAccessToken() async => _access;

  @override
  Future<String?> getRefreshToken() async => _refresh;

  @override
  Future<void> clearTokens() async {
    _access = null;
    _refresh = null;
  }
}

class _FakeGuvenlikService extends GuvenlikService {
  _FakeGuvenlikService()
      : super(ApiClient(tokenStorage: _FakeTokenStorage()));

  @override
  Future<List<DaireModel>> getDaireler({String? blok}) async {
    return const [
      DaireModel(
        id: 1,
        blok: 'A Blok',
        daireNo: 1,
        sakinId: 10,
        sakinAdSoyad: 'Mehmet Kaya',
      ),
      DaireModel(id: 2, blok: 'B Blok', daireNo: 1),
    ];
  }

  @override
  Future<List<ZiyaretciModel>> getAktifZiyaretciler({String? search}) async {
    return [
      ZiyaretciModel(
        id: 1,
        girisTipi: 'arac',
        girisTipiDisplay: 'Araçlı',
        adSoyad: 'Mehmet Kaya',
        plaka: '34 ABC 101',
        daireId: 1,
        daireBilgi: const DaireModel(id: 1, blok: 'A Blok', daireNo: 1),
        ziyaretNedeni: 'misafir',
        ziyaretNedeniDisplay: 'Misafir',
        icerideMi: true,
        kayitliSakinAraci: true,
        sakinPlakaId: 5,
      ),
    ];
  }

  @override
  Future<List<SakinPlakaModel>> getPlakalar({
    String? search,
    int? sakinId,
  }) async {
    if (sakinId != null) {
      return _plakalar.where((p) => p.sakinId == sakinId).toList();
    }
    return List.of(_plakalar);
  }

  final List<SakinPlakaModel> _plakalar = [
    const SakinPlakaModel(
      id: 5,
      plakaId: 5,
      sakinId: 10,
      sakinAdSoyad: 'Mehmet Kaya',
      daireBilgi: DaireModel(id: 1, blok: 'A Blok', daireNo: 1),
      plaka: '34 ABC 101',
      aracBilgisi: 'Beyaz Renault Clio',
    ),
  ];

  @override
  Future<SakinPlakaModel> updatePlaka({
    required int id,
    required String plaka,
    String aracBilgisi = '',
  }) async {
    final guncel = SakinPlakaModel(
      id: id,
      plakaId: id,
      sakinId: 10,
      sakinAdSoyad: 'Mehmet Kaya',
      daireBilgi: const DaireModel(id: 1, blok: 'A Blok', daireNo: 1),
      plaka: plaka.trim().toUpperCase(),
      aracBilgisi: aracBilgisi.trim(),
    );
    final idx = _plakalar.indexWhere((p) => p.id == id);
    if (idx != -1) _plakalar[idx] = guncel;
    return guncel;
  }

  @override
  Future<void> deletePlaka(int id) async {
    _plakalar.removeWhere((p) => p.id == id);
  }
}

class _FakeSakinService extends SakinService {
  _FakeSakinService() : super(ApiClient(tokenStorage: _FakeTokenStorage()));

  @override
  Future<SakinOzetModel> getOzet() async {
    return const SakinOzetModel(
      daire: DaireModel(id: 1, blok: 'A Blok', daireNo: 1),
      odenmemisAidatSayisi: 0,
      odenmemisAidatToplami: '0.00',
      acikArizaSayisi: 0,
      sonDuyuru: null,
      plakalar: [
        SakinPlakaSimpleModel(
          id: 5,
          plakaId: 5,
          plaka: '34 ABC 101',
          aracBilgisi: 'Beyaz Renault Clio',
        ),
        SakinPlakaSimpleModel(
          id: 6,
          plakaId: 6,
          plaka: '34 XYZ 202',
          aracBilgisi: '',
        ),
      ],
    );
  }
}

class _FakeYoneticiService extends YoneticiService {
  _FakeYoneticiService() : super(ApiClient(tokenStorage: _FakeTokenStorage()));

  String? sonPdfBlok;
  String? sonPdfDonem;
  bool? sonPdfOdendiMi;
  String? sonEklenenDuyuruOnem;
  final List<(int, bool)> durumGuncellemeleri = [];

  @override
  Future<YoneticiDashboardModel> getDashboard() async {
    return const YoneticiDashboardModel(
      toplamAidatSayisi: 10,
      odenenAidatSayisi: 7,
      odenmeyenAidatSayisi: 3,
      odenmeyenTutar: '4650.00',
      tahsilatOrani: 70,
      acikArizaSayisi: 2,
      aktifDuyuruSayisi: 1,
      iceridekiZiyaretciSayisi: 2,
      analitik: YoneticiAnalitikModel(
        aidatDagilim: AidatDagilimModel(
          odenenSayisi: 7,
          odenmeyenSayisi: 3,
          odenenTutar: 10950,
          odenmeyenTutar: 4650,
          odenenYuzde: 70,
          odenmeyenYuzde: 30,
        ),
        arizaDagilim: ArizaDagilimModel(
          cozulduSayisi: 1,
          islemdeSayisi: 1,
          yeniSayisi: 1,
          cozulduYuzde: 33,
          islemdeYuzde: 33,
          yeniYuzde: 34,
        ),
        blokTahsilat: [
          BlokTahsilatItem(
            blok: 'A Blok',
            odenenTutar: 6000,
            odenmeyenTutar: 3000,
          ),
          BlokTahsilatItem(
            blok: 'B Blok',
            odenenTutar: 4950,
            odenmeyenTutar: 1650,
          ),
        ],
        kapiGiris: KapiGirisDagilimModel(aracSayisi: 2, yayaSayisi: 1),
      ),
    );
  }

  final List<DuyuruModel> _duyurular = [
    DuyuruModel(
      id: 1,
      baslik: 'Yayındaki Duyuru',
      icerik: 'Asansör bakımı tamamlandı.',
      onemDerecesi: 'normal',
      onemDerecesiDisplay: 'Normal',
      aktifMi: true,
      olusturanAdSoyad: 'Ahmet',
      yayinTarihi: DateTime(2026, 12, 15, 10, 0),
    ),
    DuyuruModel(
      id: 2,
      baslik: 'Pasif Aylık Duyuru',
      icerik: 'Ödeme hatırlatması.',
      onemDerecesi: 'onemli',
      onemDerecesiDisplay: 'Önemli',
      aktifMi: false,
      olusturanAdSoyad: 'Ahmet',
      yayinTarihi: DateTime(2026, 11, 1, 9, 0),
    ),
  ];

  @override
  Future<List<AidatModel>> getAidatlar({
    String? blok,
    String? donem,
    bool? odendiMi,
  }) async {
    return [
      AidatModel(
        id: 11,
        daireId: 1,
        daireBilgi: const DaireModel(
          id: 1,
          blok: 'A Blok',
          daireNo: 1,
          sakinAdSoyad: 'Mehmet Kaya',
        ),
        donem: 'Aralık 2026',
        tutar: '1500.00',
        odendiMi: false,
      ),
    ];
  }

  @override
  Future<({Uint8List bytes, String fileName})> downloadAidatPdf({
    String? blok,
    String? donem,
    bool? odendiMi,
    String? search,
  }) async {
    sonPdfBlok = blok;
    sonPdfDonem = donem;
    sonPdfOdendiMi = odendiMi;
    return (
      bytes: Uint8List.fromList('%PDF-1.4\n%test\n'.codeUnits),
      fileName: 'site-aidat-raporu-test.pdf',
    );
  }

  @override
  Future<List<DuyuruModel>> getDuyurular() async => List.of(_duyurular);

  @override
  Future<DuyuruModel> createDuyuru({
    required String baslik,
    required String icerik,
    required String onemDerecesi,
  }) async {
    sonEklenenDuyuruOnem = onemDerecesi;
    final yeni = DuyuruModel(
      id: _duyurular.length + 10,
      baslik: baslik,
      icerik: icerik,
      onemDerecesi: onemDerecesi,
      onemDerecesiDisplay: onemDerecesi == 'onemli' ? 'Önemli' : 'Normal',
      aktifMi: true,
      olusturanAdSoyad: 'Site Yöneticisi',
      yayinTarihi: DateTime.now(),
    );
    _duyurular.insert(0, yeni);
    return yeni;
  }

  @override
  Future<DuyuruModel> updateDuyuruDurum({
    required int id,
    required bool aktifMi,
  }) async {
    durumGuncellemeleri.add((id, aktifMi));
    final idx = _duyurular.indexWhere((d) => d.id == id);
    final eski = _duyurular[idx];
    final yeni = DuyuruModel(
      id: eski.id,
      baslik: eski.baslik,
      icerik: eski.icerik,
      onemDerecesi: eski.onemDerecesi,
      onemDerecesiDisplay: eski.onemDerecesiDisplay,
      aktifMi: aktifMi,
      olusturanAdSoyad: eski.olusturanAdSoyad,
      yayinTarihi: aktifMi ? DateTime.now() : eski.yayinTarihi,
    );
    _duyurular[idx] = yeni;
    return yeni;
  }

  final List<SakinPlakaSimpleModel> _daire1Plakalar = [
    const SakinPlakaSimpleModel(
      id: 7,
      plakaId: 7,
      plaka: '34 YNT 777',
      aracBilgisi: 'Beyaz Corolla',
    ),
    const SakinPlakaSimpleModel(
      id: 8,
      plakaId: 8,
      plaka: '34 ESK 111',
      aracBilgisi: 'Gri Polo',
    ),
  ];

  String? sonGuncellenenPlaka;
  bool _daire1Dolu = true;
  int? sonSilinenSakinId;
  int? sonSilinenArizaId;

  final List<ArizaModel> _arizalar = [
    ArizaModel(
      id: 101,
      daireId: 1,
      daireBilgi: const DaireModel(id: 1, blok: 'A Blok', daireNo: 1),
      kategori: 'asansor',
      kategoriDisplay: 'Asansör Arızası',
      konumDetay: 'A Blok Asansör',
      aciklama: 'Kapı yavaş kapanıyor.',
      durum: 'yeni',
      durumDisplay: 'Yeni',
      cozumNotu: '',
      olusturmaTarihi: DateTime(2026, 12, 15, 9, 0),
    ),
    ArizaModel(
      id: 102,
      daireId: 1,
      daireBilgi: const DaireModel(id: 1, blok: 'A Blok', daireNo: 1),
      kategori: 'koridor_aydinlatma',
      kategoriDisplay: 'Koridor / Merdiven Aydınlatması',
      konumDetay: 'A Blok 2. Kat',
      aciklama: 'Sensör lambası arızalı.',
      durum: 'cozuldu',
      durumDisplay: 'Çözüldü',
      cozumNotu: 'LED sensör değiştirildi.',
      olusturmaTarihi: DateTime(2026, 12, 14, 15, 0),
    ),
  ];

  @override
  Future<List<ArizaModel>> getArizalar({String? durum}) async {
    if (durum != null && durum.isNotEmpty) {
      return _arizalar.where((a) => a.durum == durum).toList();
    }
    return List.of(_arizalar);
  }

  @override
  Future<List<UserModel>> getKullanicilar({String? rol}) async => const [];

  @override
  Future<void> deleteAriza(int arizaId) async {
    sonSilinenArizaId = arizaId;
    _arizalar.removeWhere((a) => a.id == arizaId);
  }

  @override
  Future<void> deleteKullanici(int id) async {
    sonSilinenSakinId = id;
    if (id == 10) {
      _daire1Dolu = false;
      _daire1Plakalar.clear();
    }
  }

  @override
  Future<List<SakinPlakaModel>> getPlakalar({
    String? search,
    int? sakinId,
  }) async {
    return _daire1Plakalar
        .map(
          (p) => SakinPlakaModel(
            id: p.id,
            plakaId: p.plakaId,
            sakinId: 10,
            sakinAdSoyad: 'Mehmet Kaya',
            daireBilgi: const DaireModel(id: 1, blok: 'A Blok', daireNo: 1),
            plaka: p.plaka,
            aracBilgisi: p.aracBilgisi,
          ),
        )
        .toList();
  }

  @override
  Future<List<DaireModel>> getDaireler({String? blok}) async {
    return [
      DaireModel(
        id: 1,
        blok: 'A Blok',
        daireNo: 1,
        sakinId: _daire1Dolu ? 10 : null,
        sakinAdSoyad: _daire1Dolu ? 'Mehmet Kaya' : null,
        sakinTelefon: _daire1Dolu ? '05320001122' : null,
        sakinPlakalar: _daire1Dolu ? List.of(_daire1Plakalar) : const [],
      ),
      const DaireModel(id: 2, blok: 'A Blok', daireNo: 2),
    ];
  }

  @override
  Future<SakinPlakaModel> updatePlaka({
    required int id,
    required String plaka,
    String aracBilgisi = '',
  }) async {
    final temiz = plaka.trim().toUpperCase();
    sonGuncellenenPlaka = temiz;
    final idx = _daire1Plakalar.indexWhere((p) => p.id == id);
    if (idx != -1) {
      _daire1Plakalar[idx] = SakinPlakaSimpleModel(
        id: id,
        plakaId: id,
        plaka: temiz,
        aracBilgisi: aracBilgisi.trim(),
      );
    }
    return SakinPlakaModel(
      id: id,
      plakaId: id,
      sakinId: 10,
      sakinAdSoyad: 'Mehmet Kaya',
      daireBilgi: const DaireModel(id: 1, blok: 'A Blok', daireNo: 1),
      plaka: temiz,
      aracBilgisi: aracBilgisi.trim(),
    );
  }

  @override
  Future<void> deletePlaka(int id) async {
    _daire1Plakalar.removeWhere((p) => p.id == id);
  }

  @override
  Future<List<ZiyaretciModel>> getZiyaretciler({String? search}) async {
    return [
      ZiyaretciModel(
        id: 50,
        girisTipi: 'arac',
        girisTipiDisplay: 'Araçlı',
        adSoyad: 'Gizli Misafir Ismi',
        plaka: '34 KVK 99',
        daireId: 1,
        daireBilgi: const DaireModel(id: 1, blok: 'A Blok', daireNo: 1),
        ziyaretNedeni: 'misafir',
        ziyaretNedeniDisplay: 'Misafir',
        girisSaati: DateTime(2026, 12, 15, 11, 30),
        icerideMi: true,
        kayitliSakinAraci: true,
        sakinPlakaId: 7,
      ),
    ];
  }
}

void main() {
  setUpAll(() async {
    await initializeDateFormatting('tr_TR', null);
  });

  testWidgets('SiteYonetimApp giris ekranini basariyla acar', (
    WidgetTester tester,
  ) async {
    await tester.pumpWidget(const SiteYonetimApp(skipInitialAuthCheck: true));
    await tester.pumpAndSettle();

    expect(find.text('Site Yönetim Sistemi'), findsOneWidget);
    expect(find.text('Giriş Yap'), findsOneWidget);
    expect(find.text('Tek Tıkla Demo Girişi'), findsOneWidget);
    expect(find.text('admin'), findsOneWidget);
    expect(find.text('Ahmetbnl'), findsNothing);
    expect(find.text('guvenlik1'), findsOneWidget);
    expect(find.text('sakin1'), findsOneWidget);
    expect(find.text('gorevli1'), findsOneWidget);
    expect(find.text('Demo Test Hesapları'), findsNothing);

    // Demo butonu yalnızca alanları doldurur (otomatik göndermez), göz ikonu şifreyi görünür kılar
    await tester.scrollUntilVisible(
      find.text('admin'),
      150,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.tap(find.text('admin'));
    await tester.pumpAndSettle();

    expect(find.text('Hesabınıza Giriş Yapın'), findsOneWidget);
    final userField = tester.widget<EditableText>(
      find.descendant(
        of: find.widgetWithText(TextFormField, 'Kullanıcı Adı'),
        matching: find.byType(EditableText),
      ),
    );
    final passFieldBefore = tester.widget<EditableText>(
      find.descendant(
        of: find.widgetWithText(TextFormField, 'Şifre'),
        matching: find.byType(EditableText),
      ),
    );
    expect(userField.controller.text, 'admin');
    expect(passFieldBefore.controller.text, '5151');
    expect(passFieldBefore.obscureText, isTrue);

    await tester.tap(find.byIcon(Icons.visibility_outlined));
    await tester.pumpAndSettle();
    final passFieldAfter = tester.widget<EditableText>(
      find.descendant(
        of: find.widgetWithText(TextFormField, 'Şifre'),
        matching: find.byType(EditableText),
      ),
    );
    expect(passFieldAfter.obscureText, isFalse);
  });

  testWidgets('Cozum notu dialogu acilip kapanirken hata olusmaz', (
    WidgetTester tester,
  ) async {
    String? sonuc;
    await tester.pumpWidget(
      MaterialApp(
        home: Builder(
          builder: (context) => Scaffold(
            body: Center(
              child: ElevatedButton(
                onPressed: () async {
                  sonuc = await showCozumNotuDialog(
                    context: context,
                    baslik: 'Çözüm Notunu Düzenle',
                    altBaslik: 'Asansör Arızası — A Blok',
                    mevcutNot: 'Eski not',
                  );
                },
                child: const Text('Ac'),
              ),
            ),
          ),
        ),
      ),
    );

    await tester.tap(find.text('Ac'));
    await tester.pumpAndSettle();

    expect(find.text('Çözüm Notunu Düzenle'), findsOneWidget);
    await tester.enterText(find.byType(TextField), 'Güncel not');
    await tester.tap(find.text('Kaydet'));
    await tester.pumpAndSettle();

    expect(sonuc, 'Güncel not');
  });

  testWidgets('Yonetici sekme gecisleri ve cikis akisi _dependents hatasi vermez', (
    WidgetTester tester,
  ) async {
    final authProvider = AuthProvider(
      storage: _FakeTokenStorage(),
      initialStatus: AuthStatus.authenticated,
      initialUser: const UserModel(
        id: 1,
        username: 'admin',
        firstName: 'Site',
        lastName: 'Yöneticisi',
        adSoyad: 'Site Yöneticisi',
        phone: '',
        role: 'yonetici',
        roleDisplay: 'Yönetici',
      ),
    );

    await tester.pumpWidget(SiteYonetimApp(authProvider: authProvider));
    await tester.pumpAndSettle();

    expect(find.text('Yönetici Özeti'), findsOneWidget);

    await tester.tap(find.text('Aidatlar'));
    await tester.pumpAndSettle();
    expect(find.text('Aidat Yönetimi'), findsOneWidget);
    // Alt sekmede Geri Dön butonu görünür ve Özet'e geri döner
    expect(find.byTooltip('Geri Dön'), findsOneWidget);
    await tester.tap(find.byTooltip('Geri Dön'));
    await tester.pumpAndSettle();
    expect(find.text('Yönetici Özeti'), findsOneWidget);

    await tester.tap(find.text('Duyurular'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Yönetim'));
    await tester.pumpAndSettle();
    expect(find.text('Daire & Kullanıcı'), findsOneWidget);

    await tester.tap(find.byTooltip('Çıkış Yap'));
    await tester.pumpAndSettle();
    expect(find.text('Hesabınızdan çıkış yapmak istediğinize emin misiniz?'), findsOneWidget);

    await tester.tap(find.widgetWithText(FilledButton, 'Çıkış Yap'));
    await tester.pumpAndSettle(const Duration(milliseconds: 300));

    expect(find.text('Hesabınıza Giriş Yapın'), findsOneWidget);
  });

  testWidgets('Guvenlik ekrani kucuk ekranda ve plaka sekmesinde hatasiz calisir', (
    WidgetTester tester,
  ) async {
    tester.view.physicalSize = const Size(360, 640);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(() {
      tester.view.resetPhysicalSize();
      tester.view.resetDevicePixelRatio();
    });

    final authProvider = AuthProvider(
      storage: _FakeTokenStorage(),
      initialStatus: AuthStatus.authenticated,
      initialUser: const UserModel(
        id: 2,
        username: 'guvenlik1',
        firstName: 'Ali',
        lastName: 'Yıldız',
        adSoyad: 'Ali Yıldız',
        phone: '',
        role: 'guvenlik',
        roleDisplay: 'Güvenlik Personeli',
      ),
    );

    await tester.pumpWidget(
      ChangeNotifierProvider<AuthProvider>.value(
        value: authProvider,
        child: MaterialApp(
          theme: AppTheme.lightTheme,
          home: GuvenlikScreen(serviceOverride: _FakeGuvenlikService()),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Açıklama / Not (Opsiyonel)'), findsOneWidget);
    // 360x640 ekranda Aktif İçeridekiler kartını görünür alana kaydır
    await tester.drag(find.byType(ListView), const Offset(0, -420));
    await tester.pumpAndSettle();

    expect(find.text('Kayıtlı Sakin Aracı'), findsOneWidget);
    expect(find.text('34 ABC 101'), findsOneWidget);
    expect(find.text('Araç'), findsWidgets);
    expect(find.text('Misafir'), findsWidgets);
    // KVKK: Aktif içeridekiler listesinde kişisel isim gizli olmalı
    expect(find.text('Mehmet Kaya'), findsNothing);

    // Kayıtlı Araçlar sekmesine geç
    await tester.tap(find.text('Kayıtlı Araçlar'));
    await tester.pumpAndSettle();

    expect(find.text('Site Sakini Plaka Tanımla'), findsOneWidget);
    await tester.drag(find.byType(ListView), const Offset(0, -500));
    await tester.pumpAndSettle();
    expect(find.text('#5 • 34 ABC 101'), findsOneWidget);

    // Plaka düzenleme modalını aç
    await tester.tap(find.text('#5 • 34 ABC 101'));
    await tester.pumpAndSettle();
    expect(find.text('Plakaları Yönet — Mehmet Kaya'), findsOneWidget);
  });

  testWidgets('Site sakini ana ekraninda kayitli araclarim karti gorunur', (
    WidgetTester tester,
  ) async {
    final authProvider = AuthProvider(
      storage: _FakeTokenStorage(),
      initialStatus: AuthStatus.authenticated,
      initialUser: const UserModel(
        id: 10,
        username: 'sakin1',
        firstName: 'Mehmet',
        lastName: 'Kaya',
        adSoyad: 'Mehmet Kaya',
        phone: '',
        role: 'sakin',
        roleDisplay: 'Site Sakini',
      ),
    );

    await tester.pumpWidget(
      ChangeNotifierProvider<AuthProvider>.value(
        value: authProvider,
        child: MaterialApp(
          theme: AppTheme.lightTheme,
          home: Scaffold(
            body: SakinHomeTab(
              service: _FakeSakinService(),
              onNavigateTab: (_) {},
            ),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Kayıtlı Araçlarım / Plakalarım'), findsOneWidget);
    expect(find.text('#5 • 34 ABC 101'), findsOneWidget);
    expect(find.text('#6 • 34 XYZ 202'), findsOneWidget);
  });

  testWidgets('YoneticiAidatlarTab PDF indir butonu filtrelerle calisir', (
    WidgetTester tester,
  ) async {
    tester.view.physicalSize = const Size(360, 640);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(() {
      tester.view.resetPhysicalSize();
      tester.view.resetDevicePixelRatio();
    });

    final service = _FakeYoneticiService();
    Uint8List? kaydedilenBytes;
    String? kaydedilenAd;

    await tester.pumpWidget(
      MaterialApp(
        scaffoldMessengerKey: rootScaffoldMessengerKey,
        theme: AppTheme.lightTheme,
        home: Scaffold(
          body: YoneticiAidatlarTab(
            service: service,
            onSavePdf: (bytes, fileName) async {
              kaydedilenBytes = bytes;
              kaydedilenAd = fileName;
              return 'PDF indirildi: $fileName';
            },
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('PDF İndir'), findsOneWidget);
    expect(find.text('Toplamlar'), findsOneWidget);
    expect(find.text('Ödenen Toplam'), findsOneWidget);
    expect(find.text('Ödenmeyen / Gecikmiş'), findsOneWidget);

    await tester.tap(find.text('A Blok'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('PDF İndir'));
    await tester.pumpAndSettle();

    expect(service.sonPdfBlok, 'A');
    expect(kaydedilenAd, 'site-aidat-raporu-test.pdf');
    expect(String.fromCharCodes(kaydedilenBytes!).startsWith('%PDF-'), isTrue);
    expect(find.text('PDF indirildi: site-aidat-raporu-test.pdf'), findsOneWidget);

    // Aidat Ekle modalında sabit "160 Daire" metni olmadan "Tüm Bloklar" görünmeli
    rootScaffoldMessengerKey.currentState?.clearSnackBars();
    await tester.pumpAndSettle();
    await tester.tap(find.text('Aidat Ekle'));
    await tester.pumpAndSettle();
    expect(find.text('Tüm Bloklar'), findsOneWidget);
    expect(find.text('Tüm Bloklar (160 Daire)'), findsNothing);
    Navigator.of(tester.element(find.text('Tüm Bloklar'))).pop();
    await tester.pumpAndSettle();
  });

  testWidgets('YoneticiDuyurularTab Yayinda/Pasif rozetleri ve butonlari calisir', (
    WidgetTester tester,
  ) async {
    tester.view.physicalSize = const Size(360, 640);
    tester.view.devicePixelRatio = 1.0;
    addTearDown(() {
      tester.view.resetPhysicalSize();
      tester.view.resetDevicePixelRatio();
    });

    final service = _FakeYoneticiService();

    await tester.pumpWidget(
      MaterialApp(
        scaffoldMessengerKey: rootScaffoldMessengerKey,
        theme: AppTheme.lightTheme,
        home: Scaffold(
          body: YoneticiDuyurularTab(service: service),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Yayında'), findsOneWidget);
    expect(find.text('Pasif'), findsOneWidget);
    // Normal duyuruda rozet gizlenmeli, önemli duyuruda "Önemli" rozeti görünmeli
    expect(find.text('Normal'), findsNothing);
    expect(find.text('Önemli'), findsOneWidget);
    expect(find.text('Pasife Al'), findsOneWidget);
    expect(find.text('Tekrar Yayınla'), findsOneWidget);

    await tester.tap(find.text('Pasife Al'));
    await tester.pumpAndSettle();

    expect(service.durumGuncellemeleri.first, (1, false));
    expect(find.text('Duyuru pasife alındı.'), findsOneWidget);
    expect(find.text('Tekrar Yayınla'), findsNWidgets(2));

    // Yeni Duyuru modalı: Önem Derecesi dropdown ve Yayın Tarihi yerine Önemli Duyuru checkbox olmalı
    rootScaffoldMessengerKey.currentState?.clearSnackBars();
    await tester.pumpAndSettle();
    await tester.tap(find.text('Yeni Duyuru'));
    await tester.pumpAndSettle();

    expect(find.text('Önemli Duyuru'), findsOneWidget);
    expect(find.text('Önem Derecesi'), findsNothing);
    expect(find.text('Yayın Tarihi'), findsNothing);

    await tester.enterText(
      find.widgetWithText(TextFormField, 'Başlık'),
      'Acil Su Kesintisi',
    );
    await tester.enterText(
      find.widgetWithText(TextFormField, 'İçerik'),
      'Yarın sabah bakım yapılacaktır.',
    );
    await tester.tap(find.text('Önemli Duyuru'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Yayınla'));
    await tester.pumpAndSettle();

    expect(service.sonEklenenDuyuruOnem, 'onemli');
    expect(find.text('Acil Su Kesintisi'), findsOneWidget);
  });

  testWidgets(
    'YoneticiYonetimTab plaka CRUD, canli sifre kontrolu ve KVKK loglari kucuk ekranda hatasiz calisir',
    (WidgetTester tester) async {
      tester.view.physicalSize = const Size(360, 640);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      final service = _FakeYoneticiService();

      await tester.pumpWidget(
        MaterialApp(
          scaffoldMessengerKey: rootScaffoldMessengerKey,
          theme: AppTheme.lightTheme,
          home: Scaffold(body: YoneticiYonetimTab(service: service)),
        ),
      );
      await tester.pumpAndSettle();

      // 1. Plakaları Yönet alt penceresi: tüm mevcut plakalar görünür, düzenlenir ve silinir
      expect(find.text('Plakaları Yönet'), findsOneWidget);
      await tester.tap(find.text('Plakaları Yönet'));
      await tester.pumpAndSettle();
      expect(find.text('Plakaları Yönet — Mehmet Kaya'), findsOneWidget);
      expect(find.text('#7 • 34 YNT 777'), findsWidgets);
      expect(find.text('#8 • 34 ESK 111'), findsWidgets);
      expect(find.text('Düzenle'), findsNWidgets(2));
      final sheetSilButtons = find.descendant(
        of: find.byType(BottomSheet),
        matching: find.text('Sil'),
      );
      expect(sheetSilButtons, findsNWidgets(2));

      await tester.tap(find.text('Düzenle').first);
      await tester.pumpAndSettle();
      await tester.enterText(
        find.widgetWithText(TextFormField, 'Plaka'),
        '34 new 888',
      );
      await tester.tap(find.text('Kaydet'));
      await tester.pumpAndSettle();
      expect(service.sonGuncellenenPlaka, '34 NEW 888');

      // Sil butonunu ve onay diyaloğunu doğrula
      await tester.tap(sheetSilButtons.last);
      await tester.pumpAndSettle();
      expect(find.text('Plakayı Sil'), findsOneWidget);
      await tester.tap(find.widgetWithText(FilledButton, 'Sil'));
      await tester.pumpAndSettle();
      expect(find.text('#8 • 34 ESK 111'), findsNothing);

      await tester.tap(find.byTooltip('Kapat'));
      await tester.pumpAndSettle();

      // 2. Yeni Kullanıcı oluşturma formu: Şifre Tekrar, göz ikonu (obscureText gerçekten değişir) ve canlı kurallar
      rootScaffoldMessengerKey.currentState?.clearSnackBars();
      await tester.pumpAndSettle();
      await tester.tap(find.text('Yeni Kullanıcı'));
      await tester.pumpAndSettle();
      expect(find.text('Şifre Tekrar'), findsOneWidget);
      expect(find.text('En az 8 karakter'), findsOneWidget);
      expect(find.text('Şifreler eşleşiyor'), findsOneWidget);
      expect(find.byIcon(Icons.visibility_outlined), findsNWidgets(2));

      final sifreEditableBefore = tester.widget<EditableText>(
        find.descendant(
          of: find.widgetWithText(TextFormField, 'Şifre'),
          matching: find.byType(EditableText),
        ),
      );
      expect(sifreEditableBefore.obscureText, isTrue);

      await tester.tap(find.byIcon(Icons.visibility_outlined).first);
      await tester.pumpAndSettle();
      final sifreEditableAfter = tester.widget<EditableText>(
        find.descendant(
          of: find.widgetWithText(TextFormField, 'Şifre'),
          matching: find.byType(EditableText),
        ),
      );
      expect(sifreEditableAfter.obscureText, isFalse);
      expect(find.byIcon(Icons.visibility_off_outlined), findsOneWidget);

      await tester.enterText(
        find.widgetWithText(TextFormField, 'Şifre'),
        'Guclu123',
      );
      await tester.enterText(
        find.widgetWithText(TextFormField, 'Şifre Tekrar'),
        'Guclu123',
      );
      await tester.pumpAndSettle();
      expect(find.byIcon(Icons.check_circle), findsNWidgets(4));

      Navigator.of(tester.element(find.text('Yeni Kullanıcı Oluştur'))).pop();
      await tester.pumpAndSettle();

      // 3. Güvenlik Logları sekmesinde KVKK isim gizleme kontrolü
      await tester.tap(find.text('Güvenlik Logları'));
      await tester.pumpAndSettle();
      expect(find.text('Gizli Misafir Ismi'), findsNothing);
      expect(find.text('Araç'), findsOneWidget);
      expect(find.text('Misafir'), findsOneWidget);
      expect(find.text('Kayıtlı Sakin Aracı'), findsOneWidget);
      expect(find.text('34 KVK 99'), findsOneWidget);
    },
  );

  testWidgets(
    'YoneticiYonetimTab site sakini silme onay modali ile daireyi bosaltir',
    (WidgetTester tester) async {
      tester.view.physicalSize = const Size(360, 640);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      final service = _FakeYoneticiService();

      await tester.pumpWidget(
        MaterialApp(
          scaffoldMessengerKey: rootScaffoldMessengerKey,
          theme: AppTheme.lightTheme,
          home: Scaffold(body: YoneticiYonetimTab(service: service)),
        ),
      );
      await tester.pumpAndSettle();

      expect(find.text('Dolu'), findsOneWidget);
      expect(find.text('Sil'), findsOneWidget);

      await tester.tap(find.text('Sil'));
      await tester.pumpAndSettle();

      expect(find.text('Site Sakinini Sil'), findsOneWidget);
      expect(
        find.textContaining(
          'Bu site sakinini silmek istediğinize emin misiniz? Bu işlem geri alınamaz.',
        ),
        findsOneWidget,
      );

      await tester.tap(find.widgetWithText(FilledButton, 'Sil'));
      await tester.pumpAndSettle();

      expect(service.sonSilinenSakinId, 10);
      expect(find.text('Dolu'), findsNothing);
      expect(find.text('Boş'), findsNWidgets(2));
    },
  );

  testWidgets(
    'Koyu tema gecis butonu anlik tema degistirir ve 360x640 ekranda tasma olmaz',
    (WidgetTester tester) async {
      tester.view.physicalSize = const Size(360, 640);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      final themeProvider = ThemeProvider(
        initialThemeMode: ThemeMode.light,
        persist: false,
      );
      final authProvider = AuthProvider(
        storage: _FakeTokenStorage(),
        initialStatus: AuthStatus.authenticated,
        initialUser: const UserModel(
          id: 1,
          username: 'admin',
          firstName: 'Site',
          lastName: 'Yöneticisi',
          adSoyad: 'Site Yöneticisi',
          phone: '',
          role: 'yonetici',
          roleDisplay: 'Yönetici',
        ),
      );

      await tester.pumpWidget(
        SiteYonetimApp(
          authProvider: authProvider,
          themeProvider: themeProvider,
        ),
      );
      await tester.pumpAndSettle();

      expect(themeProvider.isDark, isFalse);
      expect(find.byIcon(Icons.dark_mode_outlined), findsOneWidget);

      await tester.tap(find.byIcon(Icons.dark_mode_outlined));
      await tester.pumpAndSettle();

      expect(themeProvider.isDark, isTrue);
      expect(find.byIcon(Icons.light_mode_outlined), findsOneWidget);

      final ctx = tester.element(find.text('Yönetici Özeti'));
      expect(Theme.of(ctx).brightness, Brightness.dark);

      // Koyu temada YöneticiYonetimTab ve kartların taşma olmadan render edilmesi
      final service = _FakeYoneticiService();
      await tester.pumpWidget(
        MaterialApp(
          scaffoldMessengerKey: rootScaffoldMessengerKey,
          theme: AppTheme.lightTheme,
          darkTheme: AppTheme.darkTheme,
          themeMode: ThemeMode.dark,
          home: Scaffold(body: YoneticiYonetimTab(service: service)),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Plakaları Yönet'), findsOneWidget);
      expect(find.text('Sil'), findsOneWidget);
    },
  );

  testWidgets(
    'YoneticiDashboardTab pasta ve cubuk grafikleri 360x640 acik ve koyu temada tasma olmadan cizer',
    (WidgetTester tester) async {
      tester.view.physicalSize = const Size(360, 640);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      final service = _FakeYoneticiService();
      for (final mode in [ThemeMode.light, ThemeMode.dark]) {
        await tester.pumpWidget(
          MaterialApp(
            key: ValueKey('dash_app_$mode'),
            theme: AppTheme.lightTheme,
            darkTheme: AppTheme.darkTheme,
            themeMode: mode,
            home: Scaffold(
              body: YoneticiDashboardTab(
                key: ValueKey('dash_tab_$mode'),
                service: service,
                onNavigateTab: (_) {},
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();

        final listScrollable = find
            .descendant(
              of: find.byType(ListView),
              matching: find.byType(Scrollable),
            )
            .first;
        for (final chartTitle in [
          'Aidat Tahsilat Dağılımı (%)',
          'Blok Bazlı Tahsilat Karşılaştırması',
        ]) {
          await tester.scrollUntilVisible(
            find.text(chartTitle),
            180,
            scrollable: listScrollable,
          );
          await tester.pumpAndSettle();
          expect(find.text(chartTitle), findsOneWidget);
        }
        // Kaldırılan 2 grafik artık görünmemeli
        expect(find.text('Ortak Alan Arıza Durum Dağılımı (%)'), findsNothing);
        expect(find.text('Kapı Giriş Türü Dağılımı'), findsNothing);
      }
    },
  );

  testWidgets(
    'YoneticiArizalarTab yalnizca cozulen arizalarda Sil butonu gosterir ve onay ile siler',
    (WidgetTester tester) async {
      tester.view.physicalSize = const Size(360, 640);
      tester.view.devicePixelRatio = 1.0;
      addTearDown(() {
        tester.view.resetPhysicalSize();
        tester.view.resetDevicePixelRatio();
      });

      final service = _FakeYoneticiService();
      await tester.pumpWidget(
        MaterialApp(
          scaffoldMessengerKey: rootScaffoldMessengerKey,
          theme: AppTheme.lightTheme,
          home: Scaffold(body: YoneticiArizalarTab(service: service)),
        ),
      );
      await tester.pumpAndSettle();

      // Sadece çözüldü durumundaki arıza kartında 1 adet Sil butonu olmalı
      expect(find.text('Asansör Arızası'), findsOneWidget);
      expect(find.text('Koridor / Merdiven Aydınlatması'), findsOneWidget);
      expect(find.text('Sil'), findsOneWidget);

      await tester.ensureVisible(find.text('Sil'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Sil'));
      await tester.pumpAndSettle();

      expect(find.text('Çözülen Arızayı Sil'), findsOneWidget);
      expect(
        find.textContaining(
          'Çözülen bu arıza kaydını silmek istediğinize emin misiniz?',
        ),
        findsOneWidget,
      );

      await tester.tap(find.widgetWithText(FilledButton, 'Sil'));
      await tester.pumpAndSettle();

      expect(service.sonSilinenArizaId, 102);
      expect(find.text('Koridor / Merdiven Aydınlatması'), findsNothing);
      expect(find.text('Asansör Arızası'), findsOneWidget);
    },
  );
}
