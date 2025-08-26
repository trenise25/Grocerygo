from django.contrib import admin
from .models import Vendor, Brand, CategorySuggestion

class VendorAdmin(admin.ModelAdmin):
    list_display = ('name', 'contact_person', 'phone', 'email', 'user')
    search_fields = ('name', 'contact_person', 'email', 'user__username', 'user__email')

class BrandAdmin(admin.ModelAdmin):
    list_display = ("name", "vendor")
    list_filter = ("vendor",)
    search_fields = ("name", "vendor__name")


class CategorySuggestionAdmin(admin.ModelAdmin):
    list_display = ("name", "parent", "vendor", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("name", "vendor__name", "parent__name")


admin.site.register(Vendor, VendorAdmin)
admin.site.register(Brand, BrandAdmin)
admin.site.register(CategorySuggestion, CategorySuggestionAdmin)
