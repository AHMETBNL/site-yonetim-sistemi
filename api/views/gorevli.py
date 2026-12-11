from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.permissions import IsGorevli
from api.serializers import OrtakAlanArizasiSerializer
from yonetim.models import OrtakAlanArizasi


class GorevliArizaListAPIView(APIView):
    permission_classes = (IsAuthenticated, IsGorevli)

    def get(self, request):
        durum = request.query_params.get('durum', '').strip()
        arizalar = (
            OrtakAlanArizasi.objects.filter(atanan_gorevli=request.user)
            .select_related('daire', 'bildiren_kullanici', 'atanan_gorevli')
            .order_by('-olusturma_tarihi')
        )
        if durum:
            arizalar = arizalar.filter(durum=durum)
        return Response(
            OrtakAlanArizasiSerializer(arizalar, many=True).data,
            status=status.HTTP_200_OK,
        )


class GorevliArizaDurumAPIView(APIView):
    permission_classes = (IsAuthenticated, IsGorevli)

    def patch(self, request, pk):
        ariza = get_object_or_404(
            OrtakAlanArizasi, pk=pk, atanan_gorevli=request.user
        )
        yeni_durum = str(request.data.get('durum', '')).strip()
        cozum_notu = str(request.data.get('cozum_notu', '')).strip()

        if yeni_durum not in (
            OrtakAlanArizasi.Durum.ISLEMDE,
            OrtakAlanArizasi.Durum.COZULDU,
        ):
            return Response(
                {'durum': ['Durum yalnızca "islemde" veya "cozuldu" olabilir.']},
                status=status.HTTP_400_BAD_REQUEST,
            )

        ariza.durum = yeni_durum
        if yeni_durum == OrtakAlanArizasi.Durum.COZULDU and cozum_notu:
            ariza.cozum_notu = cozum_notu
        ariza.save(update_fields=['durum', 'cozum_notu', 'guncelleme_tarihi'])

        return Response(
            OrtakAlanArizasiSerializer(ariza).data,
            status=status.HTTP_200_OK,
        )


class GorevliArizaNotDuzenleAPIView(APIView):
    permission_classes = (IsAuthenticated, IsGorevli)

    def patch(self, request, pk):
        ariza = get_object_or_404(
            OrtakAlanArizasi, pk=pk, atanan_gorevli=request.user
        )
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
