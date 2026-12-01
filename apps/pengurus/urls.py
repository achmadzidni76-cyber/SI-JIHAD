from django.urls import path
from apps.pengurus import views

urlpatterns = [
    path('', views.pengurus_list, name='pengurus_list'),
    path('add/', views.pengurus_add, name='pengurus_add'),
    path('<int:pengurus_id>/edit/', views.pengurus_edit, name='pengurus_edit'),
    path('<int:pengurus_id>/toggle-status/', views.pengurus_toggle_status, name='pengurus_toggle_status'),
    path('jadwal/', views.pengurus_jadwal, name='pengurus_jadwal'),
    path('santri-binaan/', views.pengurus_santri_list, name='pengurus_santri_list'),
]
