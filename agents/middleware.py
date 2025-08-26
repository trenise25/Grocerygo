from django.shortcuts import redirect
from django.urls import reverse
from django.utils.deprecation import MiddlewareMixin

from .models import Agent


class AgentOnlyAccessMiddleware(MiddlewareMixin):
    """
    If a logged-in user is a delivery agent, restrict access to non-agent pages.
    Allow agent URLs, authentication/account URLs, admin logout, static, and media.
    Everything else will redirect to the agent dashboard.
    """

    def process_request(self, request):
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            return None

        if not Agent.objects.filter(user=user).exists():
            return None

        path = request.path or "/"
        allowed_prefixes = (
            "/agent/",             # agent portal
            "/delivery/",          # delivery app alias/namespace
            "/accounts/",          # auth/account management
            "/admin/logout/",      # allow admin logout
            "/warehouse/",         # allow viewing shipments to claim
            "/static/",            # static files
            "/media/",             # media files
        )

        if path in ("/agent/", "/delivery/") or path.startswith(allowed_prefixes):
            return None

        # Redirect agents to Delivery (Agents) dashboard by default
        return redirect(reverse("delivery:dashboard"))
