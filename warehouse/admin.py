# warehouse/admin.py

from django.contrib import admin
from .models import Warehouse, StorageLocation, WarehouseInventory

class StorageLocationInline(admin.TabularInline):
    model = StorageLocation
    extra = 1

class WarehouseAdmin(admin.ModelAdmin):
    list_display = ('name', 'address', 'is_central')
    inlines = [StorageLocationInline]

class WarehouseInventoryAdmin(admin.ModelAdmin):
    list_display = ('product', 'warehouse', 'location', 'quantity', 'sku')
    list_filter = ('warehouse',)
    search_fields = ('product__name', 'sku')

admin.site.register(Warehouse, WarehouseAdmin)
admin.site.register(StorageLocation)
admin.site.register(WarehouseInventory, WarehouseInventoryAdmin)