from decimal import Decimal

from django.contrib import messages
from django.db.models import Sum
from django.shortcuts import redirect, render

from accounts.decorators import role_required
from accounts.models import CustomUser
from yonetim.forms import ArizaBildirimForm
from yonetim.models import Aidat, Daire, Duyuru, OrtakAlanArizasi, SakinPlaka


@role_required(CustomUser.Role.SAKIN)
def dashboard(request):
    """Site sakini özet ana sayfası (yalnızca kendi dairesinin verileri)."""
    daireler = Daire.objects.filter(sakin=request.user)
    odenmemis_aidatlar = Aidat.objects.filter(
        daire__sakin=request.user, odendi_mi=False
    ).select_related('daire')
    odenmemis_sayisi = odenmemis_aidatlar.count()
    odenmemis_toplam = (
        odenmemis_aidatlar.aggregate(toplam=Sum('tutar'))['toplam'] or Decimal('0.00')
    )
    son_duyuru = (
        Duyuru.objects.filter(aktif_mi=True)
        .select_related('olusturan')
        .order_by('-yayin_tarihi')
        .first()
    )
    son_arizalar = OrtakAlanArizasi.objects.filter(
        bildiren_kullanici=request.user
    ).select_related('daire', 'atanan_gorevli')[:4]
    plakalar = SakinPlaka.objects.filter(sakin=request.user).order_by('id')

    return render(
        request,
        'sakin/dashboard.html',
        {
            'daireler': daireler,
            'odenmemis_sayisi': odenmemis_sayisi,
            'odenmemis_toplam': odenmemis_toplam,
            'odenmemis_aidatlar': odenmemis_aidatlar[:3],
            'son_duyuru': son_duyuru,
            'son_arizalar': son_arizalar,
            'plakalar': plakalar,
        },
    )


@role_required(CustomUser.Role.SAKIN)
def aidatlarim(request):
    """Site sakininin yalnızca kendi dairesine ait geçmiş ve güncel aidatları."""
    aidatlar = (
        Aidat.objects.filter(daire__sakin=request.user)
        .select_related('daire')
        .order_by('-olusturma_tarihi')
    )
    odenmemis_toplam = (
        aidatlar.filter(odendi_mi=False).aggregate(toplam=Sum('tutar'))['toplam']
        or Decimal('0.00')
    )
    odenen_toplam = (
        aidatlar.filter(odendi_mi=True).aggregate(toplam=Sum('tutar'))['toplam']
        or Decimal('0.00')
    )

    return render(
        request,
        'sakin/aidatlarim.html',
        {
            'aidatlar': aidatlar,
            'odenmemis_toplam': odenmemis_toplam,
            'odenen_toplam': odenen_toplam,
        },
    )


@role_required(CustomUser.Role.SAKIN)
def arizalar(request):
    """Ortak alan arıza bildirimi ve sakinin kendi bildirdiği arızaların listesi."""
    sakin_daireleri = Daire.objects.filter(sakin=request.user)
    daire_var = sakin_daireleri.exists()

    if request.method == 'POST':
        if not daire_var:
            messages.error(
                request,
                'Üzerinize tanımlı bir daire bulunmadığı için arıza kaydı oluşturamazsınız.',
            )
            return redirect('sakin:arizalar')

        form = ArizaBildirimForm(request.POST, user=request.user)
        if form.is_valid():
            ariza = form.save(commit=False)
            if ariza.daire.sakin_id != request.user.id:
                messages.error(request, 'Yalnızca kendi daireniz adına bildirim oluşturabilirsiniz.')
                return redirect('sakin:arizalar')
            ariza.bildiren_kullanici = request.user
            ariza.save()
            messages.success(
                request,
                'Ortak alan arıza bildiriminiz site yönetimine iletildi.',
            )
            return redirect('sakin:arizalar')
    else:
        form = ArizaBildirimForm(user=request.user)

    kendi_arizalari = OrtakAlanArizasi.objects.filter(
        bildiren_kullanici=request.user
    ).select_related('daire', 'atanan_gorevli')

    return render(
        request,
        'sakin/arizalar.html',
        {
            'form': form,
            'daire_var': daire_var,
            'arizalar': kendi_arizalari,
        },
    )


@role_required(CustomUser.Role.SAKIN)
def duyurular(request):
    """Yayınlanan aktif duyuruların güncel tarihe göre sıralı listesi."""
    duyuru_listesi = (
        Duyuru.objects.filter(aktif_mi=True)
        .select_related('olusturan')
        .order_by('-yayin_tarihi')
    )
    return render(
        request,
        'sakin/duyurular.html',
        {
            'duyurular': duyuru_listesi,
        },
    )
