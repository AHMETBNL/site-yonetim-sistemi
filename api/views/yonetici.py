from decimal import Decimal, InvalidOperation

from django.db import IntegrityError, transaction
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import BaseRenderer, JSONRenderer
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import CustomUser
from api.permissions import IsYonetici
from api.serializers import (
    AidatSerializer,
    DaireSerializer,
    DuyuruSerializer,
    KullaniciOlusturSerializer,
    OrtakAlanArizasiSerializer,
    SakinPlakaSerializer,
    ZiyaretciKaydiSerializer,
)
from api.utils import normalize_blok_filter
from yonetim.analytics import get_yonetici_analytics
from yonetim.models import Aidat, Daire, Duyuru, OrtakAlanArizasi, SakinPlaka, ZiyaretciKaydi
from yonetim.pdf_utils import build_aidat_pdf_response, filter_aidat_queryset


class BinaryPdfRenderer(BaseRenderer):
    media_type = 'application/pdf'
    format = 'pdf'
    charset = None
    render_style = 'binary'

    def render(self, data, accepted_media_type=None, renderer_context=None):
        return data


class YoneticiDashboardAPIView(APIView):
    permission_classes = (IsAuthenticated, IsYonetici)

    def get(self, request):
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

        return Response(
            {
                'toplam_aidat_sayisi': toplam_aidat_sayisi,
                'odenen_aidat_sayisi': odenen_aidat_sayisi,
                'odenmeyen_aidat_sayisi': odenmeyen_aidat_sayisi,
                'odenmeyen_tutar': str(odenmeyen_tutar),
                'tahsilat_orani': tahsilat_orani,
                'acik_ariza_sayisi': OrtakAlanArizasi.objects.exclude(
                    durum=OrtakAlanArizasi.Durum.COZULDU
                ).count(),
                'aktif_duyuru_sayisi': Duyuru.objects.filter(aktif_mi=True).count(),
                'icerideki_ziyaretci_sayisi': ZiyaretciKaydi.objects.filter(
                    cikis_saati__isnull=True
                ).count(),
                'analitik': get_yonetici_analytics(),
            },
            status=status.HTTP_200_OK,
        )


class YoneticiDaireListCreateAPIView(APIView):
    permission_classes = (IsAuthenticated, IsYonetici)

    def get(self, request):
        blok = normalize_blok_filter(request.query_params.get('blok', ''))
        daireler = (
            Daire.objects.select_related('sakin')
            .prefetch_related('sakin__plakalar')
            .order_by('blok', 'daire_no')
        )
        if blok:
            daireler = daireler.filter(blok=blok)
        return Response(DaireSerializer(daireler, many=True).data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = DaireSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        daire = serializer.save()
        return Response(DaireSerializer(daire).data, status=status.HTTP_201_CREATED)


class YoneticiKullaniciListCreateAPIView(APIView):
    permission_classes = (IsAuthenticated, IsYonetici)

    def get(self, request):
        rol = request.query_params.get('rol', '').strip()
        roller = (
            CustomUser.Role.SAKIN,
            CustomUser.Role.GOREVLI,
            CustomUser.Role.GUVENLIK,
        )
        kullanicilar = CustomUser.objects.prefetch_related('daireler', 'plakalar').filter(
            role__in=roller
        )
        if rol:
            kullanicilar = kullanicilar.filter(role=rol)
        return Response(
            KullaniciOlusturSerializer(kullanicilar, many=True).data,
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = KullaniciOlusturSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            KullaniciOlusturSerializer(user).data,
            status=status.HTTP_201_CREATED,
        )


class YoneticiKullaniciDeleteAPIView(APIView):
    permission_classes = (IsAuthenticated, IsYonetici)

    def delete(self, request, pk):
        hedef = get_object_or_404(CustomUser, pk=pk)
        if hedef.pk == request.user.pk:
            return Response(
                {'detail': 'Kendi hesabınızı silemezsiniz.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if hedef.role == CustomUser.Role.YONETICI or hedef.is_superuser or hedef.is_staff:
            return Response(
                {'detail': 'Yönetici rolündeki hesaplar silinemez.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        if hedef.role != CustomUser.Role.SAKIN:
            return Response(
                {'detail': 'Bu işlem yalnızca site sakini hesapları için kullanılabilir.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            Daire.objects.filter(sakin=hedef).update(sakin=None)
            SakinPlaka.objects.filter(sakin=hedef).delete()
            hedef.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)


class YoneticiAidatListCreateAPIView(APIView):
    permission_classes = (IsAuthenticated, IsYonetici)

    def get(self, request):
        aidatlar, _ = filter_aidat_queryset(request.query_params)
        return Response(AidatSerializer(aidatlar, many=True).data, status=status.HTTP_200_OK)

    def post(self, request):
        toplu_raw = request.data.get('toplu', False)
        toplu = str(toplu_raw).strip().lower() in ('true', '1', 'yes', 'evet')

        if toplu:
            donem = str(request.data.get('donem', '')).strip()
            tutar_raw = request.data.get('tutar')
            aciklama = str(request.data.get('aciklama', '') or '').strip()[:255]
            blok = normalize_blok_filter(str(request.data.get('blok', '')))

            if not donem:
                return Response(
                    {'donem': ['Dönem alanı zorunludur.']},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            try:
                tutar = Decimal(str(tutar_raw))
            except (InvalidOperation, TypeError):
                return Response(
                    {'tutar': ['Geçerli bir tutar girin.']},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if tutar <= Decimal('0'):
                return Response(
                    {'tutar': ['Tutar 0 dan büyük olmalıdır.']},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            daire_qs = Daire.objects.order_by('blok', 'daire_no')
            if blok:
                daire_qs = daire_qs.filter(blok=blok)
            daireler = list(daire_qs)

            if not daireler:
                return Response(
                    {'detail': 'Seçilen kriterlere uygun daire bulunamadı.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            mevcut_idler = set(
                Aidat.objects.filter(donem=donem, daire__in=daireler).values_list(
                    'daire_id', flat=True
                )
            )
            yeni_aidatlar = [
                Aidat(daire=d, donem=donem, tutar=tutar, aciklama=aciklama)
                for d in daireler
                if d.id not in mevcut_idler
            ]
            with transaction.atomic():
                Aidat.objects.bulk_create(yeni_aidatlar)

            return Response(
                {
                    'detail': f'"{donem}" dönemi için {len(yeni_aidatlar)} daireye aidat oluşturuldu.',
                    'olusturulan_sayisi': len(yeni_aidatlar),
                    'atlanan_sayisi': len(daireler) - len(yeni_aidatlar),
                },
                status=status.HTTP_201_CREATED,
            )

        serializer = AidatSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            aidat = serializer.save()
        except IntegrityError:
            return Response(
                {'detail': 'Bu daire için seçilen döneme ait aidat zaten mevcut.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(AidatSerializer(aidat).data, status=status.HTTP_201_CREATED)


class YoneticiAidatOdemeDurumuAPIView(APIView):
    permission_classes = (IsAuthenticated, IsYonetici)

    def patch(self, request, pk):
        aidat = get_object_or_404(Aidat.objects.select_related('daire', 'daire__sakin'), pk=pk)
        if aidat.odendi_mi:
            aidat.odendi_mi = False
            aidat.odeme_tarihi = None
        else:
            aidat.odendi_mi = True
            aidat.odeme_tarihi = timezone.now()
        aidat.save(update_fields=['odendi_mi', 'odeme_tarihi'])
        return Response(AidatSerializer(aidat).data, status=status.HTTP_200_OK)


class YoneticiAidatPdfAPIView(APIView):
    permission_classes = (IsAuthenticated, IsYonetici)
    renderer_classes = (BinaryPdfRenderer, JSONRenderer)

    def get(self, request):
        return build_aidat_pdf_response(
            request.query_params,
            olusturan_adi=request.user.ad_soyad,
        )


class YoneticiArizaListAPIView(APIView):
    permission_classes = (IsAuthenticated, IsYonetici)

    def get(self, request):
        durum = request.query_params.get('durum', '').strip()
        arizalar = OrtakAlanArizasi.objects.select_related(
            'daire', 'bildiren_kullanici', 'atanan_gorevli'
        ).order_by('-olusturma_tarihi')
        if durum:
            arizalar = arizalar.filter(durum=durum)
        return Response(
            OrtakAlanArizasiSerializer(arizalar, many=True).data,
            status=status.HTTP_200_OK,
        )


class YoneticiArizaAtaAPIView(APIView):
    permission_classes = (IsAuthenticated, IsYonetici)

    def patch(self, request, pk):
        ariza = get_object_or_404(OrtakAlanArizasi, pk=pk)
        gorevli_id = request.data.get('atanan_gorevli')
        if gorevli_id in (None, ''):
            ariza.atanan_gorevli = None
        else:
            gorevli = get_object_or_404(
                CustomUser,
                pk=gorevli_id,
                role=CustomUser.Role.GOREVLI,
                is_active=True,
            )
            ariza.atanan_gorevli = gorevli
        ariza.save(update_fields=['atanan_gorevli', 'guncelleme_tarihi'])
        return Response(
            OrtakAlanArizasiSerializer(ariza).data,
            status=status.HTTP_200_OK,
        )


class YoneticiArizaNotDuzenleAPIView(APIView):
    permission_classes = (IsAuthenticated, IsYonetici)

    def patch(self, request, pk):
        ariza = get_object_or_404(OrtakAlanArizasi, pk=pk)
        if ariza.durum != OrtakAlanArizasi.Durum.COZULDU:
            return Response(
                {'detail': 'Yalnızca çözüldü durumundaki arızaların çözüm notu düzenlenebilir.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        ariza.cozum_notu = str(request.data.get('cozum_notu', '')).strip()
        ariza.save(update_fields=['cozum_notu', 'guncelleme_tarihi'])
        return Response(
            {
                'detail': 'Çözüm notu güncellendi.',
                'ariza': OrtakAlanArizasiSerializer(ariza).data,
            },
            status=status.HTTP_200_OK,
        )


class YoneticiArizaDeleteAPIView(APIView):
    permission_classes = (IsAuthenticated, IsYonetici)

    def delete(self, request, pk):
        ariza = get_object_or_404(OrtakAlanArizasi, pk=pk)
        if ariza.durum != OrtakAlanArizasi.Durum.COZULDU:
            return Response(
                {'detail': 'Yalnızca çözüldü durumundaki ortak alan arızaları silinebilir.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        ariza.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class YoneticiDuyuruListCreateAPIView(APIView):
    permission_classes = (IsAuthenticated, IsYonetici)

    def get(self, request):
        duyurular = Duyuru.objects.select_related('olusturan').order_by('-yayin_tarihi')
        return Response(
            DuyuruSerializer(duyurular, many=True).data,
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = DuyuruSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        duyuru = serializer.save(olusturan=request.user)
        return Response(DuyuruSerializer(duyuru).data, status=status.HTTP_201_CREATED)


class YoneticiDuyuruDetailAPIView(APIView):
    permission_classes = (IsAuthenticated, IsYonetici)

    def get(self, request, pk):
        duyuru = get_object_or_404(Duyuru, pk=pk)
        return Response(DuyuruSerializer(duyuru).data, status=status.HTTP_200_OK)

    def put(self, request, pk):
        duyuru = get_object_or_404(Duyuru, pk=pk)
        serializer = DuyuruSerializer(duyuru, data=request.data)
        serializer.is_valid(raise_exception=True)
        duyuru = serializer.save()
        return Response(DuyuruSerializer(duyuru).data, status=status.HTTP_200_OK)

    def patch(self, request, pk):
        duyuru = get_object_or_404(Duyuru, pk=pk)
        serializer = DuyuruSerializer(duyuru, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        duyuru = serializer.save()
        return Response(DuyuruSerializer(duyuru).data, status=status.HTTP_200_OK)

    def delete(self, request, pk):
        duyuru = get_object_or_404(Duyuru, pk=pk)
        duyuru.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class YoneticiDuyuruDurumAPIView(APIView):
    permission_classes = (IsAuthenticated, IsYonetici)

    def patch(self, request, pk):
        duyuru = get_object_or_404(Duyuru, pk=pk)
        aksiyon = str(request.data.get('aksiyon', '')).strip().lower()
        aktif_mi_raw = request.data.get('aktif_mi', None)

        if aksiyon == 'pasife_al':
            hedef_aktif = False
        elif aksiyon == 'tekrar_yayinla':
            hedef_aktif = True
        elif aktif_mi_raw is not None:
            if isinstance(aktif_mi_raw, bool):
                hedef_aktif = aktif_mi_raw
            else:
                hedef_aktif = str(aktif_mi_raw).strip().lower() in ('true', '1', 'evet')
        else:
            hedef_aktif = not duyuru.aktif_mi

        if hedef_aktif:
            duyuru.aktif_mi = True
            duyuru.yayin_tarihi = timezone.now()
            duyuru.save(update_fields=['aktif_mi', 'yayin_tarihi'])
        else:
            duyuru.aktif_mi = False
            duyuru.save(update_fields=['aktif_mi'])

        return Response(DuyuruSerializer(duyuru).data, status=status.HTTP_200_OK)


class YoneticiZiyaretciListAPIView(APIView):
    permission_classes = (IsAuthenticated, IsYonetici)

    def get(self, request):
        search = request.query_params.get('search', '').strip()
        aktif = request.query_params.get('aktif', '').strip().lower()

        kayitlar = ZiyaretciKaydi.objects.select_related(
            'daire', 'kaydeden_guvenlik'
        ).order_by('-giris_saati')

        if aktif in ('true', '1', 'evet'):
            kayitlar = kayitlar.filter(cikis_saati__isnull=True)
        elif aktif in ('false', '0', 'hayir'):
            kayitlar = kayitlar.filter(cikis_saati__isnull=False)

        if search:
            q_filtre = (
                Q(plaka__icontains=search)
                | Q(daire__blok__icontains=search)
            )
            if search.isdigit():
                q_filtre |= Q(daire__daire_no=int(search))
            kayitlar = kayitlar.filter(q_filtre)

        kayit_list = list(kayitlar)
        plaka_temiz = [k.plaka for k in kayit_list if k.plaka]
        plaka_map = (
            {
                sp.plaka: sp
                for sp in SakinPlaka.objects.select_related('sakin')
                .prefetch_related('sakin__daireler')
                .filter(plaka__in=plaka_temiz)
            }
            if plaka_temiz
            else {}
        )

        return Response(
            ZiyaretciKaydiSerializer(
                kayit_list, many=True, context={'plaka_map': plaka_map}
            ).data,
            status=status.HTTP_200_OK,
        )


class YoneticiPlakaListCreateAPIView(APIView):
    permission_classes = (IsAuthenticated, IsYonetici)

    def get(self, request):
        search = request.query_params.get('search', '').strip()
        sakin_id = request.query_params.get('sakin', '').strip()
        plakalar = (
            SakinPlaka.objects.select_related('sakin', 'kaydeden_guvenlik')
            .prefetch_related('sakin__daireler')
            .order_by('-id')
        )
        if sakin_id.isdigit():
            plakalar = plakalar.filter(sakin_id=int(sakin_id))
        if search:
            q_filtre = (
                Q(plaka__icontains=search)
                | Q(arac_bilgisi__icontains=search)
                | Q(sakin__first_name__icontains=search)
                | Q(sakin__last_name__icontains=search)
                | Q(sakin__username__icontains=search)
                | Q(sakin__daireler__blok__icontains=search)
            )
            if search.isdigit():
                q_filtre |= Q(sakin__daireler__daire_no=int(search))
            plakalar = plakalar.filter(q_filtre).distinct()

        return Response(
            SakinPlakaSerializer(plakalar, many=True).data,
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = SakinPlakaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        sp = serializer.save(kaydeden_guvenlik=request.user)
        return Response(
            SakinPlakaSerializer(sp).data,
            status=status.HTTP_201_CREATED,
        )


class YoneticiPlakaDeleteAPIView(APIView):
    permission_classes = (IsAuthenticated, IsYonetici)

    def get(self, request, pk):
        sp = get_object_or_404(
            SakinPlaka.objects.select_related('sakin', 'kaydeden_guvenlik').prefetch_related(
                'sakin__daireler'
            ),
            pk=pk,
        )
        return Response(SakinPlakaSerializer(sp).data, status=status.HTTP_200_OK)

    def put(self, request, pk):
        sp = get_object_or_404(SakinPlaka, pk=pk)
        serializer = SakinPlakaSerializer(sp, data=request.data)
        serializer.is_valid(raise_exception=True)
        sp = serializer.save()
        return Response(SakinPlakaSerializer(sp).data, status=status.HTTP_200_OK)

    def patch(self, request, pk):
        sp = get_object_or_404(SakinPlaka, pk=pk)
        serializer = SakinPlakaSerializer(sp, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        sp = serializer.save()
        return Response(SakinPlakaSerializer(sp).data, status=status.HTTP_200_OK)

    def delete(self, request, pk):
        sp = get_object_or_404(SakinPlaka, pk=pk)
        sp.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
