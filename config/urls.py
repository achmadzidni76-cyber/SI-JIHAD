from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from config.storage import serve_media

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('apps.landing.urls')),
    path('akun/', include('apps.accounts.urls')),
    path('dashboard/', include('apps.dashboard.urls')),
    path('master/', include('apps.master_data.urls')),
    path('santri/', include('apps.santri.urls')),
    path('pengurus/', include('apps.pengurus.urls')),
    path('orang-tua/', include('apps.orang_tua.urls')),
    path('kegiatan/', include('apps.kegiatan.urls')),
    path('presensi/', include('apps.presensi.urls')),
    path('perizinan/', include('apps.perizinan.urls')),
    path('pengumuman-admin/', include('apps.pengumuman.urls')),
    path('notifikasi/', include('apps.notifikasi.urls')),
    path('laporan/', include('apps.laporan.urls')),
    re_path(r'^media/(?P<path>.+)$', serve_media, name='serve_media'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler400 = 'apps.landing.views.error_400'
handler403 = 'apps.landing.views.error_403'
handler404 = 'apps.landing.views.error_404'
handler500 = 'apps.landing.views.error_500'
