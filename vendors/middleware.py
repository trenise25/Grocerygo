from django.shortcuts import redirect
from django.urls import reverse
from django.utils.deprecation import MiddlewareMixin
from vendors.models import Vendor


class VendorOnlyAccessMiddleware(MiddlewareMixin):
    """
    If a logged-in user is a vendor, restrict access to non-vendor pages.
    Allow vendor URLs, authentication/account URLs, admin (optional), and static/media.
    Everything else will redirect to the vendor dashboard.
    """

    def process_request(self, request):
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            return None

        # If not a vendor, do nothing
        if not Vendor.objects.filter(user=user).exists():
            return None

        # If the user is ALSO an agent, do not restrict here to avoid redirect loops
        try:
            from agents.models import Agent
        except Exception:
            Agent = None
        if Agent and Agent.objects.filter(user=user).exists():
            return None

        path = request.path or "/"

        # Whitelist prefixes that vendors can access without redirect
        allowed_prefixes = [
            "/vendor/",             # vendor portal
            "/accounts/",           # auth/account management (allauth)
            "/admin/logout/",       # allow admin logout just in case
            "/static/",             # static files
            "/media/",              # media files
        ]

        # If the vendor user is also in the Warehouse group, allow warehouse portal
        try:
            if user.groups.filter(name__icontains="warehouse").exists():
                allowed_prefixes.append("/warehouse/")
        except Exception:
            pass

        # Also allow the exact root of /vendor/ (dashboard is at /vendor/)
        if path == "/vendor/" or any(path.startswith(p) for p in allowed_prefixes):
            return None

        # Redirect any other URL to vendor dashboard
        return redirect(reverse("vendors:dashboard"))
