# cart/views.py

from django.shortcuts import render, redirect, get_object_or_404
from store.models import Product
from .models import Cart, CartItem
from django.core.exceptions import ObjectDoesNotExist
from django.contrib import messages

def _get_cart_id(request):
    cart_id = request.session.session_key
    if not cart_id:
        cart_id = request.session.create()
    return cart_id

def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    try:
        cart = Cart.objects.get(cart_id=_get_cart_id(request))
    except Cart.DoesNotExist:
        cart = Cart.objects.create(cart_id=_get_cart_id(request))
    
    try:
        cart_item = CartItem.objects.get(product=product, cart=cart)
        # Prevent exceeding available stock
        desired_qty = cart_item.quantity + 1
        if product.stock <= 0:
            messages.warning(request, f"{product.name} is out of stock.")
        elif desired_qty > product.stock:
            messages.warning(request, f"Only {product.stock} left for {product.name}.")
        else:
            cart_item.quantity = desired_qty
            cart_item.save()
    except CartItem.DoesNotExist:
        if product.stock <= 0:
            messages.warning(request, f"{product.name} is out of stock.")
        else:
            cart_item = CartItem.objects.create(
                product=product,
                quantity=1,  
                cart=cart
            )
    return redirect('cart')

def cart_view(request, total=0, quantity=0, cart_items=None):
    tax = 0
    grand_total = 0
    try:
        cart = Cart.objects.get(cart_id=_get_cart_id(request))
        cart_items = CartItem.objects.filter(cart=cart, is_active=True)
        for cart_item in cart_items:
            total += (cart_item.product.price * cart_item.quantity)
            quantity += cart_item.quantity
        tax = (2 * total) / 100
        grand_total = total + tax
    except ObjectDoesNotExist:
        pass

    context = {
        'total': total, 'quantity': quantity, 'cart_items': cart_items,
        'tax': tax, 'grand_total': grand_total,
    }

    return render(request, 'cart/cart.html', context)

def remove_from_cart(request, product_id):
    cart = Cart.objects.get(cart_id=_get_cart_id(request))
    product = get_object_or_404(Product, id=product_id)
    try:
        cart_item = CartItem.objects.get(product=product, cart=cart)
        if cart_item.quantity > 1:
            cart_item.quantity -= 1
            cart_item.save()
        else:
            cart_item.delete()
    except CartItem.DoesNotExist:
        pass
    return redirect('cart')

def delete_cart_item(request, product_id):
    cart = Cart.objects.get(cart_id=_get_cart_id(request))
    product = get_object_or_404(Product, id=product_id)
    try:
        cart_item = CartItem.objects.get(product=product, cart=cart)
        cart_item.delete()
    except CartItem.DoesNotExist:
        pass
    return redirect('cart')