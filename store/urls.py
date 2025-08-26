from django.urls import path
from . import views

urlpatterns = [
    path('', views.home_view, name='home'),
    path('store/', views.store_view, name='store'),
    path('wishlist/', views.wishlist_view, name='wishlist'),
    path('favorite/<int:product_id>/', views.add_or_remove_favorite, name='add_or_remove_favorite'),
    path('category/<slug:category_slug>/', views.store_view, name='products_by_category'),
    path('category/<slug:category_slug>/<slug:product_slug>/', views.product_detail, name='product_detail'),
    # Inline product management for superusers
    path('product/<int:product_id>/increment/', views.increment_product_stock, name='increment_product_stock'),
    path('product/<int:product_id>/edit/', views.edit_product_inline, name='edit_product_inline'),
    path('product/<int:product_id>/delete/', views.delete_product_inline, name='delete_product_inline'),
]