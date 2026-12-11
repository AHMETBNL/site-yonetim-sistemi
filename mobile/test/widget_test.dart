import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:site_yonetim_mobile/core/storage/token_storage.dart';
import 'package:site_yonetim_mobile/main.dart';
import 'package:site_yonetim_mobile/models/user_model.dart';
import 'package:site_yonetim_mobile/providers/auth_provider.dart';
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

void main() {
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

    // Alt navigasyon sekmeleri arasında geçiş (iç içe Scaffold olmamalı)
    await tester.tap(find.text('Aidatlar'));
    await tester.pumpAndSettle();
    expect(find.text('Aidat Yönetimi'), findsOneWidget);

    await tester.tap(find.text('Duyurular'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Yönetim'));
    await tester.pumpAndSettle();
    expect(find.text('Daire & Kullanıcı'), findsOneWidget);

    // Çıkış dialogunu aç ve onayla -> LoginScreen'e hatasız dönmeli
    await tester.tap(find.byTooltip('Çıkış Yap'));
    await tester.pumpAndSettle();
    expect(find.text('Hesabınızdan çıkış yapmak istediğinize emin misiniz?'), findsOneWidget);

    await tester.tap(find.widgetWithText(FilledButton, 'Çıkış Yap'));
    await tester.pumpAndSettle(const Duration(milliseconds: 300));

    expect(find.text('Hesabınıza Giriş Yapın'), findsOneWidget);
  });
}
