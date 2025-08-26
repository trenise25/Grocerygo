from django.shortcuts import render, get_object_or_404, redirect
from .models import Product, Category
from vendors.models import Brand, Vendor
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from ai.recommendations import get_product_recommendations
from django.core.paginator import Paginator
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.http import HttpResponseForbidden
from django.db.models import Sum, Count
from django.db.models.functions import TruncDay
from orders.models import Order, OrderItem
from django.contrib.auth.models import User # Add this import
from django.utils import timezone
import datetime
import json

def get_favorite_ids(user):
    if user.is_authenticated:
        return set(user.favorite_products.values_list('id', flat=True))
    return set()

def home_view(request):
    # If this user is an agent or vendor, take them to their role dashboard
    if request.user.is_authenticated:
        # Special-case username "Wearhouse"/"Warehouse": always go to Warehouse
        try:
            name = (getattr(request.user, 'username', '') or '').strip().lower()
            if name in ('wearhouse', 'warehouse'):
                return redirect('warehouse:dashboard')
        except Exception:
            pass
        try:
            from agents.models import Agent
        except Exception:
            Agent = None
        if Agent and Agent.objects.filter(user=request.user).exists():
            return redirect('logistics:dashboard')
        # If user is in Warehouse group, prefer Warehouse dashboard when landing on '/'
        try:
            if request.user.groups.filter(name__icontains='warehouse').exists():
                return redirect('warehouse:dashboard')
        except Exception:
            pass
    if request.user.is_authenticated and getattr(request.user, 'vendor_profile_id', None):
        return redirect('vendors:dashboard')

    # Only top-level categories; prefetch subcategories for efficient nested display
    categories = Category.objects.filter(parent__isnull=True).prefetch_related('subcategories')
    products = Product.objects.filter(is_available=True).order_by('-created_date')[:8]

    # Recently viewed (session-based)
    rv_ids = request.session.get('recently_viewed_ids', [])
    rv_qs = Product.objects.filter(id__in=rv_ids, is_available=True)
    rv_map = {p.id: p for p in rv_qs}
    recently_viewed_products = [rv_map[_id] for _id in rv_ids if _id in rv_map][:4]

    # Build preference signals from recently viewed
    cat_freq = {}
    brand_freq = {}
    for p in recently_viewed_products:
        if getattr(p, 'category_id', None):
            cat_freq[p.category_id] = cat_freq.get(p.category_id, 0) + 1
        if getattr(p, 'brand_id', None):
            brand_freq[p.brand_id] = brand_freq.get(p.brand_id, 0) + 1

    # Recently bought (user-based)
    recently_bought_products = []
    if request.user.is_authenticated:
        items = (
            OrderItem.objects.filter(user=request.user, ordered=True)
            .select_related('product')
            .order_by('-created_at')
        )
        seen = set()
        for it in items:
            if it.product and it.product.is_available and it.product_id not in seen:
                recently_bought_products.append(it.product)
                seen.add(it.product_id)
                # Update preference signals from purchases
                if getattr(it.product, 'category_id', None):
                    cat_freq[it.product.category_id] = cat_freq.get(it.product.category_id, 0) + 2
                if getattr(it.product, 'brand_id', None):
                    brand_freq[it.product.brand_id] = brand_freq.get(it.product.brand_id, 0) + 2
            if len(recently_bought_products) >= 4:
                break

    # Compute personalized recommendations using simple scoring
    recommended_products = []
    if cat_freq or brand_freq:
        cat_ids = list(cat_freq.keys())
        brand_ids = list(brand_freq.keys())
        excluded_ids = {p.id for p in recently_viewed_products} | {p.id for p in recently_bought_products}

        candidates = Product.objects.filter(is_available=True).filter(
            Q(category_id__in=cat_ids) | Q(brand_id__in=brand_ids)
        ).select_related('category', 'brand')[:200]

        scored = []
        for p in candidates:
            if p.id in excluded_ids:
                continue
            score = 0
            if getattr(p, 'brand_id', None) in brand_freq:
                score += brand_freq[p.brand_id] * 2
            if getattr(p, 'category_id', None) in cat_freq:
                score += cat_freq[p.category_id]
            # Favor newer items slightly
            try:
                age_bonus = 0
                if getattr(p, 'created_date', None):
                    age_bonus = 1
                score += age_bonus
            except Exception:
                pass
            if score > 0:
                scored.append((score, p))

        scored.sort(key=lambda t: (t[0], getattr(t[1], 'created_date', None)), reverse=True)
        recommended_products = [p for _, p in scored[:8]]
    context = {
        'categories': categories,
        'products': products,
        'favorite_product_ids': get_favorite_ids(request.user),
        'recently_viewed_products': recently_viewed_products,
        'recently_bought_products': recently_bought_products,
        'recommended_products': recommended_products,
    }
    return render(request, 'home.html', context)

def store_view(request, category_slug=None):
    category = None
    products = Product.objects.filter(is_available=True)
    all_categories = Category.objects.all()
    all_brands = Brand.objects.all()
    all_vendors = Vendor.objects.all()

    # Special modes: recently viewed / recently bought
    mode = request.GET.get('mode')
    if mode == 'recently_viewed':
        rv_ids = request.session.get('recently_viewed_ids', [])
        rv_qs = Product.objects.filter(id__in=rv_ids, is_available=True)
        rv_map = {p.id: p for p in rv_qs}
        products_list = [rv_map[_id] for _id in rv_ids if _id in rv_map]
        paginator = Paginator(products_list, 12)
        page_number = request.GET.get('page')
        paged_products = paginator.get_page(page_number)
        context = {
            'products': paged_products,
            'category': None,
            'all_categories': all_categories,
            'all_brands': all_brands,
            'all_vendors': all_vendors,
            'favorite_product_ids': get_favorite_ids(request.user),
            'selected_filters': {'mode': mode},
        }
        return render(request, 'store/store.html', context)

    if mode == 'recently_bought' and request.user.is_authenticated:
        items = (
            OrderItem.objects.filter(user=request.user, ordered=True)
            .select_related('product')
            .order_by('-created_at')
        )
        seen = set()
        products_list = []
        for it in items:
            if it.product and it.product.is_available and it.product_id not in seen:
                products_list.append(it.product)
                seen.add(it.product_id)
        paginator = Paginator(products_list, 12)
        page_number = request.GET.get('page')
        paged_products = paginator.get_page(page_number)
        context = {
            'products': paged_products,
            'category': None,
            'all_categories': all_categories,
            'all_brands': all_brands,
            'all_vendors': all_vendors,
            'favorite_product_ids': get_favorite_ids(request.user),
            'selected_filters': {'mode': mode},
        }
        return render(request, 'store/store.html', context)

    # Category filter
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        # Include products from this category and all descendant subcategories
        cat_ids = [category.id]
        queue = [category]
        while queue:
            current = queue.pop(0)
            subs = list(current.subcategories.all())
            if subs:
                cat_ids.extend([c.id for c in subs])
                queue.extend(subs)
        products = products.filter(category_id__in=cat_ids)
    
    # Keyword search
    keyword = request.GET.get('keyword')
    if keyword:
        products = products.filter(Q(name__icontains=keyword) | Q(description__icontains=keyword))

    # Price range filter
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    if min_price:
        products = products.filter(price__gte=min_price)
    if max_price:
        products = products.filter(price__lte=max_price)

    # Brand filter
    brand_id = request.GET.get('brand')
    if brand_id:
        products = products.filter(brand_id=brand_id)

    # Vendor filter
    vendor_id = request.GET.get('vendor')
    if vendor_id:
        products = products.filter(vendor_id=vendor_id)

    # Availability/in-stock filter
    in_stock = request.GET.get('in_stock')
    if in_stock == '1':
        products = [p for p in products if p.total_stock() > 0]
    
    # Sorting
    sort_by = request.GET.get('sort_by')
    if sort_by == 'price-low':
        products = sorted(products, key=lambda x: x.price)
    elif sort_by == 'price-high':
        products = sorted(products, key=lambda x: -x.price)
    elif sort_by == 'newest':
        products = sorted(products, key=lambda x: x.created_date, reverse=True)
    else:
        products = sorted(products, key=lambda x: x.name)

    # Pagination
    paginator = Paginator(products, 12)
    page_number = request.GET.get('page')
    paged_products = paginator.get_page(page_number)

    context = {
        'products': paged_products,
        'category': category,
        'all_categories': all_categories,
        'all_brands': all_brands,
        'all_vendors': all_vendors,
        'favorite_product_ids': get_favorite_ids(request.user),
        'selected_filters': {
            'keyword': keyword,
            'min_price': min_price,
            'max_price': max_price,
            'brand': brand_id,
            'vendor': vendor_id,
            'in_stock': in_stock,
            'sort_by': sort_by,
        },
    }
    return render(request, 'store/store.html', context)

def product_detail(request, category_slug, product_slug):
    product = get_object_or_404(Product, category__slug=category_slug, slug=product_slug)
    recommended_products = get_product_recommendations(product)
    reviews = product.reviews.all().order_by('-created_at')
    # Track recently viewed products in session (most recent first, unique, max 20)
    rv_ids = request.session.get('recently_viewed_ids', [])
    try:
        rv_ids = list(rv_ids)
    except Exception:
        rv_ids = []
    if product.id in rv_ids:
        rv_ids.remove(product.id)
    rv_ids.insert(0, product.id)
    request.session['recently_viewed_ids'] = rv_ids[:20]
    context = {
        'product': product,
        'recommended_products': recommended_products,
        'favorite_product_ids': get_favorite_ids(request.user),
        'reviews': reviews,
    }
    return render(request, 'store/product_detail.html', context)

@login_required
def wishlist_view(request):
    wishlist_products = request.user.favorite_products.all()
    context = {
        'wishlist_products': wishlist_products
    }
    return render(request, 'store/wishlist.html', context)

@login_required
def add_or_remove_favorite(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    if product in request.user.favorite_products.all():
        request.user.favorite_products.remove(product)
    else:
        request.user.favorite_products.add(product)
    next_url = request.META.get('HTTP_REFERER', 'store')
    return redirect(next_url)

@staff_member_required
def admin_dashboard(request):
    seven_days_ago = timezone.now() - datetime.timedelta(days=7)
    daily_sales = Order.objects.filter(created_at__gte=seven_days_ago) \
        .annotate(day=TruncDay('created_at')) \
        .values('day') \
        .annotate(total_sales=Sum('order_total')) \
        .order_by('day')
        
    sales_data_for_chart = {
        "labels": [sale['day'].strftime('%a, %b %d') for sale in daily_sales],
        "data": [float(sale['total_sales']) for sale in daily_sales]
    }

    top_products = OrderItem.objects.values('product__name') \
        .annotate(total_sold=Sum('quantity')).order_by('-total_sold')[:5]
    
    context = {
        'total_revenue': Order.objects.aggregate(Sum('order_total'))['order_total__sum'] or 0,
        'total_orders': Order.objects.count(),
        'active_customers': User.objects.count(),
        'sales_data_for_chart': json.dumps(sales_data_for_chart),
        'top_products': top_products,
        'is_popup': False,
    }
    return render(request, "admin/dashboard.html", context)


# ===== Superuser-only inline product management =====
@require_POST
@login_required
def increment_product_stock(request, product_id):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Forbidden")
    product = get_object_or_404(Product, id=product_id)
    product.stock = (product.stock or 0) + 1
    product.save(update_fields=["stock", "modified_date"])
    messages.success(request, f"Increased stock for {product.name} by 1 (now {product.stock}).")
    return redirect(request.META.get('HTTP_REFERER', 'store'))


@require_POST
@login_required
def edit_product_inline(request, product_id):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Forbidden")
    product = get_object_or_404(Product, id=product_id)
    name = (request.POST.get('name') or '').strip()
    description = (request.POST.get('description') or '').strip()
    changed = []
    if name and name != product.name:
        product.name = name
        changed.append('name')
    if description != product.description:
        product.description = description
        changed.append('description')
    if changed:
        product.save()
        messages.success(request, f"Updated {', '.join(changed)} for product.")
    else:
        messages.info(request, "No changes made.")
    return redirect(request.META.get('HTTP_REFERER', product.get_url()))


@require_POST
@login_required
def delete_product_inline(request, product_id):
    if not request.user.is_superuser:
        return HttpResponseForbidden("Forbidden")
    product = get_object_or_404(Product, id=product_id)
    name = product.name
    product.delete()
    messages.success(request, f"Deleted product: {name}.")
    return redirect('store')