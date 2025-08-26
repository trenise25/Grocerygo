from django.contrib import admin
from .models import Order, OrderItem, DeliveryTimeSlot


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    fields = ('user', 'product', 'quantity', 'product_price', 'ordered')
    extra = 1
    can_delete = True

    def get_readonly_fields(self, request, obj=None):
        """Allow superusers to edit all fields inline; others keep defaults read-only."""
        if request.user.is_superuser:
            return ()
        # Non-superusers keep price locked and cannot change user/product
        return ('user', 'product', 'product_price')


class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'user', 'order_total', 'status', 'created_at']
    list_filter = ['status', 'is_ordered']
    search_fields = ['order_number', 'first_name', 'last_name', 'email']
    list_per_page = 20
    inlines = [OrderItemInline]


admin.site.register(Order, OrderAdmin)
admin.site.register(OrderItem)
admin.site.register(DeliveryTimeSlot)