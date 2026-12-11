from rest_framework.permissions import BasePermission

from accounts.models import CustomUser


class _RolePermission(BasePermission):
    """Belirli bir role sahip kimliği doğrulanmış kullanıcıya izin verir."""

    required_role = None
    message = 'Bu işlem için yetkiniz bulunmamaktadır.'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == self.required_role
        )


class IsYonetici(_RolePermission):
    required_role = CustomUser.Role.YONETICI
    message = 'Bu endpoint yalnızca Site Yöneticisi rolüne açıktır.'


class IsSakin(_RolePermission):
    required_role = CustomUser.Role.SAKIN
    message = 'Bu endpoint yalnızca Site Sakini rolüne açıktır.'


class IsGorevli(_RolePermission):
    required_role = CustomUser.Role.GOREVLI
    message = 'Bu endpoint yalnızca Apartman Görevlisi rolüne açıktır.'


class IsGuvenlik(_RolePermission):
    required_role = CustomUser.Role.GUVENLIK
    message = 'Bu endpoint yalnızca Güvenlik Personeli rolüne açıktır.'
