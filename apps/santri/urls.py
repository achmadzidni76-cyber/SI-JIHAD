from django.urls import path
from apps.santri import views

urlpatterns = [
    path('', views.santri_list, name='santri_list'),
    path('add/', views.santri_add, name='santri_add'),
    path('<int:santri_id>/', views.santri_detail, name='santri_detail'),
    path('<int:santri_id>/edit/', views.santri_edit, name='santri_edit'),
    path('<int:santri_id>/toggle-status/', views.santri_toggle_status, name='santri_toggle_status'),
    path('export-excel/', views.santri_export_excel, name='santri_export_excel'),
    path('import-excel/', views.santri_import_excel, name='santri_import_excel'),
    path('import-excel/template/', views.santri_import_template, name='santri_import_template'),
]
