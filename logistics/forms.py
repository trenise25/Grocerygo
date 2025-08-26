from django import forms
from .models import Shipment

class ShipmentForm(forms.ModelForm):
    class Meta:
        model = Shipment
        fields = [
            'tracking_id', 'shipment_type', 'logistics_partner', 'route',
            'vendor', 'order', 'shipped_date', 'expected_delivery_date'
        ]
        widgets = {
            'shipped_date': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'expected_delivery_date': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }

