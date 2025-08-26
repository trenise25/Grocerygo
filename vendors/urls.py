from django.urls import path
from . import views

app_name = "vendors"

urlpatterns = [
    path("post-login/", views.post_login_redirect, name="post_login_redirect"),
    path("onboard/", views.onboard, name="onboard"),
    path("", views.dashboard, name="dashboard"),
    path("products/", views.manage_products, name="manage_products"),
    path("products/add/", views.add_product, name="add_product"),
    path("products/<int:product_id>/update-stock/", views.update_product_stock, name="update_product_stock"),
    path("products/<int:product_id>/edit/", views.edit_product, name="edit_product"),
    path("products/<int:product_id>/delete/", views.delete_product, name="delete_product"),
    # Brand management
    path("brands/", views.brand_list, name="brands"),
    path("brands/add/", views.brand_create, name="brand_create"),
    path("brands/<int:brand_id>/edit/", views.brand_edit, name="brand_edit"),
    # Category suggestions
    path("category-suggestions/", views.category_suggestions, name="category_suggestions"),
    path("category-suggestions/add/", views.category_suggestion_create, name="category_suggestion_create"),
    path("purchase-orders/", views.purchase_orders, name="purchase_orders"),
    path("inventory/", views.inventory_status, name="inventory_status"),
    path("analytics/", views.analytics, name="analytics"),
]
