from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, F, OuterRef, Subquery
from django.urls import reverse
from django.contrib import messages
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.text import slugify
from django.db.models.functions import TruncDay
from django.db.models import Q
import datetime
import json

from store.models import Product
from vendors.models import Vendor, Brand, CategorySuggestion
from .forms import VendorOnboardingForm, ProductForm, BrandForm, CategorySuggestionForm
from orders.models import Order, OrderItem
from logistics.models import Shipment, ShipmentStatus


def vendor_required(view_func):
    @login_required
    def _wrapped(request, *args, **kwargs):
        vendor = Vendor.objects.filter(user=request.user).first()
        if not vendor:
            return redirect("account_login")
        request.vendor = vendor
        return view_func(request, *args, **kwargs)

    return _wrapped


@login_required
def post_login_redirect(request):
    # Special-case username 'Delivery' to Delivery App
    try:
        name = (getattr(request.user, 'username', '') or '').strip().lower()
        if name == 'delivery':
            return redirect('delivery:dashboard')
    except Exception:
        pass

    # Special-case username 'Wearhouse'/'Warehouse'
    try:
        name = (getattr(request.user, 'username', '') or '').strip().lower()
        if name in ('wearhouse', 'warehouse'):
            return redirect("warehouse:dashboard")
    except Exception:
        pass

    # If this user is a Delivery Agent, take them to the Delivery App
    try:
        from agents.models import Agent
        if Agent.objects.filter(user=request.user).exists():
            return redirect('delivery:dashboard')
    except Exception:
        pass
    # If user is in the Warehouse group, send them to the Warehouse dashboard
    try:
        if request.user.groups.filter(name__icontains="warehouse").exists():
            return redirect("warehouse:dashboard")
    except Exception:
        pass
    # If this user is a vendor, take them straight to the vendor dashboard
    if Vendor.objects.filter(user=request.user).exists():
        return redirect("vendors:dashboard")
    # Otherwise, send them to the normal homepage
    return redirect("home")


@login_required
def onboard(request):
    """Collect vendor details right after signup and create the Vendor profile."""
    # If already a vendor, go to dashboard
    if Vendor.objects.filter(user=request.user).exists():
        return redirect("vendors:dashboard")

    initial = {
        "email": getattr(request.user, "email", ""),
        "contact_person": getattr(request.user, "get_full_name", lambda: "")() or request.user.username,
    }

    if request.method == "POST":
        form = VendorOnboardingForm(request.POST)
        if form.is_valid():
            vendor: Vendor = form.save(commit=False)
            vendor.user = request.user
            vendor.save()
            messages.success(request, "Vendor profile created. Welcome to your dashboard!")
            return redirect("vendors:dashboard")
    else:
        form = VendorOnboardingForm(initial=initial)

    return render(request, "vendors/onboard.html", {"form": form})


@vendor_required
def dashboard(request):
    vendor = request.vendor
    vendor_products = Product.objects.filter(vendor=vendor)
    vendor_items = OrderItem.objects.filter(product__vendor=vendor, ordered=True)

    # Date-range selector for charts (7/14/30)
    try:
        days = int(request.GET.get("days", 7))
    except (TypeError, ValueError):
        days = 7
    if days not in (7, 14, 30):
        days = 7

    # Totals
    total_sales = vendor_items.aggregate(total=Sum(F("product_price") * F("quantity"))) ["total"] or 0

    # Orders to fulfill (New)
    orders_new_qs = Order.objects.filter(
        orderitem__product__vendor=vendor, status="New", is_ordered=True
    ).distinct()
    orders_to_fulfill = orders_new_qs.order_by("-created_at")[:10]

    # Today's KPIs
    today = timezone.localdate()
    today_items = vendor_items.filter(created_at__date=today)
    today_sales_val = today_items.aggregate(total=Sum(F("product_price") * F("quantity"))) ["total"] or 0
    today_units_val = today_items.aggregate(total=Sum("quantity")) ["total"] or 0
    today_orders_val = Order.objects.filter(
        orderitem__product__vendor=vendor, is_ordered=True, created_at__date=today
    ).distinct().count()
    today_aov = float(today_sales_val) / today_orders_val if today_orders_val else 0.0
    today_units_per_order = float(today_units_val) / today_orders_val if today_orders_val else 0.0

    # Sales by day for selected range
    start_day = timezone.now() - datetime.timedelta(days=days - 1)
    sales_range = (
        vendor_items.filter(created_at__date__gte=start_day.date())
        .annotate(day=TruncDay("created_at"))
        .values("day")
        .annotate(total=Sum(F("product_price") * F("quantity")))
        .order_by("day")
    )
    sales7_labels = [s["day"].strftime("%a %d") for s in sales_range]
    sales7_data = [float(s["total"]) for s in sales_range]
    sales7_dates = [s["day"].date().isoformat() for s in sales_range]

    # Week-over-week change (fixed 7-day window for comparability)
    end = timezone.localdate()
    last_start = end - datetime.timedelta(days=6)
    prev_end = last_start - datetime.timedelta(days=1)
    prev_start = prev_end - datetime.timedelta(days=6)

    def _sum_sales(d1, d2):
        return (
            vendor_items.filter(created_at__date__range=(d1, d2))
            .aggregate(total=Sum(F("product_price") * F("quantity")))
            .get("total")
            or 0
        )

    def _count_orders(d1, d2):
        return (
            Order.objects.filter(orderitem__product__vendor=vendor, is_ordered=True, created_at__date__range=(d1, d2))
            .distinct()
            .count()
        )

    curr_sales = _sum_sales(last_start, end)
    prev_sales = _sum_sales(prev_start, prev_end)
    curr_orders = _count_orders(last_start, end)
    prev_orders = _count_orders(prev_start, prev_end)

    def _pct(curr, prev):
        if not prev:
            return 100.0 if curr > 0 else 0.0
        return ((float(curr) - float(prev)) / float(prev)) * 100.0

    wow_sales_change = _pct(curr_sales, prev_sales)
    wow_orders_change = _pct(curr_orders, prev_orders)

    # Top 5 products by quantity
    top_qs = (
        vendor_items.values("product__id", "product__name")
        .annotate(qty=Sum("quantity"))
        .order_by("-qty")[:5]
    )
    top_ids = [int(t["product__id"]) for t in top_qs]
    top_names = [t["product__name"] for t in top_qs]
    top_qty = [int(t["qty"]) for t in top_qs]

    # Top categories & brands by quantity
    top_cat_qs = (
        vendor_items.values("product__category__name")
        .annotate(qty=Sum("quantity"))
        .order_by("-qty")[:5]
    )
    top_cat_names = [t["product__category__name"] or "Uncategorized" for t in top_cat_qs]
    top_cat_qty = [int(t["qty"]) for t in top_cat_qs]

    top_brand_qs = (
        vendor_items.values("product__brand__name")
        .annotate(qty=Sum("quantity"))
        .order_by("-qty")[:5]
    )
    top_brand_names = [t["product__brand__name"] or "Unknown" for t in top_brand_qs]
    top_brand_qty = [int(t["qty"]) for t in top_brand_qs]

    # Stock buckets
    total_products = vendor_products.count()
    out_stock = vendor_products.filter(stock__lte=0).count()
    low_stock = vendor_products.filter(stock__gt=0, stock__lt=10).count()
    ok_stock = max(total_products - out_stock - low_stock, 0)
    stock_labels = ["Out of Stock", "Low Stock", "OK"]
    stock_data = [out_stock, low_stock, ok_stock]
    low_out_total = out_stock + low_stock
    low_stock_products = vendor_products.filter(stock__lte=10).order_by("stock", "name")[:10]

    # Fulfillment snapshot by order status
    vendor_orders_all = Order.objects.filter(orderitem__product__vendor=vendor, is_ordered=True).distinct()
    status_counts_qs = vendor_orders_all.values("status").annotate(c=Count("id"))
    status_counts = {row["status"]: row["c"] for row in status_counts_qs}

    # Shipment statuses (latest) and SLA
    shipments = Shipment.objects.filter(vendor=vendor)
    latest_status_subq = ShipmentStatus.objects.filter(shipment=OuterRef("pk")).order_by("-timestamp").values("status")[:1]
    shipments_with_latest = shipments.annotate(latest_status=Subquery(latest_status_subq))
    ship_status_counts = (
        shipments_with_latest.values("latest_status").annotate(c=Count("id"))
    )
    shipment_status_counts = {row["latest_status"] or "UNKNOWN": row["c"] for row in ship_status_counts}

    # SLA: average hours from order created to shipped_date
    sla_hours = 0.0
    times = []
    for s in shipments_with_latest.select_related("order").values("shipped_date", "order__created_at"):
        sd = s.get("shipped_date")
        od = s.get("order__created_at")
        if sd and od:
            delta = sd - od
            times.append(delta.total_seconds() / 3600.0)
    if times:
        sla_hours = sum(times) / len(times)

    context = {
        "vendor": vendor,
        "product_count": vendor_products.count(),
        "total_sales": total_sales,
        # Orders & fulfillment
        "orders_to_fulfill": orders_to_fulfill,
        "orders_to_fulfill_count": orders_new_qs.count(),
        "status_counts": status_counts,
        # Stock
        "low_out_total": low_out_total,
        "low_stock_products": low_stock_products,
        # Today's KPIs
        "today_sales": float(today_sales_val),
        "today_orders": int(today_orders_val),
        "today_units": int(today_units_val),
        "today_aov": float(today_aov),
        "today_units_per_order": float(today_units_per_order),
        # WoW
        "wow_sales_change": float(wow_sales_change),
        "wow_orders_change": float(wow_orders_change),
        # charts
        "days": days,
        "sales7_labels_json": json.dumps(sales7_labels),
        "sales7_data_json": json.dumps(sales7_data),
        "sales7_dates_json": json.dumps(sales7_dates),
        "top_ids_json": json.dumps(top_ids),
        "top_names_json": json.dumps(top_names),
        "top_qty_json": json.dumps(top_qty),
        "top_cat_names_json": json.dumps(top_cat_names),
        "top_cat_qty_json": json.dumps(top_cat_qty),
        "top_brand_names_json": json.dumps(top_brand_names),
        "top_brand_qty_json": json.dumps(top_brand_qty),
        "stock_labels_json": json.dumps(stock_labels),
        "stock_data_json": json.dumps(stock_data),
        # shipments
        "shipment_status_counts": shipment_status_counts,
        "sla_hours": float(f"{sla_hours:.2f}"),
    }
    return render(request, "vendors/dashboard.html", context)


@vendor_required
def manage_products(request):
    vendor = request.vendor
    products = Product.objects.filter(vendor=vendor).order_by("name")
    context = {
        "vendor": vendor,
        "products": products,
    }
    return render(request, "vendors/manage_products.html", context)


@vendor_required
def purchase_orders(request):
    vendor = request.vendor
    qs = OrderItem.objects.filter(product__vendor=vendor, ordered=True)

    # Optional filters for drill-down
    date_str = request.GET.get("date")
    if date_str:
        try:
            day = datetime.date.fromisoformat(date_str)
            qs = qs.filter(created_at__date=day)
        except ValueError:
            pass

    product_id = request.GET.get("product_id")
    if product_id and product_id.isdigit():
        qs = qs.filter(product_id=int(product_id))

    order_items = (
        qs.select_related("order", "product")
        .annotate(subtotal=F("product_price") * F("quantity"))
        .order_by("-created_at")
    )
    context = {
        "vendor": vendor,
        "order_items": order_items,
    }
    return render(request, "vendors/purchase_orders.html", context)


@vendor_required
def inventory_status(request):
    vendor = request.vendor
    products = Product.objects.filter(vendor=vendor)

    stock_bucket = request.GET.get("stock")  # out | low | ok
    if stock_bucket == "out":
        products = products.filter(stock__lte=0)
    elif stock_bucket == "low":
        products = products.filter(stock__gt=0, stock__lt=10)
    elif stock_bucket == "ok":
        products = products.filter(stock__gte=10)

    products = products.order_by("stock", "name")
    context = {
        "vendor": vendor,
        "products": products,
    }
    return render(request, "vendors/inventory_status.html", context)


@vendor_required
def analytics(request):
    vendor = request.vendor
    # Basic analytics: top products by quantity, sales in currency, total orders
    vendor_items = OrderItem.objects.filter(product__vendor=vendor, ordered=True)
    sales_total = vendor_items.aggregate(total=Sum(F("product_price") * F("quantity"))) ["total"] or 0
    total_orders = (
        Order.objects.filter(orderitem__product__vendor=vendor, is_ordered=True).distinct().count()
    )
    popular_products = (
        vendor_items.values("product__id", "product__name")
        .annotate(qty=Sum("quantity"), sales=Sum(F("product_price") * F("quantity")))
        .order_by("-qty")[:10]
    )

    context = {
        "vendor": vendor,
        "sales_total": sales_total,
        "total_orders": total_orders,
        "popular_products": popular_products,
    }
    return render(request, "vendors/analytics.html", context)


@vendor_required
def update_product_stock(request, product_id):
    """Update stock for a product that belongs to the logged-in vendor."""
    if request.method != "POST":
        return redirect("vendors:manage_products")

    vendor = request.vendor
    try:
        product = Product.objects.get(id=product_id, vendor=vendor)
    except Product.DoesNotExist:
        messages.error(request, "Product not found or you don't have permission to edit it.")
        return redirect("vendors:manage_products")

    # Support delta adjustments (+/-) or absolute set via 'stock'
    delta_raw = request.POST.get("delta")
    if delta_raw is not None and str(delta_raw).strip() != "":
        try:
            delta = int(delta_raw)
        except (TypeError, ValueError):
            messages.error(request, "Invalid quantity adjustment.")
            return redirect("vendors:manage_products")
        new_stock = max(product.stock + delta, 0)
    else:
        raw = (request.POST.get("stock", "") or "").strip()
        try:
            new_stock = int(raw)
            if new_stock < 0:
                raise ValueError
        except (TypeError, ValueError):
            messages.error(request, "Please enter a valid non-negative stock quantity.")
            return redirect("vendors:manage_products")

    product.stock = new_stock
    product.save(update_fields=["stock"])
    messages.success(request, f"Updated stock for {product.name} to {new_stock}.")

    # Optional safe redirect back to source page
    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect("vendors:manage_products")


@vendor_required
def add_product(request):
    vendor = request.vendor
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, vendor=vendor)
        if form.is_valid():
            prod = form.save(commit=False)
            prod.vendor = vendor
            base_slug = slugify(prod.name)[:200]
            slug = base_slug or "product"
            i = 1
            while Product.objects.filter(slug=slug).exists():
                suffix = f"-{i}"
                slug = (base_slug[: 200 - len(suffix)]) + suffix
                i += 1
            prod.slug = slug
            prod.save()
            messages.success(request, f"Added product {prod.name}.")
            next_url = request.POST.get("next")
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect("vendors:manage_products")
    else:
        form = ProductForm(vendor=vendor)

    return render(request, "vendors/product_form.html", {"form": form, "product": None, "vendor": vendor})


@vendor_required
def edit_product(request, product_id):
    vendor = request.vendor
    try:
        product = Product.objects.get(id=product_id, vendor=vendor)
    except Product.DoesNotExist:
        messages.error(request, "Product not found or you don't have permission to edit it.")
        return redirect("vendors:manage_products")

    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product, vendor=vendor)
        if form.is_valid():
            prod = form.save(commit=False)
            prod.vendor = vendor  # ensure ownership stays intact
            prod.save()
            messages.success(request, f"Saved changes for {prod.name}.")
            next_url = request.POST.get("next")
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect("vendors:manage_products")
    else:
        form = ProductForm(instance=product, vendor=vendor)


@vendor_required
def brand_list(request):
    vendor = request.vendor
    brands = Brand.objects.filter(Q(vendor__isnull=True) | Q(vendor=vendor)).order_by("name")
    return render(request, "vendors/brands_list.html", {"brands": brands, "vendor": vendor})


@vendor_required
def brand_create(request):
    vendor = request.vendor
    if request.method == "POST":
        form = BrandForm(request.POST, request.FILES)
        if form.is_valid():
            brand = form.save(commit=False)
            brand.vendor = vendor
            brand.save()
            messages.success(request, f"Brand '{brand.name}' created.")
            next_url = request.POST.get("next")
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect("vendors:brands")
    else:
        form = BrandForm()
    return render(request, "vendors/brand_form.html", {"form": form, "vendor": vendor, "brand": None})


@vendor_required
def brand_edit(request, brand_id):
    vendor = request.vendor
    try:
        brand = Brand.objects.get(id=brand_id, vendor=vendor)
    except Brand.DoesNotExist:
        messages.error(request, "Brand not found or you don't have permission to edit it.")
        return redirect("vendors:brands")

    if request.method == "POST":
        form = BrandForm(request.POST, request.FILES, instance=brand)
        if form.is_valid():
            form.save()
            messages.success(request, f"Brand '{brand.name}' updated.")
            next_url = request.POST.get("next")
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect("vendors:brands")
    else:
        form = BrandForm(instance=brand)
    return render(request, "vendors/brand_form.html", {"form": form, "vendor": vendor, "brand": brand})


@vendor_required
def category_suggestions(request):
    vendor = request.vendor
    suggestions = CategorySuggestion.objects.filter(vendor=vendor).order_by("-created_at")
    return render(request, "vendors/category_suggestions.html", {"suggestions": suggestions, "vendor": vendor})


@vendor_required
def category_suggestion_create(request):
    vendor = request.vendor
    if request.method == "POST":
        form = CategorySuggestionForm(request.POST)
        if form.is_valid():
            cs = form.save(commit=False)
            cs.vendor = vendor
            cs.status = "pending"
            cs.save()
            messages.success(request, "Suggestion submitted for review.")
            next_url = request.POST.get("next")
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect("vendors:category_suggestions")
    else:
        form = CategorySuggestionForm()
    return render(request, "vendors/category_suggestion_form.html", {"form": form, "vendor": vendor})


@vendor_required
def delete_product(request, product_id):
    vendor = request.vendor
    try:
        product = Product.objects.get(id=product_id, vendor=vendor)
    except Product.DoesNotExist:
        messages.error(request, "Product not found or you don't have permission to delete it.")
        return redirect("vendors:manage_products")

    if request.method == "POST":
        # If product has historical completed orders, avoid deleting and disable instead
        has_orders = OrderItem.objects.filter(product=product, ordered=True).exists()
        if has_orders:
            product.is_available = False
            product.save(update_fields=["is_available"])
            messages.warning(request, f"{product.name} has orders, so it was disabled instead of deleted.")
        else:
            product.delete()
            messages.success(request, "Product deleted.")
        next_url = request.POST.get("next")
        if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
            return redirect(next_url)
        return redirect("vendors:manage_products")

    return render(request, "vendors/product_confirm_delete.html", {"product": product, "vendor": vendor})
