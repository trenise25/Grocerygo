from django import forms
from django.db.models import Q
from .models import Vendor, Brand, CategorySuggestion
from store.models import Product


class VendorOnboardingForm(forms.ModelForm):
    class Meta:
        model = Vendor
        fields = [
            "name",
            "contact_person",
            "phone",
            "email",
            "address",
            "gstin",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")
            # Simple placeholders
            placeholders = {
                "name": "Business name",
                "contact_person": "Primary contact person",
                "phone": "Contact phone",
                "email": "Contact email",
                "address": "Business address",
                "gstin": "GSTIN (optional)",
            }
            if field.label is None:
                # set labels explicitly if missing
                field.label = field.name.replace("_", " ").title()
            if field.name in placeholders:
                field.widget.attrs.setdefault("placeholder", placeholders[field.name])


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        # Exclude slug and vendor from direct editing
        fields = [
            "name",
            "description",
            "price",
            "image",
            "category",
            "brand",
            "is_available",
            "stock",
        ]

    def __init__(self, *args, **kwargs):
        vendor = kwargs.pop("vendor", None)
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")
        # Make stock input smaller step UI
        if "stock" in self.fields:
            self.fields["stock"].widget.attrs.setdefault("min", 0)
        # Limit brand choices to global or the vendor's own brands
        if "brand" in self.fields:
            qs = Brand.objects.all()
            if vendor is not None:
                qs = qs.filter(Q(vendor__isnull=True) | Q(vendor=vendor))
            else:
                qs = qs.filter(vendor__isnull=True)
            self.fields["brand"].queryset = qs.order_by("name")


class BrandForm(forms.ModelForm):
    class Meta:
        model = Brand
        fields = ["name", "logo"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")


class CategorySuggestionForm(forms.ModelForm):
    class Meta:
        model = CategorySuggestion
        fields = ["parent", "name"]
        labels = {
            "parent": "Parent Category (optional)",
            "name": "Suggested Subcategory Name",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")
