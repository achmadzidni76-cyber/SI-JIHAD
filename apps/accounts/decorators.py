from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from apps.accounts.models import AuditLog

def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

def log_audit(user, action, model_name, object_id=None, details='', request=None):
    ip = get_client_ip(request) if request else None
    AuditLog.objects.create(
        user=user if user and user.is_authenticated else None,
        action=action,
        model_name=model_name,
        object_id=str(object_id) if object_id else None,
        details=details,
        ip_address=ip
    )

def role_required(allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.warning(request, "Silakan masuk (login) terlebih dahulu untuk mengakses halaman tersebut.")
                return redirect('login')
            
            # Superuser always has full access
            if request.user.is_superuser:
                return view_func(request, *args, **kwargs)
                
            if request.user.role not in allowed_roles:
                log_audit(
                    user=request.user,
                    action='UNAUTHORIZED_ACCESS_ATTEMPT',
                    model_name='SecurityBoundary',
                    details=f"User {request.user.username} with role {request.user.role} attempted to access restricted URL: {request.path}",
                    request=request
                )
                messages.error(request, "Akses ditolak. Anda tidak memiliki izin untuk mengakses halaman ini.")
                return redirect('dashboard_redirect')
                
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator

def admin_required(view_func):
    return role_required(['ADMIN'])(view_func)

def pengurus_required(view_func):
    return role_required(['ADMIN', 'PENGURUS'])(view_func)

def santri_required(view_func):
    return role_required(['SANTRI'])(view_func)

def orang_tua_required(view_func):
    return role_required(['ORANG_TUA'])(view_func)
