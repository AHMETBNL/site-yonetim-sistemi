from decimal import Decimal, InvalidOperation

from django.db import IntegrityError, transaction
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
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
    ZiyaretciKaydiSerializer,
)
from api.utils import normalize_blok_filter
from yonetim.models import Aidat, Daire, Duyuru, OrtakAlanArizasi, ZiyaretciKaydi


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
                'aktif_duyuru_sayisi': Duyuru.objects.count(),
                'icerideki_ziyaretci_sayisi': ZiyaretciKaydi.objects.filter(
                    cikis_saati__isnull=True
                ).count(),
            },
            status=status.HTTP_200_OK,
        )


class YoneticiDaireListCreateAPIView(APIView):
    permission_classes = (IsAuthenticated, IsYonetici)

    def get(self, request):
        blok = normalize_blok_filter(request.query_params.get('blok', ''))
        daireler = Daire.objects.select_related('sakin').order_by('blok', 'daire_no')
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
        kullanicilar = CustomUser.objects.prefetch_related('daireler').filter(role__in=roller)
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


class YoneticiAidatListCreateAPIView(APIView):
    permission_classes = (IsAuthenticated, IsYonetici)

    def get(self, request):
        blok = normalize_blok_filter(request.query_params.get('blok', ''))
        donem = request.query_params.get('donem', '').strip()
        odendi_param = request.query_params.get('odendi_mi', '').strip().lower()

        aidatlar = Aidat.objects.select_related('daire', 'daire__sakin').order_by(
            '-olusturma_tarihi', 'daire__blok', 'daire__daire_no'
        )
        if blok:
            aidatlar = aidatlar.filter(daire__blok=blok)
        if donem:
            aidatlar = aidatlar.filter(donem=donem)
        if odendi_param in ('true', '1', 'evet'):
            aidatlar = aidatlar.filter(odendi_mi=True)
        elif odendi_param in ('false', '0', 'hayir'):
            aidatlar = aidatlar.filter(odendi_mi=False)

        return Response(AidatSerializer(aidatlar, many=True).data, status=status.HTTP_200_OK)

    def post(self, request):
        toplu_raw = request.data.get('toplu', False)
        toplu = str(toplu_raw).strip().lower() in ('true', '1', 'yes', 'evet')

        if toplu:
            donem = str(request.data.get('donem', '')).strip()
            tutar_raw = request.data.get('tutar')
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
                Aidat(daire=d, donem=donem, tutar=tutar)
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
                | Q(ad_soyad__icontains=search)
                | Q(daire__blok__icontains=search)
            )
            if search.isdigit():
                q_filtre |= Q(daire__daire_no=int(search))
            kayitlar = kayitlar.filter(q_filtre)

        return Response(
            ZiyaretciKaydiSerializer(kayitlar, many=True).data,
            status=status.HTTP_200_OK,
        )
