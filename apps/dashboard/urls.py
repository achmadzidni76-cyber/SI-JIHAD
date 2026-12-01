from django.urls import path
from apps.dashboard import views

urlpatterns = [
    path('admin/', views.admin_dashboard, name='admin_dashboard'),
    path('pengurus/', views.pengurus_dashboard, name='pengurus_dashboard'),
    path('santri/', views.santri_dashboard, name='santri_dashboard'),
    path('orang-tua/', views.orang_tua_dashboard, name='orang_tua_dashboard'),
]
