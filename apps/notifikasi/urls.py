from django.urls import path
from apps.notifikasi import views

urlpatterns = [
    path('', views.notifikasi_list, name='notifikasi_list'),
    path('<int:pk>/baca/', views.notifikasi_mark_read, name='notifikasi_mark_read'),
    path('baca-semua/', views.notifikasi_mark_all_read, name='notifikasi_mark_all_read'),
]
