from __future__ import annotations

from decimal import Decimal

from django.db.models import Sum

from yonetim.models import Aidat, Daire, OrtakAlanArizasi, ZiyaretciKaydi


def get_yonetici_analytics() -> dict:
    """Yönetici Dashboard pasta ve çubuk grafikleri için canlı veritabanı istatistikleri."""
    # 1. Aidat Tahsilat Dağılımı (%)
    aidat_odenen_qs = Aidat.objects.filter(odendi_mi=True)
    aidat_odenmeyen_qs = Aidat.objects.filter(odendi_mi=False)
    odenen_sayisi = aidat_odenen_qs.count()
    odenmeyen_sayisi = aidat_odenmeyen_qs.count()
    toplam_aidat = odenen_sayisi + odenmeyen_sayisi

    odenen_tutar = aidat_odenen_qs.aggregate(t=Sum('tutar'))['t'] or Decimal('0.00')
    odenmeyen_tutar = aidat_odenmeyen_qs.aggregate(t=Sum('tutar'))['t'] or Decimal('0.00')

    if toplam_aidat > 0:
        odenen_yuzde = round((odenen_sayisi / toplam_aidat) * 100)
        odenmeyen_yuzde = 100 - odenen_yuzde
    else:
        odenen_yuzde = 0
        odenmeyen_yuzde = 0

    # 2. Ortak Alan Arıza Durum Dağılımı (%)
    cozuldu_sayisi = OrtakAlanArizasi.objects.filter(
        durum=OrtakAlanArizasi.Durum.COZULDU
    ).count()
    islemde_sayisi = OrtakAlanArizasi.objects.filter(
        durum=OrtakAlanArizasi.Durum.ISLEMDE
    ).count()
    yeni_sayisi = OrtakAlanArizasi.objects.filter(
        durum=OrtakAlanArizasi.Durum.YENI
    ).count()
    toplam_ariza = cozuldu_sayisi + islemde_sayisi + yeni_sayisi

    if toplam_ariza > 0:
        cozuldu_yuzde = round((cozuldu_sayisi / toplam_ariza) * 100)
        islemde_yuzde = round((islemde_sayisi / toplam_ariza) * 100)
        yeni_yuzde = max(0, 100 - cozuldu_yuzde - islemde_yuzde)
    else:
        cozuldu_yuzde = 0
        islemde_yuzde = 0
        yeni_yuzde = 0

    # 3. Blok Bazlı Tahsilat Karşılaştırması (Ödenen vs Ödenmeyen tutarlar)
    aidat_bloklar = sorted(set(Aidat.objects.values_list('daire__blok', flat=True)))
    if not aidat_bloklar:
        hedef_bloklar = list(
            Daire.objects.values_list('blok', flat=True).distinct().order_by('blok')[:2]
        )
    else:
        hedef_bloklar = list(aidat_bloklar)
        for varsayilan_blok in ('A Blok', 'B Blok'):
            if (
                varsayilan_blok not in hedef_bloklar
                and Daire.objects.filter(blok=varsayilan_blok).exists()
            ):
                hedef_bloklar.append(varsayilan_blok)
        hedef_bloklar = sorted(set(hedef_bloklar))

    blok_tahsilat = []
    for blok in hedef_bloklar:
        b_odenen = (
            Aidat.objects.filter(daire__blok=blok, odendi_mi=True).aggregate(t=Sum('tutar'))['t']
            or Decimal('0.00')
        )
        b_odenmeyen = (
            Aidat.objects.filter(daire__blok=blok, odendi_mi=False).aggregate(t=Sum('tutar'))['t']
            or Decimal('0.00')
        )
        blok_tahsilat.append(
            {
                'blok': blok,
                'odenen_tutar': float(b_odenen),
                'odenmeyen_tutar': float(b_odenmeyen),
            }
        )

    # 4. Kapı Giriş Türü Dağılımı (Araç vs Yaya)
    arac_sayisi = ZiyaretciKaydi.objects.filter(
        giris_tipi=ZiyaretciKaydi.GirisTipi.ARAC
    ).count()
    yaya_sayisi = ZiyaretciKaydi.objects.filter(
        giris_tipi=ZiyaretciKaydi.GirisTipi.YAYA
    ).count()

    return {
        'aidat_dagilim': {
            'odenen_sayisi': odenen_sayisi,
            'odenmeyen_sayisi': odenmeyen_sayisi,
            'odenen_tutar': float(odenen_tutar),
            'odenmeyen_tutar': float(odenmeyen_tutar),
            'odenen_yuzde': odenen_yuzde,
            'odenmeyen_yuzde': odenmeyen_yuzde,
        },
        'ariza_dagilim': {
            'cozuldu_sayisi': cozuldu_sayisi,
            'islemde_sayisi': islemde_sayisi,
            'yeni_sayisi': yeni_sayisi,
            'cozuldu_yuzde': cozuldu_yuzde,
            'islemde_yuzde': islemde_yuzde,
            'yeni_yuzde': yeni_yuzde,
        },
        'blok_tahsilat': blok_tahsilat,
        'kapi_giris': {
            'arac_sayisi': arac_sayisi,
            'yaya_sayisi': yaya_sayisi,
        },
    }
