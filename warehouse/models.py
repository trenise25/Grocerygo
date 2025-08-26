# warehouse/models.py

from django.db import models
from store.models import Product

class Warehouse(models.Model):
    name = models.CharField(max_length=100, unique=True, help_text="e.g., Mumbai Central Warehouse")
    address = models.TextField()
    is_central = models.BooleanField(default=False, help_text="Is this a central distribution hub?")

    def __str__(self):
        return self.name

class StorageLocation(models.Model):
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name='locations')
    zone = models.CharField(max_length=50, help_text="e.g., A, B, C")
    shelf = models.CharField(max_length=50, help_text="e.g., 101, 102")
    bin = models.CharField(max_length=50, help_text="e.g., 01, 02")

    class Meta:
        unique_together = ('warehouse', 'zone', 'shelf', 'bin')

    def __str__(self):
        return f"{self.warehouse.name} - Zone {self.zone}, Shelf {self.shelf}, Bin {self.bin}"

class WarehouseInventory(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='inventory')
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE)
    location = models.ForeignKey(StorageLocation, on_delete=models.SET_NULL, null=True, blank=True)
    quantity = models.PositiveIntegerField(default=0)
    sku = models.CharField(max_length=100, unique=True, blank=True, null=True, help_text="Stock Keeping Unit")
    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('product', 'warehouse')
        verbose_name_plural = 'Warehouse Inventories'

    def __str__(self):
        return f"{self.product.name} at {self.warehouse.name} ({self.quantity} units)"