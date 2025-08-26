from django.contrib import admin
from .models import Agent, DeliveryAssignment

@admin.register(Agent)
class AgentAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "vehicle_type", "is_active", "service_area")
    search_fields = ("user__username", "user__first_name", "user__last_name", "phone", "service_area")
    list_filter = ("vehicle_type", "is_active")

@admin.register(DeliveryAssignment)
class DeliveryAssignmentAdmin(admin.ModelAdmin):
    list_display = ("order", "agent", "status", "scheduled_time", "created_at")
    list_filter = ("status",)
    search_fields = ("order__order_number", "agent__user__username")
