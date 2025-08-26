from django.db import models
from cloudinary.models import CloudinaryField
from django.contrib.auth.models import User

class Vendor(models.Model):
    name = models.CharField(max_length=100)
    contact_person = models.CharField(max_length=100)
    phone = models.CharField(max_length=15, unique=True)
    email = models.EmailField(max_length=100, unique=True)
    address = models.TextField()
    gstin = models.CharField(max_length=15, blank=True, help_text="Goods and Services Tax Identification Number")
    created_at = models.DateTimeField(auto_now_add=True)
    # Link to a Django user account that represents this vendor for portal access
    user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="vendor_profile")

    def __str__(self):
        return self.name


class CategorySuggestion(models.Model):
    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    )

    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE, related_name="category_suggestions")
    parent = models.ForeignKey(
        'store.Category', on_delete=models.SET_NULL, null=True, blank=True, related_name='suggested_subcategories'
    )
    name = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("vendor", "parent", "name")

    def __str__(self):
        parent_name = self.parent.name if self.parent else "(root)"
        return f"{self.name} under {parent_name} by {self.vendor.name}"

class Brand(models.Model):
    name = models.CharField(max_length=100, unique=True)
    logo = CloudinaryField('image', blank=True, null=True)
    vendor = models.ForeignKey(
        'Vendor', on_delete=models.SET_NULL, null=True, blank=True, related_name='brands',
        help_text="Leave empty for a global brand visible to all vendors"
    )

    def __str__(self):
        return self.name