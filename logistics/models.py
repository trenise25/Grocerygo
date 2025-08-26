from django.db import models
from orders.models import Order
from vendors.models import Vendor

class LogisticsPartner(models.Model):
    name = models.CharField(max_length=100)
    contact_person = models.CharField(max_length=100)
    phone = models.CharField(max_length=15, unique=True)
    email = models.EmailField(max_length=100, unique=True)
    tracking_url_template = models.URLField(blank=True, help_text="e.g., https://tracking.example.com/?id={tracking_id}")

    def __str__(self):
        return self.name

class Route(models.Model):
    name = models.CharField(max_length=100, unique=True, help_text="e.g., South Mumbai Express Route")
    region = models.CharField(max_length=100, help_text="e.g., Mumbai Metropolitan Region")
    is_active = models.BooleanField(default=True)
    daily_capacity = models.PositiveIntegerField(null=True, blank=True, help_text="Optional: planned daily shipment capacity")

    def __str__(self):
        return self.name

class Checkpoint(models.Model):
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name='checkpoints')
    name = models.CharField(max_length=100, help_text="e.g., Vashi Hub")
    order = models.PositiveIntegerField(help_text="The order of this checkpoint in the route (1, 2, 3, etc.)")

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.route.name} - Step {self.order}: {self.name}"

class Shipment(models.Model):
    SHIPMENT_TYPE_CHOICES = (
        ('INBOUND', 'Inbound (Vendor to Warehouse)'),
        ('OUTBOUND', 'Outbound (Warehouse to Customer)'),
    )
    
    order = models.OneToOneField(Order, on_delete=models.CASCADE, null=True, blank=True)
    vendor = models.ForeignKey(Vendor, on_delete=models.SET_NULL, null=True, blank=True)
    # Optional warehouse scoping
    source_warehouse = models.ForeignKey('warehouse.Warehouse', on_delete=models.SET_NULL, null=True, blank=True, related_name='shipments_as_source')
    destination_warehouse = models.ForeignKey('warehouse.Warehouse', on_delete=models.SET_NULL, null=True, blank=True, related_name='shipments_as_destination')
    logistics_partner = models.ForeignKey(LogisticsPartner, on_delete=models.SET_NULL, null=True)
    route = models.ForeignKey(Route, on_delete=models.SET_NULL, null=True, blank=True) 
    tracking_id = models.CharField(max_length=100, unique=True)
    shipment_type = models.CharField(max_length=10, choices=SHIPMENT_TYPE_CHOICES)
    shipped_date = models.DateTimeField(null=True, blank=True)
    expected_delivery_date = models.DateTimeField(null=True, blank=True)
    actual_delivery_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Shipment {self.tracking_id}"

class ShipmentStatus(models.Model):
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('IN_TRANSIT', 'In Transit'),
        ('REACHED_CHECKPOINT', 'Reached Checkpoint'),
        ('OUT_FOR_DELIVERY', 'Out for Delivery'),
        ('DELIVERED', 'Delivered'),
    )
    
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE, related_name='statuses')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    location = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Shipment Statuses'
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.shipment.tracking_id} - {self.get_status_display()}"

class Vehicle(models.Model):
    name = models.CharField(max_length=100)
    plate_number = models.CharField(max_length=50, blank=True)
    capacity_units = models.PositiveIntegerField(null=True, blank=True, help_text="Abstract capacity in shipment units")
    is_active = models.BooleanField(default=True)
    current_route = models.ForeignKey(Route, on_delete=models.SET_NULL, null=True, blank=True, related_name='vehicles')

    def __str__(self):
        return self.name

class Driver(models.Model):
    AVAILABILITY_CHOICES = (
        ('AVAILABLE', 'Available'),
        ('ON_ROUTE', 'On Route'),
        ('OFF_DUTY', 'Off Duty'),
    )
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)
    availability_status = models.CharField(max_length=20, choices=AVAILABILITY_CHOICES, default='AVAILABLE')
    vehicle = models.ForeignKey(Vehicle, on_delete=models.SET_NULL, null=True, blank=True, related_name='drivers')

    def __str__(self):
        return self.name