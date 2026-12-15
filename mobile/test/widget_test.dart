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
import 'package:site_yonetim_mobile/models/dashboard_model.dart';
import 'package:site_yonetim_mobile/models/duyuru_model.dart';
import 'package:site_yonetim_mobile/models/sakin_plaka_model.dart';
import 'package:site_yonetim_mobile/models/user_model.dart';
import 'package:site_yonetim_mobile/models/ziyaretci_model.dart';
import 'package:site_yonetim_mobile/providers/auth_provider.dart';
import 'package:site_yonetim_mobile/screens/guvenlik/guvenlik_screen.dart';
import 'package:site_yonetim_mobile/screens/sakin/tabs/sakin_home_tab.dart';
import 'package:site_yonetim_mobile/screens/yonetici/tabs/yonetici_aidatlar_tab.dart';
import 'package:site_yonetim_mobile/screens/yonetici/tabs/yonetici_duyurular_tab.dart';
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
  Future<List<SakinPlakaModel>> getPlakalar({String? search}) async {
    return const [
      SakinPlakaModel(
        id: 5,
        plakaId: 5,
        sakinId: 10,
        sakinAdSoyad: 'Mehmet Kaya',
        daireBilgi: DaireModel(id: 1, blok: 'A Blok', daireNo: 1),
        plaka: '34 ABC 101',
        aracBilgisi: 'Beyaz Renault Clio',
      ),
    ];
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
  final List<(int, bool)> durumGuncellemeleri = [];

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
    expect(find.text('Demo Test Hesapları'), findsNothing);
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
        username: 'Ahmetbnl',
        firstName: 'Ahmet',
        lastName: '',
        adSoyad: 'Ahmet',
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

    expect(find.text('Kayıtlı Sakin Aracı'), findsOneWidget);
    expect(find.text('34 ABC 101'), findsOneWidget);

    // Kayıtlı Araçlar sekmesine geç
    await tester.tap(find.text('Kayıtlı Araçlar'));
    await tester.pumpAndSettle();

    expect(find.text('Site Sakini Plaka Tanımla'), findsOneWidget);
    await tester.drag(find.byType(ListView), const Offset(0, -500));
    await tester.pumpAndSettle();
    expect(find.text('#5 • 34 ABC 101'), findsOneWidget);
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

    await tester.tap(find.text('A Blok'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('PDF İndir'));
    await tester.pumpAndSettle();

    expect(service.sonPdfBlok, 'A');
    expect(kaydedilenAd, 'site-aidat-raporu-test.pdf');
    expect(String.fromCharCodes(kaydedilenBytes!).startsWith('%PDF-'), isTrue);
    expect(find.text('PDF indirildi: site-aidat-raporu-test.pdf'), findsOneWidget);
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
    expect(find.text('Pasife Al'), findsOneWidget);
    expect(find.text('Tekrar Yayınla'), findsOneWidget);

    await tester.tap(find.text('Pasife Al'));
    await tester.pumpAndSettle();

    expect(service.durumGuncellemeleri.first, (1, false));
    expect(find.text('Duyuru pasife alındı.'), findsOneWidget);
    expect(find.text('Tekrar Yayınla'), findsNWidgets(2));
  });
}
