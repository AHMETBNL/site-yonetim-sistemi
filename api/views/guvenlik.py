from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.permissions import IsGuvenlik
from api.serializers import (
    DaireSerializer,
    SakinPlakaSerializer,
    ZiyaretciKaydiSerializer,
)
from api.utils import normalize_blok_filter
from yonetim.models import Daire, SakinPlaka, ZiyaretciKaydi


def _build_plaka_map(plakalar):
    temiz = [p for p in plakalar if p]
    if not temiz:
        return {}
    return {
        sp.plaka: sp
        for sp in SakinPlaka.objects.select_related('sakin')
        .prefetch_related('sakin__daireler')
        .filter(plaka__in=temiz)
    }


class GuvenlikDaireListAPIView(APIView):
    permission_classes = (IsAuthenticated, IsGuvenlik)

    def get(self, request):
        blok = normalize_blok_filter(request.query_params.get('blok', ''))
        daireler = (
            Daire.objects.select_related('sakin')
            .prefetch_related('sakin__plakalar')
            .order_by('blok', 'daire_no')
        )
        if blok:
            daireler = daireler.filter(blok=blok)
        return Response(
            DaireSerializer(daireler, many=True).data,
            status=status.HTTP_200_OK,
        )


class GuvenlikZiyaretciListCreateAPIView(APIView):
    permission_classes = (IsAuthenticated, IsGuvenlik)

    def get(self, request):
        aktif = request.query_params.get('aktif', '').strip().lower()
        search = request.query_params.get('search', '').strip()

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
        plaka_map = _build_plaka_map([k.plaka for k in kayit_list])
        return Response(
            ZiyaretciKaydiSerializer(
                kayit_list, many=True, context={'plaka_map': plaka_map}
            ).data,
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = ZiyaretciKaydiSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        kayit = serializer.save(kaydeden_guvenlik=request.user)
        return Response(
            ZiyaretciKaydiSerializer(kayit).data,
            status=status.HTTP_201_CREATED,
        )


class GuvenlikZiyaretciCikisAPIView(APIView):
    permission_classes = (IsAuthenticated, IsGuvenlik)

    def patch(self, request, pk):
        kayit = get_object_or_404(ZiyaretciKaydi, pk=pk)
        if kayit.cikis_saati is None:
            kayit.cikis_saati = timezone.now()
            kayit.save(update_fields=['cikis_saati'])
        return Response(
            ZiyaretciKaydiSerializer(kayit).data,
            status=status.HTTP_200_OK,
        )


class GuvenlikPlakaListCreateAPIView(APIView):
    permission_classes = (IsAuthenticated, IsGuvenlik)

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


class GuvenlikPlakaDeleteAPIView(APIView):
    permission_classes = (IsAuthenticated, IsGuvenlik)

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
