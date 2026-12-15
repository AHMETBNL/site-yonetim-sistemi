from __future__ import annotations

import os
from decimal import Decimal
from io import BytesIO
from xml.sax.saxutils import escape

from django.db.models import Q
from django.http import HttpResponse
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from api.utils import normalize_blok_filter
from yonetim.models import Aidat, Daire

_FONT_ADAYLARI = (
    (r'C:\Windows\Fonts\arial.ttf', r'C:\Windows\Fonts\arialbd.ttf'),
    (r'C:\Windows\Fonts\calibri.ttf', r'C:\Windows\Fonts\calibrib.ttf'),
    (
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
    ),
    (
        '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
        '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
    ),
)

_FONT_REGULAR_NAME = 'AppFont'
_FONT_BOLD_NAME = 'AppFont-Bold'


def _register_unicode_fonts() -> tuple[str, str, str]:
    """Türkçe karakterleri destekleyen TTF yazı tipini ReportLab'a kaydeder."""
    try:
        reg_font = pdfmetrics.getFont(_FONT_REGULAR_NAME)
        pdfmetrics.getFont(_FONT_BOLD_NAME)
        has_tl = bool(getattr(reg_font.face, 'charToGlyph', {}).get(0x20BA))
        return _FONT_REGULAR_NAME, _FONT_BOLD_NAME, ('₺' if has_tl else 'TL')
    except KeyError:
        pass

    for reg_path, bold_path in _FONT_ADAYLARI:
        if os.path.exists(reg_path):
            reg_font = TTFont(_FONT_REGULAR_NAME, reg_path)
            pdfmetrics.registerFont(reg_font)
            bold_target = bold_path if os.path.exists(bold_path) else reg_path
            pdfmetrics.registerFont(TTFont(_FONT_BOLD_NAME, bold_target))
            has_tl = bool(getattr(reg_font.face, 'charToGlyph', {}).get(0x20BA))
            return _FONT_REGULAR_NAME, _FONT_BOLD_NAME, ('₺' if has_tl else 'TL')

    return 'Helvetica', 'Helvetica-Bold', 'TL'


def format_tl(tutar: Decimal | int | float | None, currency_symbol: str = '₺') -> str:
    """Tutarı Türk para biçiminde (1.500,00 ₺) döndürür."""
    deger = Decimal(tutar or 0).quantize(Decimal('0.01'))
    formatted = f'{deger:,.2f}'.replace(',', '_').replace('.', ',').replace('_', '.')
    return f'{formatted} {currency_symbol}'


def filter_aidat_queryset(params):
    """Web ve API için ortak aidat filtreleme mantığı; (queryset, filtre_ozeti) döndürür."""
    blok = normalize_blok_filter(params.get('blok', ''))
    daire_raw = (params.get('daire') or '').strip()
    donem = (params.get('donem') or '').strip()
    durum = (params.get('durum') or '').strip().lower()
    odendi_param = (params.get('odendi_mi') or '').strip().lower()
    search = (params.get('search') or params.get('q') or '').strip()

    aidatlar = Aidat.objects.select_related('daire', 'daire__sakin').order_by(
        'daire__blok', 'daire__daire_no', '-olusturma_tarihi'
    )
    filtre_parcalari: list[str] = []

    if blok:
        aidatlar = aidatlar.filter(daire__blok=blok)
        filtre_parcalari.append(f'Blok: {blok}')

    if daire_raw.isdigit():
        daire_id = int(daire_raw)
        aidatlar = aidatlar.filter(daire_id=daire_id)
        daire_obj = Daire.objects.filter(pk=daire_id).first()
        filtre_parcalari.append(f'Daire: {daire_obj}' if daire_obj else f'Daire ID: {daire_id}')

    if donem:
        aidatlar = aidatlar.filter(donem=donem)
        filtre_parcalari.append(f'Dönem: {donem}')

    durum_token = durum or odendi_param
    if durum_token in ('odendi', 'true', '1', 'evet'):
        aidatlar = aidatlar.filter(odendi_mi=True)
        filtre_parcalari.append('Durum: Ödendi')
    elif durum_token == 'gecikmis':
        aidatlar = aidatlar.filter(odendi_mi=False)
        filtre_parcalari.append('Durum: Gecikmiş / Ödenmedi')
    elif durum_token in ('odenmedi', 'false', '0', 'hayir'):
        aidatlar = aidatlar.filter(odendi_mi=False)
        filtre_parcalari.append('Durum: Ödenmedi')

    if search:
        q_filtre = (
            Q(daire__blok__icontains=search)
            | Q(donem__icontains=search)
            | Q(daire__sakin__first_name__icontains=search)
            | Q(daire__sakin__last_name__icontains=search)
            | Q(daire__sakin__username__icontains=search)
        )
        if search.isdigit():
            q_filtre |= Q(daire__daire_no=int(search))
        aidatlar = aidatlar.filter(q_filtre)
        filtre_parcalari.append(f'Arama: "{search}"')

    filtre_ozeti = ' | '.join(filtre_parcalari) if filtre_parcalari else 'Tümü (Filtre uygulanmadı)'
    return aidatlar, filtre_ozeti


def build_aidat_pdf_bytes(
    aidat_queryset,
    filtre_ozeti: str,
    olusturan_adi: str = '',
) -> bytes:
    """Filtrelenmiş aidat kayıtlarından Türkçe karakter destekli PDF baytları üretir."""
    font_reg, font_bold, currency_symbol = _register_unicode_fonts()

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=16 * mm,
        bottomMargin=18 * mm,
        title='Site Aidat Durum Raporu',
    )

    styles = getSampleStyleSheet()
    style_title = ParagraphStyle(
        'RaporBaslik',
        parent=styles['Heading1'],
        fontName=font_bold,
        fontSize=16,
        leading=20,
        textColor=colors.HexColor('#1E293B'),
        spaceAfter=4,
    )
    style_meta = ParagraphStyle(
        'RaporMeta',
        parent=styles['Normal'],
        fontName=font_reg,
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#475569'),
    )
    style_th = ParagraphStyle(
        'TabloBaslik',
        parent=styles['Normal'],
        fontName=font_bold,
        fontSize=8.5,
        leading=11,
        textColor=colors.white,
        alignment=TA_LEFT,
    )
    style_th_right = ParagraphStyle(
        'TabloBaslikSag',
        parent=style_th,
        alignment=TA_RIGHT,
    )
    style_td = ParagraphStyle(
        'TabloHucre',
        parent=styles['Normal'],
        fontName=font_reg,
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#0F172A'),
    )
    style_td_right = ParagraphStyle(
        'TabloHucreSag',
        parent=style_td,
        fontName=font_bold,
        alignment=TA_RIGHT,
    )
    style_paid = ParagraphStyle(
        'OdendiHucre',
        parent=style_td,
        fontName=font_bold,
        textColor=colors.HexColor('#065F46'),
    )
    style_unpaid = ParagraphStyle(
        'OdenmediHucre',
        parent=style_td,
        fontName=font_bold,
        textColor=colors.HexColor('#991B1B'),
    )
    style_paid_right = ParagraphStyle(
        'OdendiHucreSag',
        parent=style_paid,
        alignment=TA_RIGHT,
    )
    style_unpaid_right = ParagraphStyle(
        'OdenmediHucreSag',
        parent=style_unpaid,
        alignment=TA_RIGHT,
    )

    rapor_tarihi = timezone.localtime(timezone.now()).strftime('%d.%m.%Y %H:%M')
    olusturan_etiket = (olusturan_adi or '').strip() or 'Site Yönetimi'

    story = [
        Paragraph('Site Yönetim Sistemi — Site Aidat Durum Raporu', style_title),
        Paragraph(f'<b>Rapor Tarihi:</b> {escape(rapor_tarihi)}', style_meta),
        Paragraph(f'<b>Raporu Oluşturan Yönetici:</b> {escape(olusturan_etiket)}', style_meta),
        Paragraph(f'<b>Uygulanan Filtreler:</b> {escape(filtre_ozeti)}', style_meta),
        Spacer(1, 6 * mm),
    ]

    kayitlar = list(aidat_queryset)
    toplam_tutar = Decimal('0.00')
    odenen_tutar = Decimal('0.00')
    odenmeyen_tutar = Decimal('0.00')
    odenen_sayisi = 0
    odenmeyen_sayisi = 0

    tablo_verisi = [
        [
            Paragraph('Blok / Daire', style_th),
            Paragraph('Site Sakini', style_th),
            Paragraph('Dönem', style_th),
            Paragraph('Tutar', style_th_right),
            Paragraph('Ödeme Durumu', style_th),
            Paragraph('Ödeme Tarihi', style_th),
        ]
    ]

    odenmemis_satir_indeksleri: list[int] = []
    if kayitlar:
        for row_idx, aidat in enumerate(kayitlar, start=1):
            toplam_tutar += aidat.tutar
            if aidat.odendi_mi:
                odenen_sayisi += 1
                odenen_tutar += aidat.tutar
                durum_p = Paragraph('Ödendi', style_paid)
                tutar_p = Paragraph(
                    escape(format_tl(aidat.tutar, currency_symbol)),
                    style_td_right,
                )
            else:
                odenmeyen_sayisi += 1
                odenmeyen_tutar += aidat.tutar
                odenmemis_satir_indeksleri.append(row_idx)
                durum_p = Paragraph('Ödenmedi / Gecikmiş', style_unpaid)
                tutar_p = Paragraph(
                    escape(format_tl(aidat.tutar, currency_symbol)),
                    style_unpaid_right,
                )

            sakin_ad = aidat.daire.sakin.ad_soyad if aidat.daire.sakin else 'Boş Daire'
            donem_metni = aidat.donem
            if aidat.aciklama:
                donem_metni = f'{aidat.donem}<br/><font size="7" color="#64748B">{escape(aidat.aciklama)}</font>'
            else:
                donem_metni = escape(aidat.donem)
            odeme_tarih = (
                timezone.localtime(aidat.odeme_tarihi).strftime('%d.%m.%Y %H:%M')
                if aidat.odeme_tarihi
                else '—'
            )

            tablo_verisi.append(
                [
                    Paragraph(escape(str(aidat.daire)), style_td),
                    Paragraph(escape(sakin_ad), style_td),
                    Paragraph(donem_metni, style_td),
                    tutar_p,
                    durum_p,
                    Paragraph(escape(odeme_tarih), style_td),
                ]
            )
    else:
        tablo_verisi.append(
            [
                Paragraph('Seçili filtrelere uygun aidat kaydı bulunamadı.', style_td),
                '',
                '',
                '',
                '',
                '',
            ]
        )

    col_widths = [32 * mm, 42 * mm, 29 * mm, 26 * mm, 25 * mm, 28 * mm]
    tablo = Table(tablo_verisi, colWidths=col_widths, repeatRows=1)

    stil_komutlari = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E293B')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#CBD5E1')),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        (
            'ROWBACKGROUNDS',
            (0, 1),
            (-1, -1),
            [colors.white, colors.HexColor('#F8FAFC')],
        ),
    ]
    if not kayitlar:
        stil_komutlari.append(('SPAN', (0, 1), (-1, 1)))
        stil_komutlari.append(('ALIGN', (0, 1), (-1, 1), 'CENTER'))
    else:
        for r_idx in odenmemis_satir_indeksleri:
            stil_komutlari.append(
                ('BACKGROUND', (0, r_idx), (-1, r_idx), colors.HexColor('#FEF2F2'))
            )

    tablo.setStyle(TableStyle(stil_komutlari))
    story.append(tablo)
    story.append(Spacer(1, 6 * mm))

    ozet_baslik = ParagraphStyle(
        'OzetBaslik',
        parent=style_td,
        fontName=font_bold,
        fontSize=9.5,
        textColor=colors.HexColor('#1E293B'),
    )
    ozet_tablo = Table(
        [
            [Paragraph('Toplamlar ve Özet Bilgiler', ozet_baslik), ''],
            [
                Paragraph('Toplam Kayıt Sayısı', style_td),
                Paragraph(
                    f'{len(kayitlar)} adet (Ödenen: {odenen_sayisi} / Ödenmeyen: {odenmeyen_sayisi})',
                    style_td_right,
                ),
            ],
            [
                Paragraph('Toplam Aidat Tutarı', style_td),
                Paragraph(format_tl(toplam_tutar, currency_symbol), style_td_right),
            ],
            [
                Paragraph('Ödenen Toplam Tutar', style_paid),
                Paragraph(escape(format_tl(odenen_tutar, currency_symbol)), style_paid_right),
            ],
            [
                Paragraph('Ödenmeyen / Gecikmiş Toplam Tutar', style_unpaid),
                Paragraph(escape(format_tl(odenmeyen_tutar, currency_symbol)), style_unpaid_right),
            ],
        ],
        colWidths=[76 * mm, 106 * mm],
    )
    ozet_tablo.setStyle(
        TableStyle(
            [
                ('SPAN', (0, 0), (1, 0)),
                ('BACKGROUND', (0, 0), (1, 0), colors.HexColor('#F1F5F9')),
                ('BOX', (0, 0), (-1, -1), 0.75, colors.HexColor('#94A3B8')),
                ('INNERGRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#E2E8F0')),
                ('ALIGN', (1, 1), (1, -1), 'RIGHT'),
                ('TOPPADDING', (0, 0), (-1, -1), 5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
                ('LEFTPADDING', (0, 0), (-1, -1), 8),
                ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(ozet_tablo)

    def _draw_footer(canvas, document):
        canvas.saveState()
        canvas.setFont(font_reg, 8)
        canvas.setFillColor(colors.HexColor('#64748B'))
        canvas.drawString(14 * mm, 10 * mm, 'Site Yönetim Sistemi - Aidat Durum Raporu')
        canvas.drawRightString(A4[0] - 14 * mm, 10 * mm, f'Sayfa {document.page}')
        canvas.restoreState()

    doc.build(story, onFirstPage=_draw_footer, onLaterPages=_draw_footer)
    return buffer.getvalue()


def build_aidat_pdf_response(params, olusturan_adi: str = '') -> HttpResponse:
    """Query parametrelerine göre filtrelenmiş Aidat PDF indirme HttpResponse'u döndürür."""
    aidatlar, filtre_ozeti = filter_aidat_queryset(params)
    pdf_bytes = build_aidat_pdf_bytes(
        aidatlar,
        filtre_ozeti,
        olusturan_adi=olusturan_adi,
    )
    zaman = timezone.localtime(timezone.now()).strftime('%Y%m%d-%H%M')
    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = (
        f'attachment; filename="site-aidat-raporu-{zaman}.pdf"'
    )
    return response
