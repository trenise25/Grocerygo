from django.contrib import admin
from .models import PaymentEvent, LogHistoryModel, ProcessedCheckoutSession


@admin.register(PaymentEvent)
class PaymentEventAdmin(admin.ModelAdmin):
    list_display = ("source", "event_type", "event_id", "livemode", "created_at")
    search_fields = ("event_id", "event_type", "request_id")
    list_filter = ("source", "livemode")


@admin.register(LogHistoryModel)
class LogHistoryModelAdmin(admin.ModelAdmin):
    list_display = ("created_at", "log_username", "log_operation_type", "log_item_name", "log_prod_code")
    search_fields = ("log_username", "log_operation_type", "log_item_name")
    list_filter = ("log_operation_type",)


@admin.register(ProcessedCheckoutSession)
class ProcessedCheckoutSessionAdmin(admin.ModelAdmin):
    list_display = ("session_id", "order_number", "created_at")
    search_fields = ("session_id", "order_number")
