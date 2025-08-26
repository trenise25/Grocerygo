from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from cart.models import Cart, CartItem
from cart.views import _get_cart_id
from .models import Order, OrderItem, DeliveryTimeSlot
from accounts.models import Address
from django.utils import timezone
import datetime
from django.contrib import messages
from django.conf import settings
from twilio.rest import Client

@login_required(login_url='account_login')
def checkout(request):
    try:
        cart = Cart.objects.get(cart_id=_get_cart_id(request))
        cart_items = CartItem.objects.filter(cart=cart, is_active=True)
        if cart_items.count() == 0:
            return redirect('store')
    except Cart.DoesNotExist:
        return redirect('store')

    total = sum(item.product.price * item.quantity for item in cart_items)
    tax = (2 * total) / 100
    grand_total = total + tax
    time_slots = DeliveryTimeSlot.objects.filter(is_available=True, start_time__gte=timezone.now()).order_by('start_time')
    # Auto-generate default delivery slots if none exist
    if not time_slots.exists():
        today = timezone.localdate()
        # Generate 2-hour slots from 10:00 to 18:00 for the next 3 days
        slot_hours = [(10, 12), (12, 14), (14, 16), (16, 18)]
        new_slots = []
        for day_offset in range(0, 3):
            day = today + datetime.timedelta(days=day_offset)
            for start_h, end_h in slot_hours:
                start_dt = datetime.datetime.combine(day, datetime.time(hour=start_h, minute=0))
                end_dt = datetime.datetime.combine(day, datetime.time(hour=end_h, minute=0))
                start_dt = timezone.make_aware(start_dt, timezone.get_current_timezone())
                end_dt = timezone.make_aware(end_dt, timezone.get_current_timezone())
                if start_dt >= timezone.now():
                    new_slots.append(DeliveryTimeSlot(start_time=start_dt, end_time=end_dt, is_available=True))
        if new_slots:
            DeliveryTimeSlot.objects.bulk_create(new_slots, ignore_conflicts=True)
            time_slots = DeliveryTimeSlot.objects.filter(is_available=True, start_time__gte=timezone.now()).order_by('start_time')
    addresses = Address.objects.filter(user=request.user)

    context = {
        'cart_items': cart_items,
        'total': total,
        'tax': tax,
        'grand_total': grand_total,
        'time_slots': time_slots,
        'addresses': addresses,
    }
    return render(request, 'orders/checkout.html', context)

@login_required(login_url='account_login')
def place_order(request):
    if request.method == 'POST':
        # --- ADD THIS LINE FOR DEBUGGING ---
        print("Form data received:", request.POST)
        # ------------------------------------

        # Verify cart exists and items are in stock before proceeding
        try:
            cart = Cart.objects.get(cart_id=_get_cart_id(request))
            cart_items = CartItem.objects.filter(cart=cart, is_active=True)
        except Cart.DoesNotExist:
            messages.error(request, 'Your cart is empty.')
            return redirect('store')
        if not cart_items:
            messages.error(request, 'Your cart is empty.')
            return redirect('store')

        # Pre-check stock availability
        insufficient = []
        for item in cart_items:
            if item.quantity > item.product.stock:
                insufficient.append((item.product.name, item.product.stock))
        if insufficient:
            for name, available in insufficient:
                messages.error(request, f'Sorry, not enough stock for {name}. Only {available} left.')
            return redirect('checkout')

        shipping_address_id = request.POST.get('shipping_address')
        billing_address = None

        if shipping_address_id:
            # Use an existing saved address
            address = Address.objects.filter(id=shipping_address_id, user=request.user).first()
            if not address:
                messages.error(request, 'Selected address was not found.')
                return redirect('checkout')
            billing_address = {
                'first_name': address.first_name, 'last_name': address.last_name,
                'phone': address.phone, 'email': address.email,
                'address_line_1': address.address_line_1, 'address_line_2': address.address_line_2 or '',
                'country': address.country, 'state': address.state, 'city': address.city,
            }
        else:
            # Expect manual fields
            required_fields = ['first_name', 'last_name', 'phone', 'email', 'address_line_1', 'country', 'state', 'city']
            missing = [f for f in required_fields if not request.POST.get(f)]
            if missing:
                messages.error(request, 'Please fill all required address fields or select a saved address.')
                return redirect('checkout')
            billing_address = {
                'first_name': request.POST.get('first_name'), 'last_name': request.POST.get('last_name'),
                'phone': request.POST.get('phone'), 'email': request.POST.get('email'),
                'address_line_1': request.POST.get('address_line_1'), 'address_line_2': request.POST.get('address_line_2', ''),
                'country': request.POST.get('country'), 'state': request.POST.get('state'), 'city': request.POST.get('city'),
            }
        
        delivery_slot_id = request.POST.get('delivery_slot')
        if not delivery_slot_id:
            messages.error(request, 'Please select a delivery time slot.')
            return redirect('checkout')
        billing_address['delivery_slot_id'] = delivery_slot_id
        request.session['billing_address'] = billing_address
        use_qr = getattr(settings, 'STRIPE_QR_CHECKOUT', False)
        return redirect('create_checkout_session_qr' if use_qr else 'create_checkout_session')

    return redirect('checkout')

def order_complete(request):
    return render(request, 'orders/order_complete.html')
