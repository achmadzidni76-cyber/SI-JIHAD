from django.urls import path
from apps.pengumuman import views

urlpatterns = [
    path('', views.admin_pengumuman_list, name='admin_pengumuman_list'),
    path('tambah/', views.pengumuman_add, name='pengumuman_add'),
    path('<int:pk>/edit/', views.pengumuman_edit, name='pengumuman_edit'),
    path('<int:pk>/hapus/', views.pengumuman_delete, name='pengumuman_delete'),
    path('kategori/', views.kategori_pengumuman_list, name='kategori_pengumuman_list'),
    path('internal/', views.internal_pengumuman_list, name='internal_pengumuman_list'),
]
