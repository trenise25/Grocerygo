from allauth.account.adapter import DefaultAccountAdapter
from django.urls import reverse


class CustomAccountAdapter(DefaultAccountAdapter):
    def get_next_redirect_url(self, request):
        """
        If the logged-in user is in the Warehouse group, ignore any ?next=
        to ensure we send them to the Warehouse dashboard.
        Otherwise, use default behavior (respect ?next= when safe).
        """
        user = getattr(request, 'user', None)
        try:
            # Force ignoring ?next= when these specific usernames log in
            name = (getattr(user, 'username', '') or '').strip().lower() if user else ''
            if user and user.is_authenticated and name in ('wearhouse', 'warehouse', 'delivery'):
                return None
            if user and user.is_authenticated and user.groups.filter(name__icontains='warehouse').exists():
                return None
        except Exception:
            pass
        return super().get_next_redirect_url(request)
    def get_signup_redirect_url(self, request):
        """After signup, direct vendor signups to onboarding."""
        user = getattr(request, 'user', None)
        role = request.session.pop('signup_role', None)
        if user and user.is_authenticated and role == 'vendor':
            try:
                from vendors.models import Vendor
            except Exception:
                Vendor = None
            if Vendor and not Vendor.objects.filter(user=user).exists():
                return reverse('vendors:onboard')
        # Fallback to normal behavior (will call get_login_redirect_url)
        return super().get_signup_redirect_url(request)
    def get_login_redirect_url(self, request):
        user = getattr(request, 'user', None)
        if not user or not user.is_authenticated:
            return super().get_login_redirect_url(request)

        # Special-case usernames
        try:
            name = (getattr(user, 'username', '') or '').strip().lower()
            if name in ('wearhouse', 'warehouse'):
                return reverse('warehouse:dashboard')
            if name == 'delivery':
                # Ensure a Delivery Agent profile exists
                try:
                    from agents.models import Agent
                    Agent.objects.get_or_create(user=user)
                except Exception:
                    pass
                return reverse('delivery:dashboard')
        except Exception:
            pass

        # Import lazily to avoid circular imports at module import time
        try:
            from agents.models import Agent
        except Exception:
            Agent = None
        try:
            from vendors.models import Vendor
        except Exception:
            Vendor = None

        # Prefer Delivery App if the user is a delivery agent
        if Agent and Agent.objects.filter(user=user).exists():
            return reverse('delivery:dashboard')

        # Warehouse users (by Group membership) go to Warehouse dashboard
        try:
            if user.groups.filter(name__icontains='warehouse').exists():
                return reverse('warehouse:dashboard')
        except Exception:
            pass

        # Else, vendor portal if the user is a vendor
        if Vendor and Vendor.objects.filter(user=user).exists():
            return reverse('vendors:dashboard')

        # If user just signed up and selected vendor but hasn't onboarded yet
        role = request.session.pop('signup_role', None)
        if role == 'vendor':
            return reverse('vendors:onboard')

        # Fallback to default behavior / settings
        return super().get_login_redirect_url(request)
