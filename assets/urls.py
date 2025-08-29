from django.urls import path

from . import views

urlpatterns = [
    path('assets/', views.asset_list_create_view, name='asset_list'),
    path('assets/add/', views.asset_add_view, name='asset_add'),
    path('assets/assign/', views.asset_assign_view, name='asset_assign'),
    path('assets/<int:pk>/assign/', views.asset_assign_view, name='asset_assign_asset'),
    path('assets/<int:pk>/unassign/', views.asset_unassign_view, name='asset_unassign'),
    path('assets/<int:pk>/', views.asset_detail_view, name='asset_detail'),
    path('assets/<int:pk>/receipt/', views.asset_sale_receipt_view, name='asset_receipt'),
    path('assets/<int:pk>/edit/', views.asset_edit_view, name='asset_edit'),
    path('assets/<int:pk>/delete/', views.asset_delete_view, name='asset_delete'),
    path('assets/returns/', views.asset_return_view, name='asset_return'),
    path('assets/<int:pk>/status/', views.asset_status_view, name='asset_status'),
    path('asset-categories/', views.asset_category_list_create_view, name='asset_category_list'),
    path('asset-categories/<int:pk>/edit/', views.asset_category_edit_view, name='asset_category_edit'),
    path('asset-categories/<int:pk>/delete/', views.asset_category_delete_view, name='asset_category_delete'),
    path('asset-categories/<int:pk>/fields/<int:field_id>/delete/', views.asset_category_field_delete_view, name='asset_category_field_delete'),
    # Requests
    path('assets/requests/', views.asset_request_list_view, name='asset_request_list'),
    path('assets/requests/new/', views.asset_request_create_view, name='asset_request_create'),
    path('assets/requests/<int:pk>/', views.asset_request_detail_view, name='asset_request_detail'),
    path('assets/requests/<int:pk>/approve/', views.asset_request_approve_view, name='asset_request_approve'),
    path('assets/requests/<int:pk>/reject/', views.asset_request_reject_view, name='asset_request_reject'),
]

