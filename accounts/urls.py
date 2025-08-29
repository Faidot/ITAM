from django.urls import path
from django.views.generic import RedirectView

from . import views

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('login/', views.login_view, name='login'),
    path('signup/', views.signup_view, name='signup'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('settings/', views.settings_view, name='settings'),
    path('user-management/', views.user_management_view, name='user_management'),
    path('add-user/', views.add_user_view, name='add_user'),
    path('approve-user/<int:user_id>/', views.approve_user_view, name='approve_user'),
    path('delete-user/<int:user_id>/', views.delete_user_view, name='delete_user'),
    path('change-password/<int:user_id>/', views.change_password_view, name='change_password'),
    path('toggle-admin/<int:user_id>/', views.toggle_admin_view, name='toggle_admin'),
    path('clear-notifications/', views.clear_notifications_view, name='clear_notifications'),
    # Company & Department
    path('companies/', views.company_list_create_view, name='company_list'),
    path('companies/<int:pk>/edit/', views.company_edit_view, name='company_edit'),
    path('companies/<int:pk>/delete/', views.company_delete_view, name='company_delete'),
    path('departments/', views.department_list_create_view, name='department_list'),
    path('departments/<int:pk>/edit/', views.department_edit_view, name='department_edit'),
    path('departments/<int:pk>/delete/', views.department_delete_view, name='department_delete'),
]
