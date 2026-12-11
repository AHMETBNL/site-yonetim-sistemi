from django.contrib.auth import authenticate
from django.utils import timezone
from rest_framework import serializers

from accounts.models import CustomUser
from yonetim.models import Aidat, Daire, Duyuru, OrtakAlanArizasi, ZiyaretciKaydi


class DaireSimpleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Daire
        fields = ('id', 'blok', 'daire_no')


class UserProfileSerializer(serializers.ModelSerializer):
    ad_soyad = serializers.ReadOnlyField()
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    daire = serializers.SerializerMethodField()

    class Meta:
        model = CustomUser
        fields = (
            'id',
            'username',
            'first_name',
            'last_name',
            'ad_soyad',
            'phone',
            'role',
            'role_display',
            'daire',
        )

    def get_daire(self, obj):
        if obj.role != CustomUser.Role.SAKIN:
            return None
        daire = obj.daireler.order_by('blok', 'daire_no').first()
        if not daire:
            return None
        return DaireSimpleSerializer(daire).data


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        username = attrs.get('username', '').strip()
        password = attrs.get('password', '')
        user = authenticate(
            request=self.context.get('request'),
            username=username,
            password=password,
        )
        if not user:
            raise serializers.ValidationError('Kullanıcı adı veya şifre hatalı.')
        if not user.is_active:
            raise serializers.ValidationError('Bu hesap pasif durumdadır.')
        attrs['user'] = user
        return attrs


class SakinOzetBilgiSerializer(serializers.ModelSerializer):
    ad_soyad = serializers.ReadOnlyField()

    class Meta:
        model = CustomUser
        fields = ('id', 'username', 'first_name', 'last_name', 'ad_soyad', 'phone')


class DaireSerializer(serializers.ModelSerializer):
    sakin = serializers.PrimaryKeyRelatedField(
        queryset=CustomUser.objects.filter(role=CustomUser.Role.SAKIN, is_active=True),
        required=False,
        allow_null=True,
    )
    sakin_bilgi = SakinOzetBilgiSerializer(source='sakin', read_only=True)

    class Meta:
        model = Daire
        fields = ('id', 'blok', 'daire_no', 'sakin', 'sakin_bilgi')

    def validate_blok(self, value):
        return value.strip()

    def validate(self, attrs):
        blok = attrs.get('blok')
        daire_no = attrs.get('daire_no')
        if blok and daire_no is not None:
            qs = Daire.objects.filter(blok=blok, daire_no=daire_no)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    f'{blok} - Daire {daire_no} sistemde zaten kayıtlı.'
                )
        return attrs


class KullaniciOlusturSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=4)
    daire_id = serializers.IntegerField(write_only=True, required=False, allow_null=True)
    ad_soyad = serializers.ReadOnlyField()
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    daire = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = CustomUser
        fields = (
            'id',
            'username',
            'password',
            'first_name',
            'last_name',
            'ad_soyad',
            'phone',
            'role',
            'role_display',
            'daire_id',
            'daire',
        )

    def validate_role(self, value):
        izinli = (
            CustomUser.Role.SAKIN,
            CustomUser.Role.GOREVLI,
            CustomUser.Role.GUVENLIK,
        )
        if value not in izinli:
            raise serializers.ValidationError(
                'Yalnızca sakin, görevli veya güvenlik rolünde kullanıcı oluşturulabilir.'
            )
        return value

    def validate(self, attrs):
        daire_id = attrs.get('daire_id')
        role = attrs.get('role')
        if daire_id is not None:
            if role != CustomUser.Role.SAKIN:
                raise serializers.ValidationError(
                    {'daire_id': 'Daire ataması yalnızca site sakini rolü için yapılabilir.'}
                )
            try:
                daire = Daire.objects.get(pk=daire_id)
            except Daire.DoesNotExist:
                raise serializers.ValidationError({'daire_id': 'Seçilen daire bulunamadı.'})
            if daire.sakin_id is not None:
                raise serializers.ValidationError(
                    {'daire_id': f'{daire} dairesi zaten başka bir sakine atanmış.'}
                )
            attrs['_daire_obj'] = daire
        return attrs

    def create(self, validated_data):
        password = validated_data.pop('password')
        validated_data.pop('daire_id', None)
        daire = validated_data.pop('_daire_obj', None)

        user = CustomUser(**validated_data)
        user.set_password(password)
        user.save()

        if daire is not None:
            daire.sakin = user
            daire.save(update_fields=['sakin'])

        return user

    def get_daire(self, obj):
        if obj.role != CustomUser.Role.SAKIN:
            return None
        daire = obj.daireler.order_by('blok', 'daire_no').first()
        return DaireSimpleSerializer(daire).data if daire else None


class AidatSerializer(serializers.ModelSerializer):
    daire_bilgi = serializers.SerializerMethodField()

    class Meta:
        model = Aidat
        fields = (
            'id',
            'daire',
            'daire_bilgi',
            'donem',
            'tutar',
            'odendi_mi',
            'odeme_tarihi',
            'olusturma_tarihi',
        )
        read_only_fields = ('odendi_mi', 'odeme_tarihi', 'olusturma_tarihi')

    def get_daire_bilgi(self, obj):
        return {
            'id': obj.daire.id,
            'blok': obj.daire.blok,
            'daire_no': obj.daire.daire_no,
            'sakin_ad_soyad': obj.daire.sakin.ad_soyad if obj.daire.sakin else None,
        }


class OrtakAlanArizasiSerializer(serializers.ModelSerializer):
    daire_bilgi = DaireSimpleSerializer(source='daire', read_only=True)
    bildiren_ad_soyad = serializers.CharField(
        source='bildiren_kullanici.ad_soyad', read_only=True, default=None
    )
    kategori_display = serializers.CharField(source='get_kategori_display', read_only=True)
    durum_display = serializers.CharField(source='get_durum_display', read_only=True)
    atanan_gorevli_ad_soyad = serializers.CharField(
        source='atanan_gorevli.ad_soyad', read_only=True, default=None
    )

    class Meta:
        model = OrtakAlanArizasi
        fields = (
            'id',
            'daire',
            'daire_bilgi',
            'bildiren_kullanici',
            'bildiren_ad_soyad',
            'kategori',
            'kategori_display',
            'konum_detay',
            'aciklama',
            'durum',
            'durum_display',
            'atanan_gorevli',
            'atanan_gorevli_ad_soyad',
            'cozum_notu',
            'olusturma_tarihi',
            'guncelleme_tarihi',
        )


class SakinArizaOlusturSerializer(serializers.ModelSerializer):
    kategori = serializers.ChoiceField(choices=OrtakAlanArizasi.Kategori.choices)
    daire = serializers.PrimaryKeyRelatedField(
        queryset=Daire.objects.all(), required=False
    )

    class Meta:
        model = OrtakAlanArizasi
        fields = ('daire', 'kategori', 'konum_detay', 'aciklama')

    def validate(self, attrs):
        user = self.context['request'].user
        daire = attrs.get('daire')
        if daire is None:
            daire = Daire.objects.filter(sakin=user).order_by('blok', 'daire_no').first()
            if daire is None:
                raise serializers.ValidationError(
                    'Üzerinize tanımlı bir daire bulunmadığı için arıza kaydı oluşturamazsınız.'
                )
            attrs['daire'] = daire
        elif daire.sakin_id != user.id:
            raise serializers.ValidationError(
                {'daire': 'Yalnızca kendi daireniz adına arıza bildirimi oluşturabilirsiniz.'}
            )
        return attrs


class DuyuruSerializer(serializers.ModelSerializer):
    onem_derecesi_display = serializers.CharField(
        source='get_onem_derecesi_display', read_only=True
    )
    olusturan_ad_soyad = serializers.CharField(
        source='olusturan.ad_soyad', read_only=True, default='Site Yönetimi'
    )
    yayin_tarihi = serializers.DateTimeField(required=False)

    class Meta:
        model = Duyuru
        fields = (
            'id',
            'baslik',
            'icerik',
            'onem_derecesi',
            'onem_derecesi_display',
            'olusturan',
            'olusturan_ad_soyad',
            'yayin_tarihi',
        )
        read_only_fields = ('olusturan',)

    def create(self, validated_data):
        if 'yayin_tarihi' not in validated_data:
            validated_data['yayin_tarihi'] = timezone.now()
        return super().create(validated_data)


class ZiyaretciKaydiSerializer(serializers.ModelSerializer):
    giris_tipi_display = serializers.CharField(source='get_giris_tipi_display', read_only=True)
    ziyaret_nedeni_display = serializers.CharField(
        source='get_ziyaret_nedeni_display', read_only=True
    )
    daire_bilgi = DaireSimpleSerializer(source='daire', read_only=True)
    iceride_mi = serializers.ReadOnlyField()
    kaydeden_guvenlik_ad_soyad = serializers.CharField(
        source='kaydeden_guvenlik.ad_soyad', read_only=True, default=None
    )

    class Meta:
        model = ZiyaretciKaydi
        fields = (
            'id',
            'giris_tipi',
            'giris_tipi_display',
            'ad_soyad',
            'plaka',
            'daire',
            'daire_bilgi',
            'ziyaret_nedeni',
            'ziyaret_nedeni_display',
            'giris_saati',
            'cikis_saati',
            'iceride_mi',
            'kaydeden_guvenlik',
            'kaydeden_guvenlik_ad_soyad',
        )
        read_only_fields = ('giris_saati', 'cikis_saati', 'kaydeden_guvenlik')

    def validate(self, attrs):
        giris_tipi = attrs.get('giris_tipi', ZiyaretciKaydi.GirisTipi.YAYA)
        plaka = (attrs.get('plaka') or '').strip().upper()
        if giris_tipi == ZiyaretciKaydi.GirisTipi.ARAC and not plaka:
            raise serializers.ValidationError(
                {'plaka': 'Araçlı girişlerde plaka bilgisi zorunludur.'}
            )
        attrs['plaka'] = plaka if giris_tipi == ZiyaretciKaydi.GirisTipi.ARAC else ''
        return attrs
