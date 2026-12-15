from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password as django_validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import serializers

from accounts.models import CustomUser
from yonetim.models import Aidat, Daire, Duyuru, OrtakAlanArizasi, SakinPlaka, ZiyaretciKaydi


class DaireSimpleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Daire
        fields = ('id', 'blok', 'daire_no')


class SakinPlakaSimpleSerializer(serializers.ModelSerializer):
    plaka_id = serializers.IntegerField(source='id', read_only=True)

    class Meta:
        model = SakinPlaka
        fields = ('id', 'plaka_id', 'plaka', 'arac_bilgisi')


def _get_sakin_plakalar_data(user):
    if user is None or user.role != CustomUser.Role.SAKIN:
        return []
    plakalar = user.plakalar.all().order_by('id')
    return SakinPlakaSimpleSerializer(plakalar, many=True).data


class SakinPlakaSerializer(serializers.ModelSerializer):
    plaka_id = serializers.IntegerField(source='id', read_only=True)
    sakin = serializers.PrimaryKeyRelatedField(
        queryset=CustomUser.objects.filter(role=CustomUser.Role.SAKIN, is_active=True),
        required=False,
    )
    daire_id = serializers.IntegerField(write_only=True, required=False, allow_null=True)
    sakin_ad_soyad = serializers.CharField(source='sakin.ad_soyad', read_only=True)
    daire_bilgi = serializers.SerializerMethodField()
    kaydeden_guvenlik_ad_soyad = serializers.CharField(
        source='kaydeden_guvenlik.ad_soyad', read_only=True, default=None
    )

    class Meta:
        model = SakinPlaka
        fields = (
            'id',
            'plaka_id',
            'sakin',
            'daire_id',
            'sakin_ad_soyad',
            'daire_bilgi',
            'plaka',
            'arac_bilgisi',
            'kaydeden_guvenlik_ad_soyad',
            'olusturma_tarihi',
        )
        read_only_fields = ('olusturma_tarihi',)

    def get_daire_bilgi(self, obj):
        daire = obj.sakin.daireler.order_by('blok', 'daire_no').first()
        return DaireSimpleSerializer(daire).data if daire else None

    def validate_plaka(self, value):
        plaka = (value or '').strip().upper()
        if not plaka:
            raise serializers.ValidationError('Plaka bilgisi zorunludur.')
        qs = SakinPlaka.objects.filter(plaka=plaka)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('Bu plaka sistemde zaten kayıtlı.')
        return plaka

    def validate(self, attrs):
        sakin = attrs.get('sakin')
        daire_id = attrs.pop('daire_id', None)
        if sakin is None and daire_id is not None:
            try:
                daire = Daire.objects.select_related('sakin').get(pk=daire_id)
            except Daire.DoesNotExist:
                raise serializers.ValidationError({'daire_id': 'Seçilen daire bulunamadı.'})
            if daire.sakin is None:
                raise serializers.ValidationError(
                    {'daire_id': f'{daire} dairesine atanmış bir site sakini bulunmuyor.'}
                )
            attrs['sakin'] = daire.sakin
        elif sakin is None and self.instance is None:
            raise serializers.ValidationError(
                {'sakin': 'Site sakini veya daire seçimi zorunludur.'}
            )
        return attrs


class UserProfileSerializer(serializers.ModelSerializer):
    ad_soyad = serializers.ReadOnlyField()
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    daire = serializers.SerializerMethodField()
    plakalar = serializers.SerializerMethodField()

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
            'plakalar',
        )

    def get_daire(self, obj):
        if obj.role != CustomUser.Role.SAKIN:
            return None
        daire = obj.daireler.order_by('blok', 'daire_no').first()
        if not daire:
            return None
        return DaireSimpleSerializer(daire).data

    def get_plakalar(self, obj):
        return _get_sakin_plakalar_data(obj)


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
    plakalar = serializers.SerializerMethodField()

    class Meta:
        model = CustomUser
        fields = ('id', 'username', 'first_name', 'last_name', 'ad_soyad', 'phone', 'plakalar')

    def get_plakalar(self, obj):
        return _get_sakin_plakalar_data(obj)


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
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(
        write_only=True, required=False, allow_blank=True
    )
    daire_id = serializers.IntegerField(write_only=True, required=False, allow_null=True)
    ad_soyad = serializers.ReadOnlyField()
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    daire = serializers.SerializerMethodField(read_only=True)
    plakalar = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = CustomUser
        fields = (
            'id',
            'username',
            'password',
            'password_confirm',
            'first_name',
            'last_name',
            'ad_soyad',
            'phone',
            'role',
            'role_display',
            'daire_id',
            'daire',
            'plakalar',
        )

    def validate_password(self, value):
        if len(value) < 8:
            raise serializers.ValidationError('Şifre en az 8 karakter olmalıdır.')
        if not any(ch.isalpha() for ch in value):
            raise serializers.ValidationError('Şifre en az 1 harf içermelidir.')
        if not any(ch.isdigit() for ch in value):
            raise serializers.ValidationError('Şifre en az 1 rakam içermelidir.')
        try:
            django_validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages))
        return value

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
        password_confirm = attrs.pop('password_confirm', None)
        if password_confirm is not None and attrs.get('password') != password_confirm:
            raise serializers.ValidationError(
                {'password_confirm': 'Şifreler birbiriyle eşleşmiyor.'}
            )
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

    def get_plakalar(self, obj):
        return _get_sakin_plakalar_data(obj)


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
            'aciklama',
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
    yayin_tarihi = serializers.DateTimeField(read_only=True)

    class Meta:
        model = Duyuru
        fields = (
            'id',
            'baslik',
            'icerik',
            'onem_derecesi',
            'onem_derecesi_display',
            'aktif_mi',
            'olusturan',
            'olusturan_ad_soyad',
            'yayin_tarihi',
        )
        read_only_fields = ('olusturan', 'yayin_tarihi')

    def create(self, validated_data):
        validated_data['yayin_tarihi'] = timezone.now()
        return super().create(validated_data)

    def update(self, instance, validated_data):
        validated_data['yayin_tarihi'] = timezone.now()
        return super().update(instance, validated_data)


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
    kayitli_sakin_araci = serializers.SerializerMethodField()
    sakin_plaka_id = serializers.SerializerMethodField()
    sakin_bilgi = serializers.SerializerMethodField()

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
            'aciklama',
            'giris_saati',
            'cikis_saati',
            'iceride_mi',
            'kaydeden_guvenlik',
            'kaydeden_guvenlik_ad_soyad',
            'kayitli_sakin_araci',
            'sakin_plaka_id',
            'sakin_bilgi',
        )
        read_only_fields = ('giris_saati', 'cikis_saati', 'kaydeden_guvenlik')
        extra_kwargs = {
            'daire': {'required': False},
            'ad_soyad': {'required': False, 'allow_blank': True},
        }

    def _resolve_sakin_plaka(self, obj):
        if obj.giris_tipi != ZiyaretciKaydi.GirisTipi.ARAC or not obj.plaka:
            return None
        plaka_map = self.context.get('plaka_map')
        if plaka_map is not None:
            return plaka_map.get(obj.plaka)
        return (
            SakinPlaka.objects.select_related('sakin')
            .prefetch_related('sakin__daireler')
            .filter(plaka=obj.plaka)
            .first()
        )

    def get_kayitli_sakin_araci(self, obj):
        return self._resolve_sakin_plaka(obj) is not None

    def get_sakin_plaka_id(self, obj):
        sp = self._resolve_sakin_plaka(obj)
        return sp.id if sp else None

    def get_sakin_bilgi(self, obj):
        sp = self._resolve_sakin_plaka(obj)
        if sp is None:
            return None
        daire = sp.sakin.daireler.order_by('blok', 'daire_no').first()
        return {
            'id': sp.sakin.id,
            'username': sp.sakin.username,
            'ad_soyad': sp.sakin.ad_soyad,
            'phone': sp.sakin.phone,
            'arac_bilgisi': sp.arac_bilgisi,
            'daire': DaireSimpleSerializer(daire).data if daire else None,
        }

    def validate(self, attrs):
        giris_tipi = attrs.get('giris_tipi', ZiyaretciKaydi.GirisTipi.YAYA)
        plaka = (attrs.get('plaka') or '').strip().upper()
        if giris_tipi == ZiyaretciKaydi.GirisTipi.ARAC and not plaka:
            raise serializers.ValidationError(
                {'plaka': 'Araçlı girişlerde plaka bilgisi zorunludur.'}
            )
        attrs['plaka'] = plaka if giris_tipi == ZiyaretciKaydi.GirisTipi.ARAC else ''

        sakin_plaka = None
        if giris_tipi == ZiyaretciKaydi.GirisTipi.ARAC and plaka:
            sakin_plaka = (
                SakinPlaka.objects.select_related('sakin')
                .prefetch_related('sakin__daireler')
                .filter(plaka=plaka)
                .first()
            )

        if attrs.get('daire') is None:
            if sakin_plaka is not None:
                sakin_daire = sakin_plaka.sakin.daireler.order_by(
                    'blok', 'daire_no'
                ).first()
                if sakin_daire is not None:
                    attrs['daire'] = sakin_daire
            if attrs.get('daire') is None:
                raise serializers.ValidationError(
                    {'daire': 'Ziyaret edilecek daire seçimi zorunludur.'}
                )

        ad_soyad = (attrs.get('ad_soyad') or '').strip()
        if not ad_soyad:
            if sakin_plaka is not None:
                ad_soyad = sakin_plaka.sakin.ad_soyad
            else:
                raise serializers.ValidationError(
                    {'ad_soyad': 'Ad soyad bilgisi zorunludur.'}
                )
        attrs['ad_soyad'] = ad_soyad
        return attrs
