from django.urls import path
from apps.landing import views

urlpatterns = [
    path('', views.landing_home, name='landing_home'),
    path('api/live-presensi/', views.live_presensi_api, name='live_presensi_api'),
    path('pengumuman/', views.public_pengumuman_list, name='public_pengumuman_list'),
    path('pengumuman/<slug:slug>/', views.public_pengumuman_detail, name='public_pengumuman_detail'),
]
