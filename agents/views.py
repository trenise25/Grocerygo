from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.contrib import messages
from django.db.models import Count, Q
from datetime import datetime, timedelta

from .models import Agent, DeliveryAssignment
from orders.models import Order
from logistics.models import Shipment
from warehouse.models import Warehouse


def agent_required(view_func):
    @login_required
    def _wrapped(request, *args, **kwargs):
        try:
            agent = Agent.objects.get(user=request.user)
        except Agent.DoesNotExist:
            # User is authenticated but not an agent; avoid redirect loop to login
            return redirect('home')
        request.agent = agent
        return view_func(request, *args, **kwargs)
    return _wrapped


@login_required
def post_login_redirect(request):
    # If this user is an agent, take them to agent dashboard
    if Agent.objects.filter(user=request.user).exists():
        return redirect('agents:dashboard')
    return redirect('home')


@agent_required
def dashboard(request):
    agent = request.agent
    # Show upcoming/active assignments
    active_statuses = ['ASSIGNED', 'ACCEPTED', 'PICKED_UP']
    assignments = (
        DeliveryAssignment.objects
        .filter(agent=agent, status__in=active_statuses)
        .select_related('order')
        .order_by('scheduled_time', '-created_at')[:20]
    )
    upcoming = (
        DeliveryAssignment.objects
        .filter(agent=agent, status__in=active_statuses, scheduled_time__isnull=False, scheduled_time__gte=timezone.now())
        .select_related('order')
        .order_by('scheduled_time')[:20]
    )
    # Orders that are placed but have no DeliveryAssignment yet
    unassigned_orders = (
        Order.objects
        .filter(is_ordered=True, deliveries__isnull=True)
        .order_by('-created_at')[:20]
    )
    # Available agents for manual assignment (active agents) + load indicator
    agents_list = (
        Agent.objects.filter(is_active=True)
        .select_related('user')
        .annotate(active_count=Count('assignments', filter=~Q(assignments__status='DELIVERED')))
        .order_by('user__first_name', 'user__username')
    )

    # KPI calculations for today
    today = timezone.localdate()
    tz = timezone.get_current_timezone()
    today_start = timezone.make_aware(datetime.combine(today, datetime.min.time()), tz)
    tomorrow_start = today_start + timedelta(days=1)

    today_assigned = DeliveryAssignment.objects.filter(created_at__gte=today_start, created_at__lt=tomorrow_start).count()
    today_delivered_qs = DeliveryAssignment.objects.filter(
        status='DELIVERED', completed_at__gte=today_start, completed_at__lt=tomorrow_start
    ).select_related('agent', 'order')
    today_delivered = today_delivered_qs.count()

    # On-time rate (delivered today with a schedule)
    scheduled_deliveries = [a for a in today_delivered_qs if a.scheduled_time]
    on_time_count = sum(1 for a in scheduled_deliveries if a.completed_at and a.completed_at <= a.scheduled_time)
    on_time_rate = 0
    if scheduled_deliveries:
        on_time_rate = int(round(on_time_count * 100 / len(scheduled_deliveries)))

    # Average delivery time in minutes (completed today)
    durations = []
    for a in today_delivered_qs:
        start_dt = a.picked_up_at or a.accepted_at or a.created_at
        end_dt = a.completed_at
        if start_dt and end_dt and end_dt >= start_dt:
            durations.append((end_dt - start_dt).total_seconds() / 60.0)
    avg_delivery_minutes = int(round(sum(durations) / len(durations))) if durations else 0
    completed_count = DeliveryAssignment.objects.filter(agent=agent, status='DELIVERED').count()
    pending_count = DeliveryAssignment.objects.exclude(status='DELIVERED').filter(agent=agent).count()
    # Local warehouses (mini hubs)
    local_warehouses = list(Warehouse.objects.filter(is_central=False).order_by('name')[:8])
    if not local_warehouses:
        # Fallback: show central or any warehouses so the panel is useful
        local_warehouses = list(Warehouse.objects.order_by('name')[:8])
    return render(request, 'agents/dashboard.html', {
        'agent': agent,
        'assignments': assignments,
        'upcoming': upcoming,
        'unassigned_orders': unassigned_orders,
        'agents_list': agents_list,
        'today_assigned': today_assigned,
        'today_delivered': today_delivered,
        'on_time_rate': on_time_rate,
        'avg_delivery_minutes': avg_delivery_minutes,
        'completed_count': completed_count,
        'pending_count': pending_count,
        'local_warehouses': local_warehouses,
        'now': timezone.now(),
    })


@agent_required
def active_delivery(request, assignment_id):
    agent = request.agent
    assignment = get_object_or_404(DeliveryAssignment, id=assignment_id, agent=agent)
    shipment = Shipment.objects.filter(order=assignment.order).first()
    return render(request, 'agents/active_delivery.html', {
        'agent': agent,
        'assignment': assignment,
        'shipment': shipment,
    })


@agent_required
def history(request):
    agent = request.agent
    completed = DeliveryAssignment.objects.filter(agent=agent, status='DELIVERED').select_related('order')
    return render(request, 'agents/history.html', {
        'agent': agent,
        'completed': completed,
    })


@agent_required
def profile(request):
    agent = request.agent
    if request.method == 'POST':
        agent.phone = request.POST.get('phone', agent.phone)
        agent.vehicle_type = request.POST.get('vehicle_type', agent.vehicle_type)
        af = request.POST.get('available_from')
        at = request.POST.get('available_to')
        if af:
            try:
                agent.available_from = datetime.strptime(af, '%H:%M').time()
            except ValueError:
                messages.error(request, 'Invalid Available From time. Use HH:MM.')
        if at:
            try:
                agent.available_to = datetime.strptime(at, '%H:%M').time()
            except ValueError:
                messages.error(request, 'Invalid Available To time. Use HH:MM.')
        agent.service_area = request.POST.get('service_area', agent.service_area)
        agent.save()
        messages.success(request, 'Profile updated.')
        return redirect('agents:profile')
    return render(request, 'agents/profile.html', {'agent': agent})


@agent_required
def accept_assignment(request, assignment_id):
    assignment = get_object_or_404(DeliveryAssignment, id=assignment_id, agent=request.agent)
    if assignment.status == 'ASSIGNED':
        assignment.status = 'ACCEPTED'
        assignment.accepted_at = timezone.now()
        assignment.save(update_fields=['status', 'accepted_at'])
        messages.success(request, 'Assignment accepted.')
    return redirect('agents:active_delivery', assignment_id=assignment.id)


@agent_required
def complete_assignment(request, assignment_id):
    assignment = get_object_or_404(DeliveryAssignment, id=assignment_id, agent=request.agent)
    if assignment.status in ['ACCEPTED', 'PICKED_UP']:
        assignment.status = 'DELIVERED'
        assignment.completed_at = timezone.now()
        assignment.save(update_fields=['status', 'completed_at'])
        # Optionally update order status
        order = assignment.order
        if order and hasattr(order, 'status') and order.status != 'Completed':
            order.status = 'Completed'
            order.save(update_fields=['status'])
        messages.success(request, 'Delivery marked as completed.')
    return redirect('logistics:dashboard')


@agent_required
def pick_up_assignment(request, assignment_id):
    assignment = get_object_or_404(DeliveryAssignment, id=assignment_id, agent=request.agent)
    if assignment.status in ['ACCEPTED', 'ASSIGNED']:
        assignment.status = 'PICKED_UP'
        assignment.picked_up_at = timezone.now()
        assignment.save(update_fields=['status', 'picked_up_at'])
        messages.success(request, 'Package picked up. Proceed to deliver.')
    return redirect('agents:active_delivery', assignment_id=assignment.id)


@agent_required
def assign_to_me(request, order_id: int):
    # Only allow POST to avoid accidental claims via link prefetching
    if request.method != 'POST':
        return redirect('delivery:dashboard')

    agent = request.agent
    order = get_object_or_404(Order, id=order_id)

    # Create or reassign the delivery assignment for this order
    assignment = DeliveryAssignment.objects.filter(order=order).order_by('-created_at').first()
    if assignment:
        assignment.agent = agent
        # Keep status if already in progress; else ensure at least ASSIGNED
        if assignment.status not in ['ACCEPTED', 'PICKED_UP', 'DELIVERED']:
            assignment.status = 'ASSIGNED'
        if not assignment.scheduled_time:
            assignment.scheduled_time = timezone.now()
        assignment.save()
        messages.success(request, f'Order #{order.order_number} assigned to you.')
    else:
        DeliveryAssignment.objects.create(
            agent=agent,
            order=order,
            status='ASSIGNED',
            scheduled_time=timezone.now(),
        )
        messages.success(request, f'Order #{order.order_number} assigned to you.')

    # Redirect back to referring page if available, else to Delivery dashboard
    next_url = request.META.get('HTTP_REFERER') or ''
    if next_url:
        return redirect(next_url)
    return redirect('delivery:dashboard')


@agent_required
def assign_order(request, order_id: int):
    # Assign the specified order to a chosen agent with optional schedule
    if request.method != 'POST':
        return redirect('delivery:dashboard')

    order = get_object_or_404(Order, id=order_id)

    # Read form inputs
    try:
        agent_id = int(request.POST.get('agent_id') or '0')
    except ValueError:
        agent_id = 0
    schedule_str = (request.POST.get('scheduled_time') or '').strip()

    # Validate agent
    agent = get_object_or_404(Agent, id=agent_id, is_active=True)

    # Parse schedule (HTML datetime-local => 'YYYY-MM-DDTHH:MM')
    scheduled_time = None
    if schedule_str:
        try:
            # Try strict format first
            dt = datetime.strptime(schedule_str, '%Y-%m-%dT%H:%M')
        except ValueError:
            try:
                dt = datetime.fromisoformat(schedule_str)
            except Exception:
                dt = None
        if dt is not None:
            if timezone.is_naive(dt):
                scheduled_time = timezone.make_aware(dt, timezone.get_current_timezone())
            else:
                scheduled_time = dt

    # Create or update assignment for this order
    assignment = DeliveryAssignment.objects.filter(order=order).order_by('-created_at').first()
    if assignment:
        # If already delivered, create a new one (edge case), else reassign
        if assignment.status == 'DELIVERED':
            assignment = DeliveryAssignment.objects.create(
                agent=agent,
                order=order,
                status='ASSIGNED',
                scheduled_time=scheduled_time or timezone.now(),
            )
        else:
            assignment.agent = agent
            if assignment.status not in ['ACCEPTED', 'PICKED_UP']:
                assignment.status = 'ASSIGNED'
            if scheduled_time:
                assignment.scheduled_time = scheduled_time
            elif not assignment.scheduled_time:
                assignment.scheduled_time = timezone.now()
            assignment.save()
    else:
        assignment = DeliveryAssignment.objects.create(
            agent=agent,
            order=order,
            status='ASSIGNED',
            scheduled_time=scheduled_time or timezone.now(),
        )

    messages.success(request, f'Order #{order.order_number} assigned to {agent.user.get_full_name() or agent.user.username}.')
    # Redirect back
    next_url = request.META.get('HTTP_REFERER') or ''
    if next_url:
        return redirect(next_url)
    return redirect('delivery:dashboard')
