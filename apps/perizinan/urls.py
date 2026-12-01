from django.urls import path
from apps.perizinan import views

urlpatterns = [
    path('', views.perizinan_admin_list, name='perizinan_admin_list'),
    path('pengurus/', views.pengurus_perizinan, name='pengurus_perizinan'),
    path('tambah/', views.perizinan_add, name='perizinan_add'),
    path('<int:pk>/verifikasi/', views.perizinan_verifikasi, name='perizinan_verifikasi'),
    path('santri/', views.santri_perizinan, name='santri_perizinan'),
    path('pengajuan-izin/', views.orang_tua_pengajuan_izin, name='orang_tua_pengajuan_izin'),
]
