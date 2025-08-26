from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.contrib.auth.models import User
from .models import Address
from allauth.account.forms import SignupForm

class RegistrationForm(UserCreationForm):
    email = forms.EmailField(max_length=200, help_text='Required')
    
    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name')

    def __init__(self, *args, **kwargs):
        super(RegistrationForm, self).__init__(*args, **kwargs)
        for field in self.fields:
            self.fields[field].widget.attrs['class'] = 'form-control'


class UserProfileForm(forms.ModelForm):
    """Form for updating user profile information"""
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email')
        
    def __init__(self, *args, **kwargs):
        super(UserProfileForm, self).__init__(*args, **kwargs)
        for field in self.fields:
            self.fields[field].widget.attrs.update({'class': 'form-control'})


class RoleSignupForm(SignupForm):
    ROLE_CHOICES = (
        ("customer", "Customer"),
        ("vendor", "Vendor"),
        ("agent", "Agent"),
    )
    role = forms.ChoiceField(choices=ROLE_CHOICES, initial="customer", label="Account Type")

    def save(self, request):
        # First, create the user via allauth
        user = super().save(request)
        role = self.cleaned_data.get("role", "customer")

        # Stash selection for redirect after signup
        if request is not None:
            request.session["signup_role"] = role

        # If agent, create minimal Agent profile
        if role == "agent":
            try:
                from agents.models import Agent
                Agent.objects.get_or_create(user=user)
            except Exception:
                # Fail quietly; user can still use customer features
                pass

        # If vendor, we will onboard after signup to collect required details
        return user


class AddressForm(forms.ModelForm):
    """Form for adding/editing user addresses"""
    class Meta:
        model = Address
        fields = [
            'first_name', 'last_name', 'phone', 'email',
            'address_line_1', 'address_line_2',
            'city', 'state', 'country', 'is_default'
        ]
    
    def __init__(self, *args, **kwargs):
        super(AddressForm, self).__init__(*args, **kwargs)
        for field in self.fields:
            self.fields[field].widget.attrs.update({'class': 'form-control'})