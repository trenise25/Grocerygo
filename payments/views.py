from django.shortcuts import render, redirect
from django.conf import settings
from django.urls import reverse
from cart.models import Cart, CartItem
from cart.views import _get_cart_id
from orders.models import Order, OrderItem, DeliveryTimeSlot
from store.models import Product
import stripe
import datetime
from django.contrib import messages
from twilio.rest import Client
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.db import transaction, connection
from django.db.utils import IntegrityError
from decimal import Decimal, ROUND_HALF_UP
from django.core.mail import send_mail
import uuid
from logistics.models import Shipment, ShipmentStatus, Route, LogisticsPartner
from agents.models import Agent, DeliveryAssignment
from warehouse.models import Warehouse, WarehouseInventory
from payments.models import LogHistoryModel, ProcessedCheckoutSession

# Do NOT configure Stripe at import time; settings may not have keys in dev

def create_checkout_session(request):
    cart = Cart.objects.get(cart_id=_get_cart_id(request))
    cart_items = CartItem.objects.filter(cart=cart, is_active=True)

    if not cart_items:
        return redirect('store')

    # Use Payment Link only when explicitly enabled
    use_payment_link = getattr(settings, 'STRIPE_USE_PAYMENT_LINK', False)
    payment_link = getattr(settings, 'STRIPE_PAYMENT_LINK_URL', '')
    if use_payment_link and payment_link:
        return redirect(payment_link)

    currency = getattr(settings, 'STRIPE_CURRENCY', 'USD').lower()
    line_items = []
    total_smallest = 0
    for item in cart_items:
        # Ensure precise conversion to smallest currency unit
        unit_amount = int((Decimal(str(item.product.price)) * Decimal('100')).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
        line_items.append({
            'price_data': {
                'currency': currency,
                'product_data': {
                    'name': item.product.name,
                },
                'unit_amount': unit_amount,  # Smallest currency unit (e.g., cents)
            },
            'quantity': item.quantity,
        })
        total_smallest += unit_amount * int(item.quantity)

    # Enforce Stripe minimum charge per currency to avoid Checkout card errors
    min_by_currency = {
        'usd': 50,   # $0.50
        'eur': 50,   # €0.50
        'gbp': 30,   # £0.30
        'aud': 50,   # A$0.50
        'cad': 50,   # C$0.50
        'nzd': 50,   # NZ$0.50
        'sgd': 50,   # S$0.50
        'hkd': 400,  # HK$4.00
        'jpy': 50,   # ¥50 (no decimals)
        # Add more as needed; default below will apply
    }
    min_required = min_by_currency.get(currency, 50)
    if total_smallest < min_required:
        messages.error(request, f"Order total must be at least {min_required/100:.2f} {currency.upper()} for card payments.")
        return redirect('checkout')

    try:
        stripe_key = getattr(settings, 'STRIPE_SECRET_KEY', None)
        if not stripe_key:
            messages.warning(request, 'Stripe is not configured; simulating payment success for testing.')
            return redirect('payment_success')
        stripe.api_key = stripe_key
        checkout_session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=line_items,
            mode='payment',
            metadata={
                'user_id': str(request.user.id) if getattr(request, 'user', None) and request.user.is_authenticated else '',
                'cart_id': str(cart.id),
                'email': getattr(request.user, 'email', '') if getattr(request, 'user', None) and request.user.is_authenticated else ''
            },
            success_url=f"{request.build_absolute_uri(reverse('payment_success'))}?session_id={{CHECKOUT_SESSION_ID}}",
            cancel_url=request.build_absolute_uri(reverse('payment_cancelled')),
        )
        return redirect(checkout_session.url, code=303)
    except Exception as e:
        return render(request, 'payments/payment_cancelled.html', {'error': str(e)})

def create_checkout_session_qr(request):
    """Create a Stripe Checkout Session but render a QR page instead of redirecting.
    If STRIPE_USE_PAYMENT_LINK is enabled and a link exists, we use that link for the QR.
    """
    cart = Cart.objects.get(cart_id=_get_cart_id(request))
    cart_items = CartItem.objects.filter(cart=cart, is_active=True)

    if not cart_items:
        return redirect('store')

    # If explicitly using a Payment Link, just render QR for that link
    use_payment_link = getattr(settings, 'STRIPE_USE_PAYMENT_LINK', False)
    payment_link = getattr(settings, 'STRIPE_PAYMENT_LINK_URL', '')
    if use_payment_link and payment_link:
        return render(request, 'payments/scan_to_pay.html', {
            'checkout_url': payment_link,
            'session_id': '',
            'amount': sum(ci.product.price * ci.quantity for ci in cart_items),
        })

    currency = getattr(settings, 'STRIPE_CURRENCY', 'USD').lower()
    line_items = []
    total_smallest = 0
    for item in cart_items:
        unit_amount = int((Decimal(str(item.product.price)) * Decimal('100')).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
        line_items.append({
            'price_data': {
                'currency': currency,
                'product_data': {
                    'name': item.product.name,
                },
                'unit_amount': unit_amount,
            },
            'quantity': item.quantity,
        })
        total_smallest += unit_amount * int(item.quantity)

    min_by_currency = {
        'usd': 50,
        'eur': 50,
        'gbp': 30,
        'aud': 50,
        'cad': 50,
        'nzd': 50,
        'sgd': 50,
        'hkd': 400,
        'jpy': 50,
    }
    min_required = min_by_currency.get(currency, 50)
    if total_smallest < min_required:
        messages.error(request, f"Order total must be at least {min_required/100:.2f} {currency.upper()} for card payments.")
        return redirect('checkout')

    try:
        stripe_key = getattr(settings, 'STRIPE_SECRET_KEY', None)
        if not stripe_key:
            messages.warning(request, 'Stripe is not configured; simulating payment success for testing.')
            return redirect('payment_success')
        stripe.api_key = stripe_key
        checkout_session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=line_items,
            mode='payment',
            metadata={
                'user_id': str(request.user.id) if getattr(request, 'user', None) and request.user.is_authenticated else '',
                'cart_id': str(cart.id),
                'email': getattr(request.user, 'email', '') if getattr(request, 'user', None) and request.user.is_authenticated else ''
            },
            success_url=f"{request.build_absolute_uri(reverse('payment_success'))}?session_id={{CHECKOUT_SESSION_ID}}",
            cancel_url=request.build_absolute_uri(reverse('payment_cancelled')),
        )
        # Render QR page with the session URL. Desktop page will poll status and auto-redirect when paid.
        return render(request, 'payments/scan_to_pay.html', {
            'checkout_url': checkout_session.url,
            'session_id': checkout_session.id,
            'amount': sum(ci.product.price * ci.quantity for ci in cart_items),
        })
    except Exception as e:
        return render(request, 'payments/payment_cancelled.html', {'error': str(e)})

def session_status(request):
    """Lightweight endpoint to check if a Checkout Session has been paid.
    Used by the QR page to auto-redirect once payment completes on the phone.
    """
    session_id = request.GET.get('session_id')
    if not session_id:
        return JsonResponse({'error': 'missing session_id'}, status=400)
    try:
        stripe_key = getattr(settings, 'STRIPE_SECRET_KEY', None)
        if not stripe_key:
            return JsonResponse({'status': 'unknown', 'paid': False})
        stripe.api_key = stripe_key
        session = stripe.checkout.Session.retrieve(session_id)
        status = getattr(session, 'payment_status', None) or getattr(session, 'status', None) or 'unknown'
        paid_ok = (getattr(session, 'payment_status', None) == 'paid') or (getattr(session, 'status', None) == 'complete')
        return JsonResponse({'status': status, 'paid': bool(paid_ok)})
    except Exception as e:
        return JsonResponse({'status': 'error', 'error': str(e)}, status=400)

def payment_success(request):
    current_user = request.user
    session_id = request.GET.get('session_id')
    # If we've already processed this session and context is gone, just finish gracefully
    if session_id and ProcessedCheckoutSession.objects.filter(session_id=session_id).exists():
        if ('billing_address' not in request.session):
            messages.info(request, 'Payment already processed.')
            return redirect('order_complete')
        try:
            Cart.objects.get(cart_id=_get_cart_id(request))
        except Cart.DoesNotExist:
            messages.info(request, 'Payment already processed.')
            return redirect('order_complete')

    try:
        cart = Cart.objects.get(cart_id=_get_cart_id(request))
    except Cart.DoesNotExist:
        # If already processed (by first hit), redirect to completion; otherwise go home
        if session_id and ProcessedCheckoutSession.objects.filter(session_id=session_id).exists():
            return redirect('order_complete')
        return redirect('home')
    cart_items = CartItem.objects.filter(cart=cart, is_active=True)
    billing_address = request.session.get('billing_address')

    if not billing_address or not cart_items:
        return redirect('home')

    # If arriving from Stripe Checkout, verify session is paid (no webhook required)
    if session_id:
        try:
            stripe_key = getattr(settings, 'STRIPE_SECRET_KEY', None)
            if stripe_key:
                stripe.api_key = stripe_key
                session = stripe.checkout.Session.retrieve(session_id)
                paid_ok = (getattr(session, 'payment_status', None) == 'paid') or (getattr(session, 'status', None) == 'complete')
                if not paid_ok:
                    messages.error(request, 'Payment not completed. Please try again.')
                    return redirect('payment_cancelled')
            else:
                # Stripe not configured; allow dev fallback
                messages.warning(request, 'Stripe not configured; proceeding with simulated success.')
        except Exception as e:
            messages.error(request, f'Could not verify payment: {e}')
            return redirect('payment_cancelled')

    # Dev-only idempotency (when Stripe is not used and session_id absent)
    if not session_id and request.session.get('dev_payment_processed'):
        messages.info(request, 'Payment already processed (dev).')
        return redirect('order_complete')

    total = sum(item.product.price * item.quantity for item in cart_items)
    tax = (2 * total) / 100
    grand_total = total + tax
    # Perform stock checks and decrements atomically to avoid race conditions
    with transaction.atomic():
        # Idempotency guard: ensure we only process a given Stripe session once
        if session_id:
            try:
                processed, created = ProcessedCheckoutSession.objects.get_or_create(session_id=session_id)
            except IntegrityError:
                messages.info(request, 'Payment already processed.')
                return redirect('order_complete')
            if not created:
                messages.info(request, 'Payment already processed.')
                return redirect('order_complete')
        # Lock products to prevent concurrent decrements
        product_ids = [ci.product_id for ci in cart_items]
        base_qs = Product.objects.filter(id__in=product_ids)
        if getattr(connection.features, 'has_select_for_update', False):
            base_qs = base_qs.select_for_update()
        locked_products = {p.id: p for p in base_qs}

        # Validate stock
        for item in cart_items:
            prod = locked_products.get(item.product_id)
            if not prod or item.quantity > prod.stock:
                available = 0 if not prod else prod.stock
                messages.error(request, f'Sorry, not enough stock for {item.product.name}. Only {available} left.')
                return redirect('checkout')

        # Create order only after stock validation
        order = Order.objects.create(
            user=current_user,
            first_name=billing_address['first_name'],
            last_name=billing_address['last_name'],
            phone=billing_address['phone'],
            email=billing_address['email'],
            address_line_1=billing_address['address_line_1'],
            address_line_2=billing_address['address_line_2'],
            country=billing_address['country'],
            state=billing_address['state'],
            city=billing_address['city'],
            order_total=grand_total,
            tax=tax,
            ip=request.META.get('REMOTE_ADDR'),
            is_ordered=True
        )

        slot_id = billing_address.get('delivery_slot_id')
        if slot_id:
            order.delivery_slot = DeliveryTimeSlot.objects.get(id=slot_id)

        yr = int(datetime.date.today().strftime('%Y'))
        dt = int(datetime.date.today().strftime('%d'))
        mt = int(datetime.date.today().strftime('%m'))
        d = datetime.date(yr, mt, dt)
        current_date = d.strftime("%Y%m%d")
        order_number = current_date + str(order.id)
        order.order_number = order_number
        order.save()
        # Mark session as processed and attach order number
        if session_id:
            ProcessedCheckoutSession.objects.filter(session_id=session_id).update(order_number=order_number)
        else:
            # Mark dev processed to avoid duplicates without Stripe
            request.session['dev_payment_processed'] = True

        # Select a default warehouse for fulfillment (central first, else any)
        fulfillment_wh = None
        try:
            fulfillment_wh = Warehouse.objects.filter(is_central=True).first() or Warehouse.objects.first()
        except Exception:
            fulfillment_wh = None

        # Deduct stock and create order items
        for item in cart_items:
            prod = locked_products[item.product_id]
            prod.stock -= item.quantity
            prod.save()
            # Also decrement warehouse inventory if available; keep non-blocking
            if fulfillment_wh:
                inv, _ = WarehouseInventory.objects.get_or_create(
                    product=prod, warehouse=fulfillment_wh, defaults={'quantity': 0}
                )
                inv.quantity = max(0, int(inv.quantity) - int(item.quantity))
                inv.save()

            OrderItem.objects.create(
                order=order, user=current_user, product=prod,
                quantity=item.quantity, product_price=prod.price, ordered=True
            )
            # Log stock decrement
            try:
                LogHistoryModel.objects.create(
                    log_username=(current_user.username if getattr(current_user, 'is_authenticated', False) else 'guest'),
                    log_prod_code=prod.id,
                    log_item_name=prod.name,
                    log_operation_type=f"STOCK_DECREMENT:{item.quantity}",
                )
            except Exception:
                pass

        # Log order placed
        try:
            LogHistoryModel.objects.create(
                log_username=(current_user.username if getattr(current_user, 'is_authenticated', False) else 'guest'),
                log_prod_code=order.id,
                log_item_name=order.order_number,
                log_operation_type="ORDER_PLACED",
            )
        except Exception:
            pass
    
    # Send confirmation email (console backend by default; SMTP if configured)
    try:
        customer_email = billing_address.get('email')
        if customer_email:
            subject = f"Your GroceryGo order #{order_number} is confirmed"
            msg_lines = [
                f"Hi {billing_address.get('first_name', '')},",
                "",
                f"Thank you for your purchase! Your order #{order_number} has been placed and paid.",
                f"Total: ${grand_total}",
                "We'll notify you when your order is out for delivery.",
                "",
                "Best regards,",
                "GroceryGo",
            ]
            send_mail(
                subject=subject,
                message="\n".join(msg_lines),
                from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'no-reply@grocerygo.local'),
                recipient_list=[customer_email],
                fail_silently=True,
            )
    except Exception as e:
        print(f"Error sending confirmation email: {e}")

    try:
        # Only send SMS if Twilio credentials are present
        if all([
            hasattr(settings, 'TWILIO_ACCOUNT_SID'),
            hasattr(settings, 'TWILIO_AUTH_TOKEN'),
            hasattr(settings, 'TWILIO_PHONE_NUMBER'),
        ]):
            client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
            message_body = f"Thank you! Your GroceryGo order #{order_number} has been placed."
            to_phone_number = billing_address['phone']
            client.messages.create(body=message_body, from_=settings.TWILIO_PHONE_NUMBER, to=to_phone_number)
    except Exception as e:
        print(f"Error sending SMS: {e}")

    # Auto-create Shipment and initial status
    created_shipment = None
    try:
        partner = LogisticsPartner.objects.first()
        route = Route.objects.filter(is_active=True).first()
        tracking_id = uuid.uuid4().hex[:12].upper()
        created_shipment = Shipment.objects.create(
            order=order,
            vendor=None,
            logistics_partner=partner,
            route=route,
            tracking_id=tracking_id,
            shipment_type='OUTBOUND',
        )
        ShipmentStatus.objects.create(
            shipment=created_shipment,
            status='PENDING',
            location=order.city,
            notes='Order placed; awaiting fulfillment',
        )
        # Log shipment created
        try:
            LogHistoryModel.objects.create(
                log_username=(current_user.username if getattr(current_user, 'is_authenticated', False) else 'guest'),
                log_prod_code=order.id,
                log_item_name=f"Shipment {tracking_id}",
                log_operation_type="SHIPMENT_CREATED",
            )
        except Exception:
            pass
    except Exception as e:
        print(f"Error creating shipment: {e}")

    # Auto-assign Delivery Agent
    try:
        agent = None
        qs = Agent.objects.filter(is_active=True)
        if order.city:
            agent = qs.filter(service_area__icontains=order.city).first()
        if not agent:
            agent = qs.first()
        if agent:
            DeliveryAssignment.objects.create(agent=agent, order=order, status='ASSIGNED')
            # Log assignment
            try:
                LogHistoryModel.objects.create(
                    log_username=(current_user.username if getattr(current_user, 'is_authenticated', False) else 'guest'),
                    log_prod_code=order.id,
                    log_item_name=f"Assigned to {agent.user.get_full_name() or agent.user.username}",
                    log_operation_type="DELIVERY_ASSIGNED",
                )
            except Exception:
                pass
    except Exception as e:
        print(f"Error assigning delivery agent: {e}")

    cart_items.delete()
    cart.delete()
    del request.session['billing_address']
        
    # Clear dev idempotency flag for future orders (non-Stripe dev flow)
    try:
        if request.session.get('dev_payment_processed'):
            del request.session['dev_payment_processed']
    except Exception:
        pass
    messages.success(request, 'Payment Successful! Your order has been placed.')
    return redirect('order_complete')

def payment_cancelled(request):
    return render(request, 'payments/payment_cancelled.html')

# PayPal integration removed

# =====================
# Stripe Webhook
# =====================

@csrf_exempt
def stripe_webhook(request):
    # Verify webhook signature
    webhook_secret = getattr(settings, 'STRIPE_WEBHOOK_SECRET', None)
    if not webhook_secret:
        return JsonResponse({'error': 'STRIPE_WEBHOOK_SECRET not configured'}, status=500)

    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE', '')
    try:
        event = stripe.Webhook.construct_event(
            payload=payload, sig_header=sig_header, secret=webhook_secret
        )
    except ValueError:
        # Invalid payload
        return HttpResponse(status=400)
    except stripe.error.SignatureVerificationError:
        # Invalid signature
        return HttpResponse(status=400)

    # Persist event for auditing
    try:
        from .models import PaymentEvent
        request_id = ''
        req = event.get('request')
        if isinstance(req, dict):
            request_id = req.get('id') or ''
        elif isinstance(req, str):
            request_id = req
        PaymentEvent.objects.get_or_create(
            event_id=event.get('id'),
            defaults={
                'source': 'stripe',
                'event_type': event.get('type', ''),
                'livemode': bool(event.get('livemode')),
                'request_id': request_id,
                'payload': event,
            }
        )
    except Exception:
        # Do not fail webhook on logging errors
        pass

    # Minimal handlers (extend later)
    event_type = event.get('type')
    if event_type == 'checkout.session.completed':
        # You can query event['data']['object'] for session details
        pass
    elif event_type == 'payment_intent.succeeded':
        pass
    elif event_type == 'payment_intent.payment_failed':
        pass
    elif event_type == 'charge.refunded':
        pass

    return HttpResponse(status=200)


