from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from django.http import HttpRequest

from .models import LogisticsPartner, Shipment, ShipmentStatus, Route
from agents.models import DeliveryAssignment, Agent
from .forms import ShipmentForm

# Create your views here.

@login_required
def dashboard(request):
    # High-level stats
    partners_count = LogisticsPartner.objects.count()
    shipments_total = Shipment.objects.count()
    shipments_inbound = Shipment.objects.filter(shipment_type='INBOUND').count()
    shipments_outbound = Shipment.objects.filter(shipment_type='OUTBOUND').count()

    # Essential KPIs
    today = timezone.localdate()
    now = timezone.now()
    shipments_created_today = Shipment.objects.filter(created_at__date=today).count()
    shipments_in_transit = Shipment.objects.filter(shipped_date__isnull=False, actual_delivery_date__isnull=True).count()
    shipments_delivered = Shipment.objects.filter(actual_delivery_date__isnull=False).count()
    shipments_delayed = Shipment.objects.filter(actual_delivery_date__isnull=True, expected_delivery_date__lt=now).count()

    # Recent shipments
    recent_shipments = (
        Shipment.objects.select_related('logistics_partner', 'route', 'vendor', 'order')
        .order_by('-created_at')[:10]
    )

    # Aging shipments (shipped > 48h ago and not delivered)
    forty_eight_hours_ago = now - timedelta(hours=48)
    aging_shipments = (
        Shipment.objects.select_related('logistics_partner', 'route', 'vendor', 'order')
        .filter(shipped_date__isnull=False, actual_delivery_date__isnull=True, shipped_date__lt=forty_eight_hours_ago)
        .order_by('shipped_date')[:10]
    )

    # Upcoming deliveries (next 48h, not delivered)
    upcoming_deliveries = (
        Shipment.objects.select_related('logistics_partner', 'route', 'vendor', 'order')
        .filter(actual_delivery_date__isnull=True, expected_delivery_date__gte=now, expected_delivery_date__lte=now + timedelta(days=2))
        .order_by('expected_delivery_date')[:10]
    )

    # Recent status updates (activity feed)
    recent_status_updates = (
        ShipmentStatus.objects.select_related('shipment')
        .order_by('-timestamp')[:10]
    )

    # Route utilization: compare shipments expected today vs route daily_capacity
    route_utilization = []
    for r in Route.objects.filter(is_active=True).order_by('name'):
        cap = r.daily_capacity or 0
        planned = Shipment.objects.filter(
            route=r,
            actual_delivery_date__isnull=True,
            expected_delivery_date__date=today,
        ).count()
        pct = (planned / cap * 100.0) if cap else None
        route_utilization.append({
            'route': r,
            'capacity': cap,
            'planned': planned,
            'percent': pct,
        })

    # Fleet/driver summaries (availability & capacity planning)
    from .models import Vehicle, Driver  # local import to avoid circulars if any
    vehicles_qs = Vehicle.objects.filter(is_active=True)
    drivers_qs = Driver.objects.filter(is_active=True)
    vehicles_available = vehicles_qs.filter(current_route__isnull=True).count()
    vehicles_on_route = vehicles_qs.filter(current_route__isnull=False).count()
    capacity_available_sum = vehicles_qs.filter(current_route__isnull=True).aggregate(total=Count('capacity_units'))
    # aggregate Count on integer isn't sum; compute manually
    capacity_available = sum(v.capacity_units or 0 for v in vehicles_qs.filter(current_route__isnull=True))
    drivers_available = drivers_qs.filter(availability_status='AVAILABLE').count()
    drivers_on_route = drivers_qs.filter(availability_status='ON_ROUTE').count()

    fleet_summary = {
        'vehicles_available': vehicles_available,
        'vehicles_on_route': vehicles_on_route,
        'capacity_available': capacity_available,
        'drivers_available': drivers_available,
        'drivers_on_route': drivers_on_route,
        'upcoming_needed': upcoming_deliveries.count() if hasattr(upcoming_deliveries, 'count') else len(upcoming_deliveries),
    }

    context = {
        'partners_count': partners_count,
        'shipments_total': shipments_total,
        'shipments_inbound': shipments_inbound,
        'shipments_outbound': shipments_outbound,
        'shipments_created_today': shipments_created_today,
        'shipments_in_transit': shipments_in_transit,
        'shipments_delivered': shipments_delivered,
        'shipments_delayed': shipments_delayed,
        'recent_shipments': recent_shipments,
        'aging_shipments': aging_shipments,
        'upcoming_deliveries': upcoming_deliveries,
        'recent_status_updates': recent_status_updates,
        'route_utilization': route_utilization,
        'fleet_summary': fleet_summary,
    }
    return render(request, 'logistics/dashboard.html', context)


@login_required
def quick_create_shipment(request: HttpRequest):
    if request.method == 'POST':
        form = ShipmentForm(request.POST)
        if form.is_valid():
            shipment = form.save()
            messages.success(request, f'Shipment {shipment.tracking_id} created.')
            return redirect('logistics:shipment_detail', pk=shipment.pk)
        messages.error(request, 'Please correct the errors below.')
    else:
        form = ShipmentForm()
    return render(request, 'logistics/quick_create_shipment.html', {'form': form})






@login_required
def partners_list(request):
    partners = LogisticsPartner.objects.all().order_by('name')
    return render(request, 'logistics/partners_list.html', {'partners': partners})


@login_required
def shipments_list(request):
    qs = Shipment.objects.select_related('logistics_partner', 'route', 'vendor', 'order')

    shipment_type = request.GET.get('type')
    partner_id = request.GET.get('partner')
    route_id = request.GET.get('route')
    q = request.GET.get('q')

    if shipment_type in ['INBOUND', 'OUTBOUND']:
        qs = qs.filter(shipment_type=shipment_type)
    if partner_id:
        qs = qs.filter(logistics_partner_id=partner_id)
    if route_id:
        qs = qs.filter(route_id=route_id)
    if q:
        qs = qs.filter(Q(tracking_id__icontains=q) | Q(order__order_number__icontains=q))

    shipments = qs.order_by('-created_at')
    partners = LogisticsPartner.objects.all().order_by('name')
    routes = Route.objects.all().order_by('name')

    context = {
        'shipments': shipments,
        'partners': partners,
        'routes': routes,
        'selected_type': shipment_type or '',
        'selected_partner': int(partner_id) if partner_id and partner_id.isdigit() else '',
        'selected_route': int(route_id) if route_id and route_id.isdigit() else '',
        'query': q or '',
    }
    return render(request, 'logistics/shipments_list.html', context)


@login_required
def shipment_detail(request, pk):
    shipment = get_object_or_404(
        Shipment.objects.select_related('logistics_partner', 'route', 'vendor', 'order'),
        pk=pk,
    )
    statuses = shipment.statuses.all()  # ordered by -timestamp via model Meta

    # Build tracking URL if template is configured
    tracking_url = None
    if shipment.logistics_partner and shipment.logistics_partner.tracking_url_template and shipment.tracking_id:
        try:
            tracking_url = shipment.logistics_partner.tracking_url_template.format(tracking_id=shipment.tracking_id)
        except Exception:
            tracking_url = None

    status_choices = ShipmentStatus._meta.get_field('status').choices

    # Permission: staff/superuser, Logistics group member, or assigned agent for this shipment's order
    def can_update_shipment_status(user, shipment_obj):
        if not user.is_authenticated:
            return False
        if user.is_superuser or user.is_staff:
            return True
        # Logistics group members
        try:
            if user.groups.filter(name='Logistics').exists():
                return True
        except Exception:
            pass
        try:
            agent = Agent.objects.get(user=user)
        except Agent.DoesNotExist:
            return False
        if shipment_obj.order_id:
            return DeliveryAssignment.objects.filter(agent=agent, order_id=shipment_obj.order_id).exists()
        return False

    can_update = can_update_shipment_status(request.user, shipment)

    context = {
        'shipment': shipment,
        'statuses': statuses,
        'tracking_url': tracking_url,
        'status_choices': status_choices,
        'can_update': can_update,
    }
    return render(request, 'logistics/shipment_detail.html', context)


@login_required
def shipment_status_add(request, pk):
    shipment = get_object_or_404(Shipment, pk=pk)
    # Enforce permissions
    allowed = False
    if request.user.is_authenticated:
        if request.user.is_superuser or request.user.is_staff:
            allowed = True
        elif request.user.groups.filter(name='Logistics').exists():
            allowed = True
        else:
            try:
                agent = Agent.objects.get(user=request.user)
                if shipment.order_id and DeliveryAssignment.objects.filter(agent=agent, order_id=shipment.order_id).exists():
                    allowed = True
            except Agent.DoesNotExist:
                allowed = False
    if not allowed:
        messages.error(request, 'You do not have permission to add a status update for this shipment.')
        return redirect('logistics:shipment_detail', pk=pk)

    if request.method != 'POST':
        return redirect('logistics:shipment_detail', pk=pk)

    status = request.POST.get('status')
    location = (request.POST.get('location') or '').strip()
    notes = (request.POST.get('notes') or '').strip()

    valid_statuses = [c[0] for c in ShipmentStatus._meta.get_field('status').choices]
    if status not in valid_statuses:
        messages.error(request, 'Invalid status selection.')
        return redirect('logistics:shipment_detail', pk=pk)

    ShipmentStatus.objects.create(
        shipment=shipment,
        status=status,
        location=location,
        notes=notes,
    )
    messages.success(request, 'Status update added.')
    return redirect('logistics:shipment_detail', pk=pk)


@login_required
def routes_list(request):
    routes = Route.objects.all().order_by('name').prefetch_related('checkpoints')
    return render(request, 'logistics/routes_list.html', {'routes': routes})


@login_required
def route_detail(request, pk):
    route = get_object_or_404(Route.objects.prefetch_related('checkpoints'), pk=pk)
    return render(request, 'logistics/route_detail.html', {'route': route})
