from django.urls import path
from apps.kegiatan import views

urlpatterns = [
    path('', views.kegiatan_list, name='kegiatan_list'),
    path('tambah/', views.kegiatan_add, name='kegiatan_add'),
    path('<int:pk>/edit/', views.kegiatan_edit, name='kegiatan_edit'),
    path('<int:pk>/detail/', views.kegiatan_detail, name='kegiatan_detail'),
    path('kategori/', views.kategori_kegiatan_list, name='kategori_kegiatan_list'),
    path('kategori/tambah/', views.kategori_kegiatan_add, name='kategori_kegiatan_add'),
    path('kategori/<int:pk>/edit/', views.kategori_kegiatan_edit, name='kategori_kegiatan_edit'),
    path('jadwal/', views.jadwal_list, name='jadwal_list'),
    path('jadwal/tambah/', views.jadwal_add, name='jadwal_add'),
    path('jadwal/<int:pk>/edit/', views.jadwal_edit, name='jadwal_edit'),
    path('kalender/', views.kalender_kegiatan, name='kalender_kegiatan'),
]
