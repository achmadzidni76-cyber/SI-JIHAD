from django.urls import path
from apps.presensi import views

urlpatterns = [
    path('sesi/', views.sesi_presensi_list, name='sesi_presensi_list'),
    path('sesi/buka/', views.sesi_presensi_buka, name='sesi_presensi_buka'),
    path('sesi/<int:sesi_id>/tutup/', views.sesi_presensi_tutup, name='sesi_presensi_tutup'),
    path('sesi/<int:sesi_id>/refresh-qr/', views.sesi_presensi_refresh_qr, name='sesi_presensi_refresh_qr'),
    path('qr/<str:token>.png', views.generate_qr_image, name='generate_qr_image'),
    path('monitoring/', views.monitoring_presensi, name='monitoring_presensi'),
    path('monitoring/<int:sesi_id>/', views.monitoring_presensi_detail, name='monitoring_presensi_detail'),
    path('scan-santri/', views.petugas_scan_santri, name='petugas_scan_santri'),
    path('api/scan-santri/', views.petugas_submit_scan_santri, name='petugas_submit_scan_santri'),
    path('presensi-manual/', views.pengurus_presensi_manual, name='pengurus_presensi_manual'),
    path('scan-qr/', views.santri_scan_qr, name='santri_scan_qr'),
    path('submit-qr/', views.submit_presensi_qr, name='submit_presensi_qr'),
    path('riwayat/', views.santri_riwayat_presensi, name='santri_riwayat_presensi'),
    path('jadwal-santri/', views.santri_jadwal, name='santri_jadwal'),
]
