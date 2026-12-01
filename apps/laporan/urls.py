from django.urls import path
from apps.laporan import views

urlpatterns = [
    path('', views.laporan_kehadiran, name='laporan_kehadiran'),
    path('export-excel/', views.export_excel_presensi, name='export_excel_presensi'),
    path('export-pdf/', views.export_pdf_presensi, name='export_pdf_presensi'),
]
