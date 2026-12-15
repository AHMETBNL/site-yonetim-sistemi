from decimal import Decimal

from django.contrib import messages
from django.db import IntegrityError, transaction
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import CustomUser
from yonetim.forms import (
    ArizaGorevliAtaForm,
    DaireForm,
    DuyuruForm,
    KullaniciOlusturForm,
    TekliAidatForm,
    TopluAidatForm,
)
from yonetim.analytics import get_yonetici_analytics
from yonetim.models import Aidat, Daire, Duyuru, OrtakAlanArizasi, SakinPlaka, ZiyaretciKaydi
from yonetim.pdf_utils import build_aidat_pdf_response, filter_aidat_queryset


@role_required(CustomUser.Role.YONETICI)
def dashboard(request):
    """Yönetici ana özet ekranı."""
    toplam_aidat_sayisi = Aidat.objects.count()
    odenen_aidat_sayisi = Aidat.objects.filter(odendi_mi=True).count()
    odenmeyen_aidat_sayisi = Aidat.objects.filter(odendi_mi=False).count()
    odenmeyen_tutar = (
        Aidat.objects.filter(odendi_mi=False).aggregate(toplam=Sum('tutar'))['toplam']
        or Decimal('0.00')
    )
    tahsilat_orani = (
        round((odenen_aidat_sayisi / toplam_aidat_sayisi) * 100)
        if toplam_aidat_sayisi > 0
        else 0
    )

    acik_ariza_sayisi = OrtakAlanArizasi.objects.exclude(
        durum=OrtakAlanArizasi.Durum.COZULDU
    ).count()
    aktif_duyuru_sayisi = Duyuru.objects.filter(aktif_mi=True).count()
    icerideki_ziyaretci_sayisi = ZiyaretciKaydi.objects.filter(
        cikis_saati__isnull=True
    ).count()

    son_arizalar = OrtakAlanArizasi.objects.select_related(
        'daire', 'atanan_gorevli'
    ).order_by('-olusturma_tarihi')[:5]
    son_duyurular = Duyuru.objects.select_related('olusturan').order_by('-yayin_tarihi')[:4]
    aktif_ziyaretciler = list(
        ZiyaretciKaydi.objects.select_related('daire').filter(
            cikis_saati__isnull=True
        )[:5]
    )
    aktif_plakalar = [k.plaka for k in aktif_ziyaretciler if k.plaka]
    kayitli_plaka_set = (
        set(SakinPlaka.objects.filter(plaka__in=aktif_plakalar).values_list('plaka', flat=True))
        if aktif_plakalar
        else set()
    )
    for k in aktif_ziyaretciler:
        k.kayitli_sakin_araci = (
            k.giris_tipi == ZiyaretciKaydi.GirisTipi.ARAC and k.plaka in kayitli_plaka_set
        )

    analitik = get_yonetici_analytics()

    return render(
        request,
        'yonetici/dashboard.html',
        {
            'toplam_aidat_sayisi': toplam_aidat_sayisi,
            'odenen_aidat_sayisi': odenen_aidat_sayisi,
            'odenmeyen_aidat_sayisi': odenmeyen_aidat_sayisi,
            'odenmeyen_tutar': odenmeyen_tutar,
            'tahsilat_orani': tahsilat_orani,
            'acik_ariza_sayisi': acik_ariza_sayisi,
            'aktif_duyuru_sayisi': aktif_duyuru_sayisi,
            'icerideki_ziyaretci_sayisi': icerideki_ziyaretci_sayisi,
            'son_arizalar': son_arizalar,
            'son_duyurular': son_duyurular,
            'aktif_ziyaretciler': aktif_ziyaretciler,
            'analitik': analitik,
        },
    )


def _kullanici_daire_context(request, daire_form=None, kullanici_form=None):
    """Kullanıcı & Daire yönetimi sayfası için ortak bağlam verisi."""
    rol_filtre = request.GET.get('rol', '').strip()
    blok_filtre = request.GET.get('blok', '').strip()

    daireler = (
        Daire.objects.select_related('sakin')
        .prefetch_related('sakin__plakalar')
        .order_by('blok', 'daire_no')
    )
    if blok_filtre:
        daireler = daireler.filter(blok=blok_filtre)

    kullanicilar = CustomUser.objects.prefetch_related('daireler', 'plakalar').all()
    if rol_filtre:
        kullanicilar = kullanicilar.filter(role=rol_filtre)

    sakinler = list(
        CustomUser.objects.filter(role=CustomUser.Role.SAKIN, is_active=True)
        .prefetch_related('daireler', 'plakalar')
        .order_by('first_name', 'last_name', 'username')
    )
    tum_sakinler = list(
        CustomUser.objects.filter(role=CustomUser.Role.SAKIN)
        .prefetch_related('daireler', 'plakalar')
        .order_by('first_name', 'last_name', 'username')
    )

    sakin_plakalari_data = {}
    for sakin in tum_sakinler:
        sakin_plakalari_data[str(sakin.id)] = _serialize_sakin_plakalari_yonetici(sakin)

    bloklar = list(
        Daire.objects.values_list('blok', flat=True).distinct().order_by('blok')
    )
    toplam_daire_sayisi = Daire.objects.count()

    return {
        'daireler': daireler,
        'kullanicilar': kullanicilar,
        'sakinler': sakinler,
        'sakin_plakalari_data': sakin_plakalari_data,
        'daire_form': daire_form or DaireForm(),
        'kullanici_form': kullanici_form or KullaniciOlusturForm(),
        'rol_filtre': rol_filtre,
        'blok_filtre': blok_filtre,
        'bloklar': bloklar,
        'toplam_daire_sayisi': toplam_daire_sayisi,
        'roller': CustomUser.Role.choices,
    }


@role_required(CustomUser.Role.YONETICI)
def kullanici_daire_list(request):
    """Daire ve kullanıcı yönetim ekranı."""
    return render(
        request,
        'yonetici/kullanici_daire.html',
        _kullanici_daire_context(request),
    )


@role_required(CustomUser.Role.YONETICI)
@require_POST
def daire_ekle(request):
    """Yeni daire oluşturur; doğrulama hatasında girilen değerleri korur."""
    form = DaireForm(request.POST)
    if form.is_valid():
        daire = form.save()
        messages.success(request, f'{daire} başarıyla eklendi.')
        return redirect('yonetici:kullanici_daire_list')

    for hata in form.errors.values():
        messages.error(request, hata.as_text().lstrip('* '))
    return render(
        request,
        'yonetici/kullanici_daire.html',
        _kullanici_daire_context(request, daire_form=form),
    )


@role_required(CustomUser.Role.YONETICI)
@require_POST
def daire_sakin_ata(request, pk):
    """Mevcut daireye site sakini atar veya atamayı kaldırır."""
    daire = get_object_or_404(Daire, pk=pk)
    sakin_id = request.POST.get('sakin_id', '').strip()
    if not sakin_id:
        daire.sakin = None
        daire.save(update_fields=['sakin'])
        messages.info(request, f'{daire} için sakin ataması kaldırıldı.')
    else:
        sakin = get_object_or_404(
            CustomUser, pk=sakin_id, role=CustomUser.Role.SAKIN
        )
        daire.sakin = sakin
        daire.save(update_fields=['sakin'])
        messages.success(request, f'{daire} dairesine {sakin.ad_soyad} atandı.')

    sorgu = request.POST.get('next_query', '').strip()
    url = reverse('yonetici:kullanici_daire_list')
    if sorgu:
        return redirect(f'{url}?{sorgu}')
    return redirect(url)


@role_required(CustomUser.Role.YONETICI)
@require_POST
def kullanici_ekle(request):
    """Yeni kullanıcı kaydı oluşturur; doğrulama hatasında girilen bilgileri korur."""
    form = KullaniciOlusturForm(request.POST)
    if form.is_valid():
        yeni_kullanici = form.save()
        messages.success(
            request,
            f'{yeni_kullanici.ad_soyad} ({yeni_kullanici.get_role_display()}) sisteme eklendi.',
        )
        return redirect('yonetici:kullanici_daire_list')

    messages.error(
        request,
        'Kullanıcı oluşturulamadı. Lütfen kırmızı ile işaretlenen alanları kontrol edin.',
    )
    return render(
        request,
        'yonetici/kullanici_daire.html',
        _kullanici_daire_context(request, kullanici_form=form),
    )


@role_required(CustomUser.Role.YONETICI)
@require_POST
def kullanici_sil(request, pk):
    """Yöneticinin site sakini kaydını güvenle silip bağlı daireyi boşaltması."""
    hedef = get_object_or_404(CustomUser, pk=pk)

    if hedef.pk == request.user.pk:
        messages.error(request, 'Kendi hesabınızı silemezsiniz.')
    elif hedef.role == CustomUser.Role.YONETICI or hedef.is_superuser or hedef.is_staff:
        messages.error(request, 'Yönetici rolündeki hesaplar silinemez.')
    elif hedef.role != CustomUser.Role.SAKIN:
        messages.error(request, 'Bu işlem yalnızca site sakini hesapları için geçerlidir.')
    else:
        ad_soyad = hedef.ad_soyad
        with transaction.atomic():
            Daire.objects.filter(sakin=hedef).update(sakin=None)
            SakinPlaka.objects.filter(sakin=hedef).delete()
            hedef.delete()
        messages.success(
            request,
            f'"{ad_soyad}" site sakini silindi, bağlı plakalar temizlendi ve daire boş duruma getirildi.',
        )

    sorgu = request.POST.get('next_query', '').strip()
    url = reverse('yonetici:kullanici_daire_list')
    if sorgu:
        return redirect(f'{url}?{sorgu}')
    return redirect(url)


def _is_ajax(request):
    return (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or 'application/json' in (request.headers.get('Accept') or '')
    )


def _serialize_sakin_plakalari_yonetici(sakin):
    ilk_daire = sakin.daireler.order_by('blok', 'daire_no').first()
    plakalar = list(sakin.plakalar.all().order_by('id'))
    return {
        'sakin_id': sakin.id,
        'ad_soyad': sakin.ad_soyad,
        'daire': str(ilk_daire) if ilk_daire else 'Daire atanmamış',
        'ekle_url': reverse('yonetici:sakin_plaka_ekle'),
        'fetch_url': reverse('yonetici:sakin_plakalari_json', args=[sakin.pk]),
        'plakalar': [
            {
                'id': sp.id,
                'plaka': sp.plaka,
                'arac_bilgisi': sp.arac_bilgisi,
                'update_url': reverse('yonetici:sakin_plaka_guncelle', args=[sp.pk]),
                'delete_url': reverse('yonetici:sakin_plaka_sil', args=[sp.pk]),
            }
            for sp in plakalar
        ],
    }


@role_required(CustomUser.Role.YONETICI)
def sakin_plakalari_json(request, sakin_id):
    """Belirli bir site sakininin güncel tüm plakalarını JSON döndürür."""
    sakin = get_object_or_404(
        CustomUser.objects.prefetch_related('daireler', 'plakalar'),
        pk=sakin_id,
        role=CustomUser.Role.SAKIN,
    )
    return JsonResponse(_serialize_sakin_plakalari_yonetici(sakin))


@role_required(CustomUser.Role.YONETICI)
@require_POST
def sakin_plaka_ekle(request):
    """Yöneticinin site sakinine yeni araç plakası eklemesi."""
    sakin_id = request.POST.get('sakin_id', '').strip()
    plaka = (request.POST.get('plaka') or '').strip().upper()
    arac_bilgisi = (request.POST.get('arac_bilgisi') or '').strip()

    sakin = get_object_or_404(
        CustomUser, pk=sakin_id, role=CustomUser.Role.SAKIN
    )
    hata = None
    mesaj = None
    if not plaka:
        hata = 'Plaka bilgisi zorunludur.'
    elif SakinPlaka.objects.filter(plaka=plaka).exists():
        hata = f'{plaka} plakası sistemde zaten kayıtlı.'
    else:
        sp = SakinPlaka.objects.create(
            sakin=sakin,
            plaka=plaka,
            arac_bilgisi=arac_bilgisi,
            kaydeden_guvenlik=request.user,
        )
        mesaj = f'#{sp.id} {sp.plaka} plakası {sakin.ad_soyad} adına eklendi.'

    if _is_ajax(request):
        if hata:
            return JsonResponse({'ok': False, 'error': hata}, status=400)
        return JsonResponse(
            {
                'ok': True,
                'message': mesaj,
                'data': _serialize_sakin_plakalari_yonetici(sakin),
            }
        )

    if hata:
        messages.error(request, hata)
    else:
        messages.success(request, mesaj)

    sorgu = request.POST.get('next_query', '').strip()
    url = reverse('yonetici:kullanici_daire_list')
    if sorgu:
        return redirect(f'{url}?{sorgu}')
    return redirect(url)


@role_required(CustomUser.Role.YONETICI)
@require_POST
def sakin_plaka_guncelle(request, pk):
    """Yöneticinin mevcut plaka kaydını güncellemesi."""
    sp = get_object_or_404(SakinPlaka.objects.select_related('sakin'), pk=pk)
    plaka = (request.POST.get('plaka') or '').strip().upper()
    arac_bilgisi = (request.POST.get('arac_bilgisi') or '').strip()

    hata = None
    mesaj = None
    if not plaka:
        hata = 'Plaka bilgisi boş bırakılamaz.'
    elif SakinPlaka.objects.filter(plaka=plaka).exclude(pk=sp.pk).exists():
        hata = f'{plaka} plakası başka bir kayıtta zaten tanımlı.'
    else:
        sp.plaka = plaka
        sp.arac_bilgisi = arac_bilgisi
        sp.save(update_fields=['plaka', 'arac_bilgisi'])
        mesaj = f'#{sp.id} plaka kaydı "{sp.plaka}" olarak güncellendi.'

    if _is_ajax(request):
        if hata:
            return JsonResponse({'ok': False, 'error': hata}, status=400)
        return JsonResponse(
            {
                'ok': True,
                'message': mesaj,
                'data': _serialize_sakin_plakalari_yonetici(sp.sakin),
            }
        )

    if hata:
        messages.error(request, hata)
    else:
        messages.success(request, mesaj)

    sorgu = request.POST.get('next_query', '').strip()
    url = reverse('yonetici:kullanici_daire_list')
    if sorgu:
        return redirect(f'{url}?{sorgu}')
    return redirect(url)


@role_required(CustomUser.Role.YONETICI)
@require_POST
def sakin_plaka_sil(request, pk):
    """Yöneticinin mevcut plaka kaydını silmesi."""
    sp = get_object_or_404(SakinPlaka.objects.select_related('sakin'), pk=pk)
    sakin = sp.sakin
    plaka_kodu = sp.plaka
    sp.delete()
    mesaj = f'{plaka_kodu} plaka kaydı silindi.'

    if _is_ajax(request):
        return JsonResponse(
            {
                'ok': True,
                'message': mesaj,
                'data': _serialize_sakin_plakalari_yonetici(sakin),
            }
        )

    messages.info(request, mesaj)

    sorgu = request.POST.get('next_query', '').strip()
    url = reverse('yonetici:kullanici_daire_list')
    if sorgu:
        return redirect(f'{url}?{sorgu}')
    return redirect(url)


@role_required(CustomUser.Role.YONETICI)
def aidat_list(request):
    """Aidat listeleme, filtreleme, toplu/tekli oluşturma ve durum güncelleme ekranı."""
    blok_filtre = request.GET.get('blok', '').strip()
    daire_filtre = request.GET.get('daire', '').strip()
    donem_filtre = request.GET.get('donem', '').strip()
    durum_filtre = request.GET.get('durum', '').strip()
    arama = request.GET.get('q', request.GET.get('search', '')).strip()

    aidatlar, filtre_ozeti = filter_aidat_queryset(request.GET)

    donemler = (
        Aidat.objects.values_list('donem', flat=True).distinct().order_by('-donem')
    )
    bloklar = list(
        Daire.objects.values_list('blok', flat=True).distinct().order_by('blok')
    )
    daireler = Daire.objects.select_related('sakin').order_by('blok', 'daire_no')
    if blok_filtre:
        filtre_daireleri = daireler.filter(blok=blok_filtre)
    else:
        filtre_daireleri = daireler

    toplam_tutar = aidatlar.aggregate(toplam=Sum('tutar'))['toplam'] or Decimal('0.00')
    odenen_qs = aidatlar.filter(odendi_mi=True)
    odenmemis_qs = aidatlar.filter(odendi_mi=False)
    odenen_tutar = odenen_qs.aggregate(toplam=Sum('tutar'))['toplam'] or Decimal('0.00')
    odenmemis_tutar = odenmemis_qs.aggregate(toplam=Sum('tutar'))['toplam'] or Decimal('0.00')
    odenen_sayisi = odenen_qs.count()
    odenmemis_sayisi = odenmemis_qs.count()

    return render(
        request,
        'yonetici/aidatlar.html',
        {
            'aidatlar': aidatlar,
            'daireler': filtre_daireleri,
            'bloklar': bloklar,
            'donemler': donemler,
            'blok_filtre': blok_filtre,
            'daire_filtre': daire_filtre,
            'donem_filtre': donem_filtre,
            'durum_filtre': durum_filtre,
            'arama': arama,
            'filtre_ozeti': filtre_ozeti,
            'toplam_tutar': toplam_tutar,
            'odenen_tutar': odenen_tutar,
            'odenmemis_tutar': odenmemis_tutar,
            'odenen_sayisi': odenen_sayisi,
            'odenmemis_sayisi': odenmemis_sayisi,
            'toplu_form': TopluAidatForm(),
            'tekli_form': TekliAidatForm(),
        },
    )


@role_required(CustomUser.Role.YONETICI)
def aidat_pdf(request):
    """Aktif filtrelere göre Aidat Durum Raporu PDF dosyası indirir."""
    return build_aidat_pdf_response(
        request.GET,
        olusturan_adi=request.user.ad_soyad,
    )


@role_required(CustomUser.Role.YONETICI)
@require_POST
def aidat_toplu_olustur(request):
    """Tüm dairelere (veya seçilen bloğa) dönem ve tutar için toplu aidat tanımlar."""
    form = TopluAidatForm(request.POST)
    if not form.is_valid():
        for hatalar in form.errors.values():
            for hata in hatalar:
                messages.error(request, hata)
        return redirect('yonetici:aidat_list')

    donem = form.cleaned_data['donem']
    tutar = form.cleaned_data['tutar']
    aciklama = form.cleaned_data.get('aciklama', '')
    secili_blok = request.POST.get('blok', '').strip()

    daire_qs = Daire.objects.order_by('blok', 'daire_no')
    if secili_blok:
        daire_qs = daire_qs.filter(blok=secili_blok)
    daireler = list(daire_qs)

    if not daireler:
        messages.warning(request, 'Sistemde kayıtlı daire bulunamadığı için aidat oluşturulamadı.')
        return redirect('yonetici:aidat_list')

    mevcut_daire_idler = set(
        Aidat.objects.filter(donem=donem, daire__in=daireler).values_list(
            'daire_id', flat=True
        )
    )
    olusturulacaklar = [
        Aidat(daire=daire, donem=donem, tutar=tutar, aciklama=aciklama)
        for daire in daireler
        if daire.id not in mevcut_daire_idler
    ]

    with transaction.atomic():
        Aidat.objects.bulk_create(olusturulacaklar)

    olusturulan_sayi = len(olusturulacaklar)
    atlanan_sayi = len(daireler) - olusturulan_sayi
    hedef_etiket = f'{secili_blok} içindeki ' if secili_blok else ''

    if olusturulan_sayi > 0 and atlanan_sayi > 0:
        messages.success(
            request,
            f'"{donem}" dönemi için {hedef_etiket}{olusturulan_sayi} daireye aidat oluşturuldu ({atlanan_sayi} dairede zaten kayıt olduğu için atlandı).',
        )
    elif olusturulan_sayi > 0:
        messages.success(
            request,
            f'"{donem}" dönemi için {hedef_etiket}tüm ({olusturulan_sayi}) daireye {tutar} ₺ aidat oluşturuldu.',
        )
    else:
        messages.warning(
            request,
            f'"{donem}" dönemi için seçili dairelerde zaten aidat kaydı mevcut.',
        )
    return redirect('yonetici:aidat_list')


@role_required(CustomUser.Role.YONETICI)
@require_POST
def aidat_tekli_ekle(request):
    """Tek bir daire için aidat kaydı ekler."""
    form = TekliAidatForm(request.POST)
    if form.is_valid():
        try:
            aidat = form.save()
            messages.success(
                request,
                f'{aidat.daire} için "{aidat.donem}" dönem aidatı ({aidat.tutar} ₺) eklendi.',
            )
        except IntegrityError:
            messages.error(request, 'Bu daire için seçilen döneme ait aidat zaten mevcut.')
    else:
        for hatalar in form.errors.values():
            for hata in hatalar:
                messages.error(request, hata)
    return redirect('yonetici:aidat_list')


@role_required(CustomUser.Role.YONETICI)
@require_POST
def aidat_durum_degistir(request, pk):
    """Aidat ödeme durumunu tek tıkla Ödendi / Ödenmedi olarak değiştirir."""
    aidat = get_object_or_404(Aidat, pk=pk)
    if aidat.odendi_mi:
        aidat.odendi_mi = False
        aidat.odeme_tarihi = None
        messages.info(request, f'{aidat.daire} - {aidat.donem} aidatı "Ödenmedi" olarak güncellendi.')
    else:
        aidat.odendi_mi = True
        aidat.odeme_tarihi = timezone.now()
        messages.success(request, f'{aidat.daire} - {aidat.donem} aidatı "Ödendi" olarak işaretlendi.')
    aidat.save(update_fields=['odendi_mi', 'odeme_tarihi'])

    sorgu = request.POST.get('next_query', '').strip()
    url = reverse('yonetici:aidat_list')
    if sorgu:
        return redirect(f'{url}?{sorgu}')
    return redirect(url)


@role_required(CustomUser.Role.YONETICI)
def ariza_list(request):
    """Ortak alan arıza kayıtlarını listeleme, filtreleme ve görevli atama ekranı."""
    durum_filtre = request.GET.get('durum', '').strip()
    kategori_filtre = request.GET.get('kategori', '').strip()

    arizalar = OrtakAlanArizasi.objects.select_related(
        'daire', 'bildiren_kullanici', 'atanan_gorevli'
    ).all()
    if durum_filtre:
        arizalar = arizalar.filter(durum=durum_filtre)
    if kategori_filtre:
        arizalar = arizalar.filter(kategori=kategori_filtre)

    gorevliler = CustomUser.objects.filter(
        role=CustomUser.Role.GOREVLI, is_active=True
    ).order_by('first_name', 'last_name', 'username')

    return render(
        request,
        'yonetici/arizalar.html',
        {
            'arizalar': arizalar,
            'gorevliler': gorevliler,
            'durum_filtre': durum_filtre,
            'kategori_filtre': kategori_filtre,
            'durumlar': OrtakAlanArizasi.Durum.choices,
            'kategoriler': OrtakAlanArizasi.Kategori.choices,
        },
    )


@role_required(CustomUser.Role.YONETICI)
@require_POST
def ariza_gorevli_ata(request, pk):
    """Seçilen ortak alan arızasına apartman görevlisi atar."""
    ariza = get_object_or_404(OrtakAlanArizasi, pk=pk)
    form = ArizaGorevliAtaForm(request.POST)
    if form.is_valid():
        gorevli = form.cleaned_data['atanan_gorevli']
        ariza.atanan_gorevli = gorevli
        ariza.save(update_fields=['atanan_gorevli', 'guncelleme_tarihi'])
        if gorevli:
            messages.success(
                request,
                f'"{ariza.get_kategori_display()}" arızası {gorevli.ad_soyad} görevlisine atandı.',
            )
        else:
            messages.info(request, 'Arızadaki görevli ataması kaldırıldı.')
    else:
        messages.error(request, 'Geçersiz görevli seçimi.')
    return redirect('yonetici:ariza_list')


@role_required(CustomUser.Role.YONETICI)
@require_POST
def ariza_cozum_notu_duzenle(request, pk):
    """Yöneticinin çözüldü durumundaki herhangi bir arızanın çözüm notunu güncellemesi."""
    ariza = get_object_or_404(OrtakAlanArizasi, pk=pk)
    if ariza.durum != OrtakAlanArizasi.Durum.COZULDU:
        messages.error(
            request,
            'Yalnızca çözüldü durumundaki arızaların çözüm notu düzenlenebilir.',
        )
    else:
        ariza.cozum_notu = request.POST.get('cozum_notu', '').strip()
        ariza.save(update_fields=['cozum_notu', 'guncelleme_tarihi'])
        messages.success(request, 'Çözüm notu güncellendi.')

    sorgu = request.POST.get('next_query', '').strip()
    url = reverse('yonetici:ariza_list')
    if sorgu:
        return redirect(f'{url}?{sorgu}')
    return redirect(url)


@role_required(CustomUser.Role.YONETICI)
@require_POST
def ariza_sil(request, pk):
    """Yöneticinin yalnızca çözüldü durumundaki ortak alan arıza kaydını silmesi."""
    ariza = get_object_or_404(OrtakAlanArizasi, pk=pk)
    if ariza.durum != OrtakAlanArizasi.Durum.COZULDU:
        messages.error(
            request,
            'Yalnızca çözüldü durumundaki ortak alan arızaları silinebilir.',
        )
    else:
        kategori_ad = ariza.get_kategori_display()
        ariza.delete()
        messages.success(request, f'"{kategori_ad}" çözülmüş arıza kaydı silindi.')

    sorgu = request.POST.get('next_query', '').strip()
    url = reverse('yonetici:ariza_list')
    if sorgu:
        return redirect(f'{url}?{sorgu}')
    return redirect(url)


@role_required(CustomUser.Role.YONETICI)
def duyuru_list(request):
    """Duyuru ekleme ve listeleme ekranı."""
    if request.method == 'POST':
        form = DuyuruForm(request.POST)
        if form.is_valid():
            duyuru = form.save(commit=False)
            duyuru.olusturan = request.user
            duyuru.yayin_tarihi = timezone.now()
            duyuru.save()
            messages.success(request, f'"{duyuru.baslik}" duyurusu yayınlandı.')
            return redirect('yonetici:duyuru_list')
    else:
        form = DuyuruForm()

    duyurular = list(Duyuru.objects.select_related('olusturan').order_by('-yayin_tarihi'))
    aktif_sayisi = sum(1 for d in duyurular if d.aktif_mi)
    pasif_sayisi = len(duyurular) - aktif_sayisi
    return render(
        request,
        'yonetici/duyurular.html',
        {
            'form': form,
            'duyurular': duyurular,
            'aktif_sayisi': aktif_sayisi,
            'pasif_sayisi': pasif_sayisi,
        },
    )


@role_required(CustomUser.Role.YONETICI)
@require_POST
def duyuru_durum_degistir(request, pk):
    """Duyuruyu pasife alır veya güncel tarihle tekrar yayınlar."""
    duyuru = get_object_or_404(Duyuru, pk=pk)
    aksiyon = request.POST.get('aksiyon', '').strip()

    if aksiyon == 'pasife_al' or (not aksiyon and duyuru.aktif_mi):
        duyuru.aktif_mi = False
        duyuru.save(update_fields=['aktif_mi'])
        messages.info(request, f'"{duyuru.baslik}" duyurusu pasife alındı.')
    else:
        duyuru.aktif_mi = True
        duyuru.yayin_tarihi = timezone.now()
        duyuru.save(update_fields=['aktif_mi', 'yayin_tarihi'])
        messages.success(
            request,
            f'"{duyuru.baslik}" duyurusu güncel tarihle tekrar yayınlandı.',
        )
    return redirect('yonetici:duyuru_list')


@role_required(CustomUser.Role.YONETICI)
def duyuru_duzenle(request, pk):
    """Mevcut duyuruyu düzenler."""
    duyuru = get_object_or_404(Duyuru, pk=pk)
    if request.method == 'POST':
        form = DuyuruForm(request.POST, instance=duyuru)
        if form.is_valid():
            duyuru = form.save(commit=False)
            duyuru.yayin_tarihi = timezone.now()
            duyuru.save()
            messages.success(request, f'"{duyuru.baslik}" duyurusu güncellendi.')
            return redirect('yonetici:duyuru_list')
    else:
        form = DuyuruForm(instance=duyuru)

    return render(
        request,
        'yonetici/duyuru_duzenle.html',
        {
            'form': form,
            'duyuru': duyuru,
        },
    )


@role_required(CustomUser.Role.YONETICI)
@require_POST
def duyuru_sil(request, pk):
    """Seçilen duyuruyu siler."""
    duyuru = get_object_or_404(Duyuru, pk=pk)
    baslik = duyuru.baslik
    duyuru.delete()
    messages.info(request, f'"{baslik}" duyurusu silindi.')
    return redirect('yonetici:duyuru_list')


@role_required(CustomUser.Role.YONETICI)
def guvenlik_kayitlari(request):
    """Güvenlik tarafından kaydedilen ziyaretçi/araç giriş-çıkış kayıtları (salt okunur)."""
    arama = request.GET.get('q', '').strip()
    daire_filtre = request.GET.get('daire', '').strip()
    durum_filtre = request.GET.get('durum', '').strip()

    kayitlar = ZiyaretciKaydi.objects.select_related(
        'daire', 'kaydeden_guvenlik'
    ).all()

    if arama:
        q_filtre = (
            Q(plaka__icontains=arama)
            | Q(daire__blok__icontains=arama)
        )
        if arama.isdigit():
            q_filtre |= Q(daire__daire_no=int(arama))
        kayitlar = kayitlar.filter(q_filtre)
    if daire_filtre:
        kayitlar = kayitlar.filter(daire_id=daire_filtre)
    if durum_filtre == 'iceride':
        kayitlar = kayitlar.filter(cikis_saati__isnull=True)
    elif durum_filtre == 'cikis_yapti':
        kayitlar = kayitlar.filter(cikis_saati__isnull=False)

    kayit_list = list(kayitlar)
    plakalar_temiz = [k.plaka for k in kayit_list if k.plaka]
    kayitli_plaka_set = (
        set(SakinPlaka.objects.filter(plaka__in=plakalar_temiz).values_list('plaka', flat=True))
        if plakalar_temiz
        else set()
    )
    for k in kayit_list:
        k.kayitli_sakin_araci = k.giris_tipi == ZiyaretciKaydi.GirisTipi.ARAC and k.plaka in kayitli_plaka_set

    daireler = Daire.objects.all()
    iceride_sayisi = ZiyaretciKaydi.objects.filter(cikis_saati__isnull=True).count()

    return render(
        request,
        'yonetici/guvenlik_kayitlari.html',
        {
            'kayitlar': kayit_list,
            'daireler': daireler,
            'arama': arama,
            'daire_filtre': daire_filtre,
            'durum_filtre': durum_filtre,
            'iceride_sayisi': iceride_sayisi,
        },
    )
