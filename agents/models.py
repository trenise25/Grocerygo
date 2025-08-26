from django.db import models
from django.contrib.auth.models import User
from orders.models import Order


class Agent(models.Model):
    VEHICLE_CHOICES = (
        ("BIKE", "Bike"),
        ("SCOOTER", "Scooter"),
        ("CAR", "Car"),
        ("VAN", "Van"),
    )

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="agent_profile")
    phone = models.CharField(max_length=15, blank=True)
    vehicle_type = models.CharField(max_length=10, choices=VEHICLE_CHOICES, default="BIKE")
    is_active = models.BooleanField(default=True)
    available_from = models.TimeField(null=True, blank=True)
    available_to = models.TimeField(null=True, blank=True)
    service_area = models.CharField(max_length=120, blank=True)

    def __str__(self):
        return f"Agent {self.user.get_full_name() or self.user.username}"


class DeliveryAssignment(models.Model):
    STATUS_CHOICES = (
        ("ASSIGNED", "Assigned"),
        ("ACCEPTED", "Accepted"),
        ("PICKED_UP", "Picked Up"),
        ("DELIVERED", "Delivered"),
        ("CANCELLED", "Cancelled"),
    )

    agent = models.ForeignKey(Agent, on_delete=models.CASCADE, related_name="assignments")
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="deliveries")
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="ASSIGNED")
    scheduled_time = models.DateTimeField(null=True, blank=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    picked_up_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Delivery for Order #{self.order.order_number} - {self.get_status_display()}"
