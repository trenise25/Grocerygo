from django.contrib import admin
from django.contrib.admin.models import LogEntry
from django.contrib.auth.models import Permission
from .models import Address

class AddressAdmin(admin.ModelAdmin):
    list_display = ('user', 'first_name', 'last_name', 'city', 'state', 'is_default')
    list_filter = ('city', 'state', 'is_default')
    search_fields = ('user__username', 'first_name', 'last_name', 'city', 'state')

admin.site.register(Address, AddressAdmin)

@admin.register(LogEntry)
class LogEntryAdmin(admin.ModelAdmin):
    list_display = ("action_time", "user", "content_type", "object_repr", "action_flag")
    search_fields = ("user__username", "object_repr", "change_message")
    list_filter = ("action_flag", "content_type")

@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ("name", "codename", "content_type")
    search_fields = ("name", "codename")
    list_filter = ("content_type",)