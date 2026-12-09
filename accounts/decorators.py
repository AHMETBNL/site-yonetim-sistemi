from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.shortcuts import render


def role_required(*allowed_roles):
    """Yalnızca belirtilen rollere sahip kullanıcıların erişimine izin verir."""

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())

            if request.user.role not in allowed_roles:
                return render(
                    request,
                    'errors/403.html',
                    {
                        'beklenen_roller': allowed_roles,
                    },
                    status=403,
                )

            return view_func(request, *args, **kwargs)

        return _wrapped_view

    return decorator
