# store/admin.py

from django.contrib import admin
from .models import Product, Category

class CategoryAdmin(admin.ModelAdmin):
    prepopulated_fields = {'slug': ('name',)}
    list_display = ('__str__', 'slug', 'parent')
    search_fields = ('name',)

class ProductAdmin(admin.ModelAdmin):
    prepopulated_fields = {'slug': ('name',)}
    list_display = ('name', 'price', 'stock', 'total_stock', 'category', 'vendor', 'brand', 'is_available')
    list_editable = ('stock',)
    list_filter = ('category', 'vendor', 'brand', 'is_available')
    search_fields = ('name', 'description')
    readonly_fields = ('total_stock',) # Make it read-only as it's calculated


admin.site.register(Category, CategoryAdmin)
admin.site.register(Product, ProductAdmin)