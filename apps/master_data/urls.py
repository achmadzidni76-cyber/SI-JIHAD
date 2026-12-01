from django.urls import path
from apps.master_data import views

urlpatterns = [
    # Tahun Ajaran
    path('tahun-ajaran/', views.tahun_ajaran_list, name='tahun_ajaran_list'),
    path('tahun-ajaran/<int:ta_id>/toggle/', views.tahun_ajaran_toggle, name='tahun_ajaran_toggle'),
    path('tahun-ajaran/<int:ta_id>/delete/', views.tahun_ajaran_delete, name='tahun_ajaran_delete'),
    
    # Kelas
    path('kelas/', views.kelas_list, name='kelas_list'),
    path('kelas/add/', views.kelas_add, name='kelas_add'),
    path('kelas/<int:kelas_id>/delete/', views.kelas_delete, name='kelas_delete'),
    
    # Kamar
    path('kamar/', views.kamar_list, name='kamar_list'),
    path('kamar/add/', views.kamar_add, name='kamar_add'),
    path('kamar/<int:kamar_id>/delete/', views.kamar_delete, name='kamar_delete'),
]
