from django.conf import settings

def sijihad_context(request):
    context = {
        'PESANTREN_NAME': getattr(settings, 'PESANTREN_NAME', 'Pondok Pesantren Al-Hikmah 2 Brebes'),
        'SYSTEM_NAME': getattr(settings, 'SYSTEM_NAME', 'SI JIHAD'),
        'SYSTEM_TAGLINE': getattr(settings, 'SYSTEM_TAGLINE', 'Mengintegrasikan Presensi, Administrasi, dan Monitoring Santri'),
        'unread_notifikasi_count': 0,
        'user_role': None,
        'user_profile_data': None,
    }
    if request.user.is_authenticated:
        context['user_role'] = getattr(request.user, 'role', 'ADMIN')
        try:
            from apps.notifikasi.models import Notifikasi
            context['unread_notifikasi_count'] = Notifikasi.objects.filter(user=request.user, is_read=False).count()
        except Exception:
            context['unread_notifikasi_count'] = 0
            
        if request.user.role == 'SANTRI' and hasattr(request.user, 'santri_profile'):
            context['user_profile_data'] = request.user.santri_profile
        elif request.user.role == 'PENGURUS' and hasattr(request.user, 'pengurus_profile'):
            context['user_profile_data'] = request.user.pengurus_profile
        elif request.user.role == 'ORANG_TUA' and hasattr(request.user, 'orang_tua_profile'):
            context['user_profile_data'] = request.user.orang_tua_profile
            
    return context
