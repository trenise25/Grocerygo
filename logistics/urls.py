from django.urls import path
from . import views

app_name = 'logistics'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('partners/', views.partners_list, name='partners_list'),
    path('shipments/', views.shipments_list, name='shipments_list'),
    path('shipments/<int:pk>/', views.shipment_detail, name='shipment_detail'),
    path('shipments/<int:pk>/status/add/', views.shipment_status_add, name='shipment_status_add'),
    # Quick Actions
    path('quick/create/', views.quick_create_shipment, name='quick_create_shipment'),
    path('routes/', views.routes_list, name='routes_list'),
    path('routes/<int:pk>/', views.route_detail, name='route_detail'),
]
