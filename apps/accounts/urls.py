from django.urls import path
from apps.accounts import views

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard-redirect/', views.dashboard_redirect, name='dashboard_redirect'),
    path('profile/', views.profile_view, name='profile'),
    path('change-password/', views.change_password_view, name='change_password'),
    path('manage-users/', views.manage_users_view, name='manage_users'),
    path('manage-users/<int:user_id>/toggle/', views.toggle_user_status, name='toggle_user_status'),
    path('audit-log/', views.audit_log_view, name='audit_log'),
    path('login-history/', views.login_history_view, name='login_history'),
]
