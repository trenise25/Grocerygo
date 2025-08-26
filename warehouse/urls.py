from django.urls import path
from . import views

app_name = 'warehouse'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('warehouses/', views.warehouses_list, name='warehouses'),
    path('locations/', views.locations_list, name='locations'),
    path('inventory/', views.inventory_list, name='inventory'),
    path('shipments/', views.shipments_list, name='shipments'),
]
