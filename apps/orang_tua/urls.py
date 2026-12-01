from django.urls import path
from apps.orang_tua import views

urlpatterns = [
    path('', views.orang_tua_list, name='orang_tua_list'),
    path('add/', views.orang_tua_add, name='orang_tua_add'),
    path('<int:ot_id>/edit/', views.orang_tua_edit, name='orang_tua_edit'),
    path('<int:ot_id>/toggle-verify/', views.orang_tua_toggle_verify, name='orang_tua_toggle_verify'),
    path('monitoring/', views.orang_tua_monitoring, name='orang_tua_monitoring'),
    path('riwayat/', views.orang_tua_riwayat, name='orang_tua_riwayat'),
]
