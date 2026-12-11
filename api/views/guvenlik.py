from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.permissions import IsGuvenlik
from api.serializers import DaireSimpleSerializer, ZiyaretciKaydiSerializer
from api.utils import normalize_blok_filter
from yonetim.models import Daire, ZiyaretciKaydi


class GuvenlikDaireListAPIView(APIView):
    permission_classes = (IsAuthenticated, IsGuvenlik)

    def get(self, request):
        blok = normalize_blok_filter(request.query_params.get('blok', ''))
        daireler = Daire.objects.order_by('blok', 'daire_no')
        if blok:
            daireler = daireler.filter(blok=blok)
        return Response(
            DaireSimpleSerializer(daireler, many=True).data,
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
