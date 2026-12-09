from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import CustomUser
from yonetim.forms import ZiyaretciKaydiForm
from yonetim.models import OrtakAlanArizasi, ZiyaretciKaydi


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
    arama = request.GET.get('q', '').strip()
    aktif_ziyaretciler = ZiyaretciKaydi.objects.select_related('daire').filter(
        cikis_saati__isnull=True
    )
    if arama:
        q_filtre = (
            Q(plaka__icontains=arama)
            | Q(ad_soyad__icontains=arama)
            | Q(daire__blok__icontains=arama)
        )
        if arama.isdigit():
            q_filtre |= Q(daire__daire_no=int(arama))
        aktif_ziyaretciler = aktif_ziyaretciler.filter(q_filtre)

    son_cikislar = ZiyaretciKaydi.objects.select_related('daire').filter(
        cikis_saati__isnull=False
    ).order_by('-cikis_saati')[:8]

    return render(
        request,
        'personel/guvenlik_panel.html',
        {
            'form': ZiyaretciKaydiForm(),
            'aktif_ziyaretciler': aktif_ziyaretciler,
            'son_cikislar': son_cikislar,
            'arama': arama,
            'aktif_sayisi': ZiyaretciKaydi.objects.filter(cikis_saati__isnull=True).count(),
        },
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
    form = ZiyaretciKaydiForm(request.POST)
    if form.is_valid():
        kayit = form.save(commit=False)
        kayit.kaydeden_guvenlik = request.user
        kayit.save()
        messages.success(
            request,
            f'{kayit.ad_soyad} için {kayit.get_giris_tipi_display().lower()} giriş kaydı oluşturuldu.',
        )
        return redirect('personel:panel')

    for hatalar in form.errors.values():
        for hata in hatalar:
            messages.error(request, hata)

    aktif_ziyaretciler = ZiyaretciKaydi.objects.select_related('daire').filter(
        cikis_saati__isnull=True
    )
    son_cikislar = ZiyaretciKaydi.objects.select_related('daire').filter(
        cikis_saati__isnull=False
    ).order_by('-cikis_saati')[:8]

    return render(
        request,
        'personel/guvenlik_panel.html',
        {
            'form': form,
            'aktif_ziyaretciler': aktif_ziyaretciler,
            'son_cikislar': son_cikislar,
            'arama': '',
            'aktif_sayisi': aktif_ziyaretciler.count(),
        },
    )


@role_required(CustomUser.Role.GUVENLIK)
@require_POST
def ziyaretci_cikis(request, pk):
    """Tek tıkla ziyaretçi çıkış saatini işler."""
    kayit = get_object_or_404(ZiyaretciKaydi, pk=pk)
    if kayit.cikis_saati is None:
        kayit.cikis_saati = timezone.now()
        kayit.save(update_fields=['cikis_saati'])
        messages.success(request, f'{kayit.ad_soyad} için çıkış kaydı işlendi.')
    else:
        messages.info(request, f'{kayit.ad_soyad} daha önce çıkış yapmış.')
    return redirect('personel:panel')
