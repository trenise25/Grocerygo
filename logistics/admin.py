from django.contrib import admin
from .models import LogisticsPartner, Shipment, ShipmentStatus, Route, Checkpoint, Vehicle, Driver

class ShipmentStatusInline(admin.TabularInline):
    model = ShipmentStatus
    extra = 1
    readonly_fields = ('timestamp',)

class CheckpointInline(admin.TabularInline):
    model = Checkpoint
    extra = 1

class RouteAdmin(admin.ModelAdmin):
    list_display = ('name', 'region', 'is_active', 'daily_capacity')
    inlines = [CheckpointInline]

class ShipmentAdmin(admin.ModelAdmin):
    list_display = ('tracking_id', 'order', 'route', 'logistics_partner', 'shipment_type', 'expected_delivery_date')
    list_filter = ('shipment_type', 'logistics_partner', 'route')
    search_fields = ('tracking_id', 'order__order_number')
    inlines = [ShipmentStatusInline]

admin.site.register(LogisticsPartner)
admin.site.register(Shipment, ShipmentAdmin)
admin.site.register(ShipmentStatus)
admin.site.register(Route, RouteAdmin)

@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ('name', 'plate_number', 'capacity_units', 'is_active', 'current_route')
    list_filter = ('is_active', 'current_route')
    search_fields = ('name', 'plate_number')

@admin.register(Driver)
class DriverAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'availability_status', 'is_active', 'vehicle')
    list_filter = ('availability_status', 'is_active')
    search_fields = ('name', 'phone')