from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.contrib import messages
from datetime import timedelta
from django.db.models import Sum
from orders.models import Order, OrderItem
from store.models import Product
from logistics.models import Shipment
from .models import Address, Notification
from .forms import UserProfileForm
from agents.models import DeliveryAssignment
from django.urls import reverse, NoReverseMatch
from django.http import HttpResponse

@login_required(login_url='account_login')
def order_history(request):
    orders = (
        Order.objects
        .filter(user=request.user, is_ordered=True)
        .annotate(item_count=Sum('orderitem__quantity'))
        .order_by('-created_at')
    )
    context = {'orders': orders}
    return render(request, 'accounts/order_history.html', context)

@login_required(login_url='account_login')
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    order_items = OrderItem.objects.filter(order=order)
    
    shipment = None
    try:
        shipment = Shipment.objects.prefetch_related('statuses', 'route__checkpoints').get(order=order)
    except Shipment.DoesNotExist:
        pass

    # Define order status steps for progress UI
    status_steps = [
        {'code': 'PLACED', 'label': 'Placed'},
        {'code': 'PACKED', 'label': 'Packed'},
        {'code': 'SHIPPED', 'label': 'Shipped'},
        {'code': 'OUT_FOR_DELIVERY', 'label': 'Out for Delivery'},
        {'code': 'DELIVERED', 'label': 'Delivered'},
    ]
    # Map current order.status to 1-based index for easy comparisons in template
    current_step_index = 1
    for idx, step in enumerate(status_steps, start=1):
        if step['code'] == order.status:
            current_step_index = idx
            break

    context = {
        'order': order,
        'order_items': order_items,
        'shipment': shipment,
        'status_steps': status_steps,
        'current_step_index': current_step_index,
    }
    return render(request, 'accounts/order_detail.html', context)

@login_required(login_url='account_login')
def favorites_list(request):
    favorite_products = request.user.favorite_products.all()
    context = {'favorite_products': favorite_products}
    return render(request, 'accounts/favorites.html', context)

@login_required(login_url='account_login')
def add_or_remove_favorite(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    if product in request.user.favorite_products.all():
        request.user.favorite_products.remove(product)
    else:
        request.user.favorite_products.add(product)
    return redirect(request.META.get('HTTP_REFERER', 'home'))

@login_required(login_url='account_login')
def my_addresses(request):
    addresses = Address.objects.filter(user=request.user)
    context = {'addresses': addresses}
    return render(request, 'accounts/my_addresses.html', context)

@login_required(login_url='account_login')
def add_address(request):
    if request.method == 'POST':
        Address.objects.create(
            user=request.user,
            first_name=request.POST['first_name'],
            last_name=request.POST['last_name'],
            phone=request.POST['phone'],
            email=request.POST['email'],
            address_line_1=request.POST['address_line_1'],
            address_line_2=request.POST.get('address_line_2', ''),
            city=request.POST['city'],
            state=request.POST['state'],
            country=request.POST['country'],
        )
        return redirect('accounts:my_addresses')
    return render(request, 'accounts/add_address.html')

@login_required(login_url='account_login')
def notifications_list(request):
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'accounts/notifications.html', {'notifications': notifications})

@login_required(login_url='account_login')
def mark_notification_read(request, notification_id):
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)
    notification.is_read = True
    notification.save()
    return redirect('accounts:notifications_list')

@login_required(login_url='account_login')
def delete_address(request, address_id):
    address = get_object_or_404(Address, id=address_id, user=request.user)
    address.delete()
    return redirect('accounts:my_addresses')

@login_required(login_url='account_login')
def profile(request):
    """
    User profile dashboard showing account info, recent orders, and default address.
    Handles both viewing and updating profile information.
    """
    user = request.user
    # Handle inline profile edits for basic fields
    if request.method == 'POST':
        user_form = UserProfileForm(request.POST, instance=user)
        if user_form.is_valid():
            user_form.save()
            messages.success(request, 'Your profile was successfully updated!')
            return redirect('accounts:profile')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        user_form = UserProfileForm(instance=user)
    
    # Get user's recent orders (last 5)
    recent_orders = Order.objects.filter(user=user, is_ordered=True).order_by('-created_at')[:5]
    
    # Get user's default address
    default_address = Address.objects.filter(user=user, is_default=True).first()
    
    # If no default address, get the most recently added address
    if not default_address:
        default_address = Address.objects.filter(user=user).order_by('-id').first()
    
    # Get unread notifications count for the navbar
    unread_count = Notification.objects.filter(user=user, is_read=False).count()
    
    context = {
        'recent_orders': recent_orders,
        'default_address': default_address,
        'unread_count': unread_count,
        'user_form': user_form,
    }
    
    return render(request, 'accounts/profile.html', context)


@login_required(login_url='account_login')
def edit_profile(request):
    """Separate page for editing basic user profile fields"""
    user = request.user
    if request.method == 'POST':
        user_form = UserProfileForm(request.POST, instance=user)
        if user_form.is_valid():
            user_form.save()
            messages.success(request, 'Your profile was successfully updated!')
            return redirect('accounts:profile')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        user_form = UserProfileForm(instance=user)

    # Unread notifications for sidebar badge
    unread_count = Notification.objects.filter(user=user, is_read=False).count()

    return render(request, 'accounts/edit_profile.html', {
        'user_form': user_form,
        'unread_count': unread_count,
    })


@login_required(login_url='account_login')
def admin_control_panel(request):
    """Superuser-only Control Panel with KPIs and a 7-day orders chart."""
    # Allow access to superusers, members of the 'Admin' group, or users with relevant view perms
    is_admin_group = request.user.groups.filter(name='Admin').exists()
    has_admin_perms = (
        request.user.has_perm('auth.view_user') or
        request.user.has_perm('auth.view_group') or
        request.user.has_perm('auth.view_permission') or
        request.user.has_perm('payments.view_loghistorymodel')
    )
    if not (request.user.is_superuser or is_admin_group or has_admin_perms):
        messages.error(request, 'You do not have permission to access the Admin Control Panel.')
        return redirect('home')

    today = timezone.localdate()
    # KPIs
    orders_today = Order.objects.filter(is_ordered=True, created_at__date=today).count()
    active_users_today = (
        Order.objects.filter(is_ordered=True, created_at__date=today)
        .values('user').distinct().count()
    )
    deliveries_in_progress = DeliveryAssignment.objects.filter(
        status__in=['ASSIGNED', 'ACCEPTED', 'PICKED_UP']
    ).count()

    # 7-day Orders trend (counts)
    labels = []
    data = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        labels.append(day.strftime('%b %d'))
        data.append(
            Order.objects.filter(is_ordered=True, created_at__date=day).count()
        )

    # Optional admin logs URL (may not be registered on some setups)
    try:
        admin_logs_url = reverse('admin:admin_logentry_changelist')
    except NoReverseMatch:
        admin_logs_url = None

    context = {
        'orders_today': orders_today,
        'active_users_today': active_users_today,
        'deliveries_in_progress': deliveries_in_progress,
        'chart_labels': labels,
        'chart_data': data,
        'admin_logs_url': admin_logs_url,
    }
    return render(request, 'accounts/admin_control_panel.html', context)


@login_required(login_url='account_login')
def order_invoice(request, order_id):
    """HTML invoice preview for an order belonging to the current user."""
    order = get_object_or_404(Order, id=order_id, user=request.user)
    order_items = OrderItem.objects.filter(order=order)
    subtotal = sum([it.quantity * float(it.product_price) for it in order_items])
    context = {
        'order': order,
        'order_items': order_items,
        'subtotal': subtotal,
    }
    return render(request, 'accounts/invoice.html', context)


@login_required(login_url='account_login')
def order_invoice_pdf(request, order_id):
    """Generate and download a PDF invoice for the user's order using ReportLab."""
    order = get_object_or_404(Order, id=order_id, user=request.user)
    order_items = OrderItem.objects.filter(order=order)

    # Lazy import to avoid app startup failures if reportlab isn't installed yet
    try:
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.units import inch
    except Exception:
        messages.error(request, 'PDF generation library is not installed. Showing HTML invoice instead.')
        return redirect('accounts:order_invoice', order_id=order.id)

    # Create the HTTP response with PDF headers
    response = HttpResponse(content_type='application/pdf')
    filename = f"invoice-{order.order_number}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    # Initialize PDF canvas
    c = canvas.Canvas(response, pagesize=letter)
    width, height = letter

    # Margins
    left = 0.75 * inch
    right = width - 0.75 * inch
    top = height - 0.75 * inch
    y = top

    # Header
    c.setFont("Helvetica-Bold", 16)
    c.drawString(left, y, "GroceryGo Invoice")
    c.setFont("Helvetica", 10)
    y -= 18
    c.drawString(left, y, f"Order #: {order.order_number}")
    y -= 14
    c.drawString(left, y, f"Date: {order.created_at.strftime('%b %d, %Y %I:%M %p')}")

    # Bill To
    y -= 24
    c.setFont("Helvetica-Bold", 12)
    c.drawString(left, y, "Bill To")
    c.setFont("Helvetica", 10)
    y -= 14
    c.drawString(left, y, f"{order.first_name} {order.last_name}")
    y -= 12
    c.drawString(left, y, f"{order.address_line_1}")
    if order.address_line_2:
        y -= 12
        c.drawString(left, y, f"{order.address_line_2}")
    y -= 12
    c.drawString(left, y, f"{order.city}, {order.state}, {order.country}")
    y -= 12
    c.drawString(left, y, f"Phone: {order.phone}  Email: {order.email}")

    # Table header
    y -= 24
    c.setFont("Helvetica-Bold", 11)
    c.drawString(left, y, "Item")
    c.drawString(right - 3.25 * inch, y, "Qty")
    c.drawString(right - 2.25 * inch, y, "Price")
    c.drawString(right - 1.00 * inch, y, "Total")
    y -= 12
    c.line(left, y, right, y)
    y -= 8

    # Table rows
    c.setFont("Helvetica", 10)
    subtotal = 0.0
    for it in order_items:
        line_total = it.quantity * float(it.product_price)
        subtotal += line_total
        # Wrap product name to reasonable width
        name = it.product.name
        max_name_width = right - (3.5 * inch) - left
        # Simple truncation for long names
        while c.stringWidth(name, "Helvetica", 10) > max_name_width and len(name) > 3:
            name = name[:-4] + '…'
        if y < 1.25 * inch:
            c.showPage()
            c.setFont("Helvetica", 10)
            y = top - 40
        c.drawString(left, y, name)
        c.drawRightString(right - 2.9 * inch, y, str(it.quantity))
        c.drawRightString(right - 1.9 * inch, y, f"${it.product_price:.2f}")
        c.drawRightString(right, y, f"${line_total:.2f}")
        y -= 14

    # Summary
    if y < 1.5 * inch:
        c.showPage()
        y = top
    c.setFont("Helvetica-Bold", 11)
    c.drawRightString(right - 1.2 * inch, y, "Subtotal:")
    c.setFont("Helvetica", 11)
    c.drawRightString(right, y, f"${subtotal:.2f}")
    y -= 16
    c.setFont("Helvetica-Bold", 11)
    c.drawRightString(right - 1.2 * inch, y, "Tax:")
    c.setFont("Helvetica", 11)
    c.drawRightString(right, y, f"${float(order.tax):.2f}")
    y -= 16
    c.setFont("Helvetica-Bold", 12)
    c.drawRightString(right - 1.2 * inch, y, "Total:")
    c.setFont("Helvetica-Bold", 12)
    c.drawRightString(right, y, f"${float(order.order_total):.2f}")

    # Footer
    y -= 30
    c.setFont("Helvetica", 9)
    c.drawString(left, y, "Thank you for shopping with GroceryGo!")

    c.showPage()
    c.save()
    return response
