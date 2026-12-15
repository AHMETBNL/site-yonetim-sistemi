from decimal import Decimal

from django.db.models import Sum
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.permissions import IsSakin
from api.serializers import (
    AidatSerializer,
    DaireSimpleSerializer,
    DuyuruSerializer,
    OrtakAlanArizasiSerializer,
    SakinArizaOlusturSerializer,
    SakinPlakaSerializer,
    SakinPlakaSimpleSerializer,
)
from yonetim.models import Aidat, Daire, Duyuru, OrtakAlanArizasi, SakinPlaka


class SakinOzetAPIView(APIView):
    permission_classes = (IsAuthenticated, IsSakin)

    def get(self, request):
        daire = Daire.objects.filter(sakin=request.user).order_by('blok', 'daire_no').first()
        odenmemis_aidatlar = Aidat.objects.filter(
            daire__sakin=request.user, odendi_mi=False
        )
        odenmemis_toplam = (
            odenmemis_aidatlar.aggregate(toplam=Sum('tutar'))['toplam'] or Decimal('0.00')
        )
        acik_ariza_sayisi = (
            OrtakAlanArizasi.objects.filter(bildiren_kullanici=request.user)
            .exclude(durum=OrtakAlanArizasi.Durum.COZULDU)
            .count()
        )
        son_duyuru = (
            Duyuru.objects.filter(aktif_mi=True)
            .select_related('olusturan')
            .order_by('-yayin_tarihi')
            .first()
        )
        plakalar = SakinPlaka.objects.filter(sakin=request.user).order_by('id')

        return Response(
            {
                'daire': DaireSimpleSerializer(daire).data if daire else None,
                'odenmemis_aidat_sayisi': odenmemis_aidatlar.count(),
                'odenmemis_aidat_toplami': str(odenmemis_toplam),
                'acik_ariza_sayisi': acik_ariza_sayisi,
                'son_duyuru': DuyuruSerializer(son_duyuru).data if son_duyuru else None,
                'plakalar': SakinPlakaSimpleSerializer(plakalar, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class SakinAidatListAPIView(APIView):
    permission_classes = (IsAuthenticated, IsSakin)

    def get(self, request):
        aidatlar = (
            Aidat.objects.filter(daire__sakin=request.user)
            .select_related('daire', 'daire__sakin')
            .order_by('-olusturma_tarihi', 'daire__blok', 'daire__daire_no')
        )
        return Response(AidatSerializer(aidatlar, many=True).data, status=status.HTTP_200_OK)


class SakinArizaListCreateAPIView(APIView):
    permission_classes = (IsAuthenticated, IsSakin)

    def get(self, request):
        arizalar = (
            OrtakAlanArizasi.objects.filter(bildiren_kullanici=request.user)
            .select_related('daire', 'bildiren_kullanici', 'atanan_gorevli')
            .order_by('-olusturma_tarihi')
        )
        return Response(
            OrtakAlanArizasiSerializer(arizalar, many=True).data,
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = SakinArizaOlusturSerializer(
            data=request.data, context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        ariza = serializer.save(bildiren_kullanici=request.user)
        return Response(
            OrtakAlanArizasiSerializer(ariza).data,
            status=status.HTTP_201_CREATED,
        )


class SakinDuyuruListAPIView(APIView):
    permission_classes = (IsAuthenticated, IsSakin)

    def get(self, request):
        duyurular = (
            Duyuru.objects.filter(aktif_mi=True)
            .select_related('olusturan')
            .order_by('-yayin_tarihi')
        )
        return Response(DuyuruSerializer(duyurular, many=True).data, status=status.HTTP_200_OK)


class SakinPlakaListAPIView(APIView):
    permission_classes = (IsAuthenticated, IsSakin)

    def get(self, request):
        plakalar = (
            SakinPlaka.objects.filter(sakin=request.user)
            .select_related('sakin', 'kaydeden_guvenlik')
            .prefetch_related('sakin__daireler')
            .order_by('id')
        )
        return Response(
            SakinPlakaSerializer(plakalar, many=True).data,
            status=status.HTTP_200_OK,
        )
