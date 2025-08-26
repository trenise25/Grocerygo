from django.contrib import admin
from django.urls import path, include
from store.views import admin_dashboard

urlpatterns = [
    path('admin/dashboard/', admin_dashboard, name='admin_dashboard'),
    path('admin/', admin.site.urls),
    path('accounts/', include('allauth.urls')),
    path('my-account/', include('accounts.urls')),
    path('cart/', include('cart.urls')),
    path('orders/', include('orders.urls')),
    path('payments/', include('payments.urls')),
    path('ai/', include('ai.urls')), 
    path('agent/', include('agents.urls')),
    # Delivery App mounted at /delivery/ with its own namespace
    path('delivery/', include(('agents.urls', 'agents'), namespace='delivery')),
    path('logistics/', include('logistics.urls')),
    path('warehouse/', include('warehouse.urls')),
    path('vendor/', include('vendors.urls')),
    path('', include('store.urls')),
]