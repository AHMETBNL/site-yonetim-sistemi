from django.contrib import messages
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import CustomUser
from yonetim.forms import SakinPlakaForm, ZiyaretciKaydiForm
from yonetim.models import Daire, OrtakAlanArizasi, SakinPlaka, ZiyaretciKaydi


def _is_ajax(request):
    return (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or 'application/json' in (request.headers.get('Accept') or '')
    )


def _serialize_sakin_plakalari_personel(sakin):
    ilk_daire = sakin.daireler.order_by('blok', 'daire_no').first()
    plakalar = list(sakin.plakalar.all().order_by('id'))
    return {
        'sakin_id': sakin.id,
        'ad_soyad': sakin.ad_soyad,
        'daire': str(ilk_daire) if ilk_daire else 'Daire atanmamış',
        'ekle_url': reverse('personel:sakin_plaka_ekle'),
        'fetch_url': reverse('personel:sakin_plakalari_json', args=[sakin.pk]),
        'plakalar': [
            {
                'id': sp.id,
                'plaka': sp.plaka,
                'arac_bilgisi': sp.arac_bilgisi,
                'update_url': reverse('personel:sakin_plaka_guncelle', args=[sp.pk]),
                'delete_url': reverse('personel:sakin_plaka_sil', args=[sp.pk]),
            }
            for sp in plakalar
        ],
    }


def _guvenlik_paneli_baglam(request, ziyaretci_form=None, plaka_form=None):
    arama = request.GET.get('q', '').strip()
    plaka_arama = request.GET.get('plaka_q', '').strip()

    aktif_ziyaretciler = list(
        ZiyaretciKaydi.objects.select_related('daire').filter(
            cikis_saati__isnull=True
        )
    )
    if arama:
        q_filtre = (
            Q(plaka__icontains=arama)
            | Q(daire__blok__icontains=arama)
        )
        if arama.isdigit():
            q_filtre |= Q(daire__daire_no=int(arama))
        aktif_ziyaretciler = list(
            ZiyaretciKaydi.objects.select_related('daire')
            .filter(cikis_saati__isnull=True)
            .filter(q_filtre)
        )

    son_cikislar = list(
        ZiyaretciKaydi.objects.select_related('daire')
        .filter(cikis_saati__isnull=False)
        .order_by('-cikis_saati')[:8]
    )

    tum_kayitli_plakalar = list(
        SakinPlaka.objects.select_related('sakin', 'kaydeden_guvenlik')
        .prefetch_related('sakin__daireler')
        .order_by('-id')
    )
    plaka_map = {sp.plaka: sp for sp in tum_kayitli_plakalar}

    for k in (*aktif_ziyaretciler, *son_cikislar):
        sp = plaka_map.get(k.plaka) if k.giris_tipi == ZiyaretciKaydi.GirisTipi.ARAC and k.plaka else None
        k.kayitli_sakin_araci = sp is not None
        k.sakin_plaka_obj = sp

    if plaka_arama:
        q_plaka = (
            Q(plaka__icontains=plaka_arama)
            | Q(arac_bilgisi__icontains=plaka_arama)
            | Q(sakin__first_name__icontains=plaka_arama)
            | Q(sakin__last_name__icontains=plaka_arama)
            | Q(sakin__username__icontains=plaka_arama)
            | Q(sakin__daireler__blok__icontains=plaka_arama)
        )
        if plaka_arama.isdigit():
            q_plaka |= Q(sakin__daireler__daire_no=int(plaka_arama))
        sakin_plakalar = (
            SakinPlaka.objects.select_related('sakin', 'kaydeden_guvenlik')
            .prefetch_related('sakin__daireler')
            .filter(q_plaka)
            .distinct()
            .order_by('-id')
        )
    else:
        sakin_plakalar = tum_kayitli_plakalar

    sakinli_daireler = (
        Daire.objects.select_related('sakin')
        .filter(sakin__isnull=False)
        .order_by('blok', 'daire_no')
    )

    kayitli_plakalar_data = {}
    sakin_plakalari_data = {}
    for sp in tum_kayitli_plakalar:
        ilk_daire = sp.sakin.daireler.order_by('blok', 'daire_no').first()
        daire_str = str(ilk_daire) if ilk_daire else 'Daire atanmamış'
        kayitli_plakalar_data[sp.plaka] = {
            'plaka_id': sp.id,
            'sakin_ad_soyad': sp.sakin.ad_soyad,
            'daire_id': ilk_daire.id if ilk_daire else None,
            'daire_baslik': daire_str,
            'arac_bilgisi': sp.arac_bilgisi,
        }
        sakin_key = str(sp.sakin_id)
        if sakin_key not in sakin_plakalari_data:
            sakin_plakalari_data[sakin_key] = {
                'sakin_id': sp.sakin_id,
                'ad_soyad': sp.sakin.ad_soyad,
                'daire': daire_str,
                'ekle_url': reverse('personel:sakin_plaka_ekle'),
                'fetch_url': reverse('personel:sakin_plakalari_json', args=[sp.sakin_id]),
                'plakalar': [],
            }
        sakin_plakalari_data[sakin_key]['plakalar'].append(
            {
                'id': sp.id,
                'plaka': sp.plaka,
                'arac_bilgisi': sp.arac_bilgisi,
                'update_url': reverse('personel:sakin_plaka_guncelle', args=[sp.pk]),
                'delete_url': reverse('personel:sakin_plaka_sil', args=[sp.pk]),
            }
        )

    return {
        'form': ziyaretci_form or ZiyaretciKaydiForm(),
        'plaka_form': plaka_form or SakinPlakaForm(),
        'aktif_ziyaretciler': aktif_ziyaretciler,
        'son_cikislar': son_cikislar,
        'arama': arama,
        'plaka_arama': plaka_arama,
        'sakin_plakalar': sakin_plakalar,
        'sakinli_daireler': sakinli_daireler,
        'kayitli_plakalar_data': kayitli_plakalar_data,
        'sakin_plakalari_data': sakin_plakalari_data,
        'aktif_sayisi': ZiyaretciKaydi.objects.filter(cikis_saati__isnull=True).count(),
    }


@role_required(CustomUser.Role.GOREVLI, CustomUser.Role.GUVENLIK)
def panel(request):
    """Personel rolüne göre Apartman Görevlisi veya Güvenlik ekranını sunar."""
    if request.user.role == CustomUser.Role.GOREVLI:
        durum_filtre = request.GET.get('durum', '').strip()
        tum_arizalar = OrtakAlanArizasi.objects.filter(
            atanan_gorevli=request.user
        ).select_related('daire', 'bildiren_kullanici')

        yeni_sayisi = tum_arizalar.filter(durum=OrtakAlanArizasi.Durum.YENI).count()
        islemde_sayisi = tum_arizalar.filter(durum=OrtakAlanArizasi.Durum.ISLEMDE).count()
        cozuldu_sayisi = tum_arizalar.filter(durum=OrtakAlanArizasi.Durum.COZULDU).count()

        arizalar = tum_arizalar
        if durum_filtre:
            arizalar = arizalar.filter(durum=durum_filtre)

        return render(
            request,
            'personel/gorevli_panel.html',
            {
                'arizalar': arizalar,
                'durum_filtre': durum_filtre,
                'yeni_sayisi': yeni_sayisi,
                'islemde_sayisi': islemde_sayisi,
                'cozuldu_sayisi': cozuldu_sayisi,
            },
        )

    # Güvenlik Personeli Ekranı
    return render(
        request,
        'personel/guvenlik_panel.html',
        _guvenlik_paneli_baglam(request),
    )


@role_required(CustomUser.Role.GOREVLI)
@require_POST
def ariza_durum_guncelle(request, pk):
    """Apartman görevlisinin kendisine atanan arızayı İşleme Al / Çözüldü olarak güncellemesi."""
    ariza = get_object_or_404(
        OrtakAlanArizasi,
        pk=pk,
        atanan_gorevli=request.user,
    )
    aksiyon = request.POST.get('aksiyon', '').strip()
    cozum_notu = request.POST.get('cozum_notu', '').strip()

    if aksiyon == OrtakAlanArizasi.Durum.ISLEMDE:
        ariza.durum = OrtakAlanArizasi.Durum.ISLEMDE
        ariza.save(update_fields=['durum', 'guncelleme_tarihi'])
        messages.info(
            request,
            f'"{ariza.get_kategori_display()}" arızası işleme alındı.',
        )
    elif aksiyon == OrtakAlanArizasi.Durum.COZULDU:
        ariza.durum = OrtakAlanArizasi.Durum.COZULDU
        if cozum_notu:
            ariza.cozum_notu = cozum_notu
        ariza.save(update_fields=['durum', 'cozum_notu', 'guncelleme_tarihi'])
        messages.success(
            request,
            f'"{ariza.get_kategori_display()}" arızası çözüldü olarak işaretlendi.',
        )
    else:
        messages.error(request, 'Geçersiz işlem isteği.')

    return redirect('personel:panel')


@role_required(CustomUser.Role.GOREVLI)
@require_POST
def ariza_cozum_notu_duzenle(request, pk):
    """Apartman görevlisinin kendisine atanan çözülmüş arızanın çözüm notunu düzenlemesi."""
    ariza = get_object_or_404(
        OrtakAlanArizasi,
        pk=pk,
        atanan_gorevli=request.user,
    )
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
    url = reverse('personel:panel')
    if sorgu:
        return redirect(f'{url}?{sorgu}')
    return redirect(url)


@role_required(CustomUser.Role.GUVENLIK)
@require_POST
def ziyaretci_ekle(request):
    """Güvenlik personelinin hızlı yaya/araçlı ziyaretçi girişi oluşturması."""
    post_data = request.POST.copy()
    giris_tipi = post_data.get('giris_tipi', '')
    plaka = (post_data.get('plaka') or '').strip().upper()
    if giris_tipi == ZiyaretciKaydi.GirisTipi.ARAC and plaka:
        sp = (
            SakinPlaka.objects.select_related('sakin')
            .prefetch_related('sakin__daireler')
            .filter(plaka=plaka)
            .first()
        )
        if sp is not None:
            if not post_data.get('daire'):
                ilk_daire = sp.sakin.daireler.order_by('blok', 'daire_no').first()
                if ilk_daire is not None:
                    post_data['daire'] = str(ilk_daire.id)
            if not (post_data.get('ad_soyad') or '').strip():
                post_data['ad_soyad'] = sp.sakin.ad_soyad

    form = ZiyaretciKaydiForm(post_data)
    if form.is_valid():
        kayit = form.save(commit=False)
        kayit.kaydeden_guvenlik = request.user
        kayit.save()
        messages.success(
            request,
            f'{kayit.daire} için {kayit.get_giris_tipi_display().lower()} ({kayit.get_ziyaret_nedeni_display()}) giriş kaydı oluşturuldu.',
        )
        return redirect('personel:panel')

    for hatalar in form.errors.values():
        for hata in hatalar:
            messages.error(request, hata)

    return render(
        request,
        'personel/guvenlik_panel.html',
        _guvenlik_paneli_baglam(request, ziyaretci_form=form),
    )


@role_required(CustomUser.Role.GUVENLIK)
def sakin_plakalari_json(request, sakin_id):
    """Belirli bir site sakininin güncel tüm plakalarını JSON döndürür."""
    sakin = get_object_or_404(
        CustomUser.objects.prefetch_related('daireler', 'plakalar'),
        pk=sakin_id,
        role=CustomUser.Role.SAKIN,
    )
    return JsonResponse(_serialize_sakin_plakalari_personel(sakin))


@role_required(CustomUser.Role.GUVENLIK)
@require_POST
def sakin_plaka_ekle(request):
    """Güvenlik personelinin site sakinine yeni araç plakası tanımlaması."""
    post_data = request.POST.copy()
    daire_id = (post_data.get('daire_id') or '').strip()
    sakin_id_param = (post_data.get('sakin_id') or '').strip()
    if sakin_id_param and not post_data.get('sakin'):
        post_data['sakin'] = sakin_id_param
    if daire_id and not post_data.get('sakin'):
        daire = Daire.objects.select_related('sakin').filter(pk=daire_id).first()
        if daire and daire.sakin_id:
            post_data['sakin'] = str(daire.sakin_id)

    form = SakinPlakaForm(post_data)
    if form.is_valid():
        sp = form.save(commit=False)
        sp.kaydeden_guvenlik = request.user
        sp.save()
        mesaj = f'#{sp.id} {sp.plaka} plakası {sp.sakin.ad_soyad} adına kaydedildi.'
        if _is_ajax(request):
            return JsonResponse(
                {
                    'ok': True,
                    'message': mesaj,
                    'data': _serialize_sakin_plakalari_personel(sp.sakin),
                }
            )
        messages.success(request, mesaj)
        return redirect('personel:panel')

    hata_list = [hata for hatalar in form.errors.values() for hata in hatalar]
    if _is_ajax(request):
        return JsonResponse(
            {'ok': False, 'error': hata_list[0] if hata_list else 'Geçersiz plaka bilgisi.'},
            status=400,
        )
    for hata in hata_list:
        messages.error(request, hata)

    return render(
        request,
        'personel/guvenlik_panel.html',
        _guvenlik_paneli_baglam(request, plaka_form=form),
    )


@role_required(CustomUser.Role.GUVENLIK)
@require_POST
def sakin_plaka_guncelle(request, pk):
    """Güvenlik personelinin kayıtlı plaka bilgisini güncellemesi."""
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
                'data': _serialize_sakin_plakalari_personel(sp.sakin),
            }
        )

    if hata:
        messages.error(request, hata)
    else:
        messages.success(request, mesaj)
    return redirect('personel:panel')


@role_required(CustomUser.Role.GUVENLIK)
@require_POST
def sakin_plaka_sil(request, pk):
    """Güvenlik personelinin kayıtlı plaka kaydını silmesi."""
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
                'data': _serialize_sakin_plakalari_personel(sakin),
            }
        )

    messages.info(request, mesaj)
    return redirect('personel:panel')


@role_required(CustomUser.Role.GUVENLIK)
@require_POST
def ziyaretci_cikis(request, pk):
    """Tek tıkla ziyaretçi çıkış saatini işler."""
    kayit = get_object_or_404(ZiyaretciKaydi, pk=pk)
    if kayit.cikis_saati is None:
        kayit.cikis_saati = timezone.now()
        kayit.save(update_fields=['cikis_saati'])
        messages.success(request, f'{kayit.daire} için çıkış kaydı işlendi.')
    else:
        messages.info(request, f'{kayit.daire} kaydı için çıkış zaten işlenmiş.')
    return redirect('personel:panel')
