from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    # Profile and Dashboard
    path('profile/', views.profile, name='profile'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    # Admin Control Panel (superuser only)
    path('control/', views.admin_control_panel, name='admin_control'),
    
    # Orders
    path('orders/', views.order_history, name='order_history'),
    path('orders/<int:order_id>/', views.order_detail, name='order_detail'),
    path('orders/<int:order_id>/invoice/', views.order_invoice, name='order_invoice'),
    path('orders/<int:order_id>/invoice/pdf/', views.order_invoice_pdf, name='order_invoice_pdf'),
    
    # Favorites/Wishlist
    path('wishlist/', views.favorites_list, name='favorites_list'),
    path('wishlist/toggle/<int:product_id>/', views.add_or_remove_favorite, name='add_or_remove_favorite'),

    # Notifications
    path('notifications/', views.notifications_list, name='notifications_list'),
    path('notifications/mark/<int:notification_id>/', views.mark_notification_read, name='mark_notification_read'),

    # Address Book
    path('addresses/', views.my_addresses, name='my_addresses'),
    path('addresses/add/', views.add_address, name='add_address'),
    path('addresses/delete/<int:address_id>/', views.delete_address, name='delete_address'),
]
