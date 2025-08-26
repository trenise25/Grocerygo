from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, Q

from .models import Warehouse, StorageLocation, WarehouseInventory
from logistics.models import Shipment


@login_required
def dashboard(request):
    # KPIs
    wh_count = Warehouse.objects.count()
    loc_count = StorageLocation.objects.count()
    inv_records = WarehouseInventory.objects.count()
    total_units = WarehouseInventory.objects.aggregate(total=Sum('quantity')).get('total') or 0
    distinct_products = WarehouseInventory.objects.values('product').distinct().count()
    distinct_skus = (
        WarehouseInventory.objects.exclude(sku__isnull=True).exclude(sku='').values('sku').distinct().count()
    )

    # Inventory by Warehouse (top 10)
    inventory_by_warehouse = (
        WarehouseInventory.objects
        .values('warehouse__id', 'warehouse__name')
        .annotate(total_units=Sum('quantity'), sku_count=Count('product', distinct=True))
        .order_by('-total_units')[:10]
    )

    # Per-warehouse utilization and summary
    warehouse_summaries = []
    for wh in Warehouse.objects.all().order_by('name'):
        total_locations = wh.locations.count()
        used_locations = (
            WarehouseInventory.objects
            .filter(warehouse=wh)
            .exclude(location__isnull=True)
            .values('location').distinct().count()
        )
        total_units_wh = WarehouseInventory.objects.filter(warehouse=wh).aggregate(total=Sum('quantity')).get('total') or 0
        sku_count_wh = WarehouseInventory.objects.filter(warehouse=wh).values('product').distinct().count()
        utilization = int((used_locations / total_locations) * 100) if total_locations else 0
        warehouse_summaries.append({
            'id': wh.id,
            'name': wh.name,
            'is_central': wh.is_central,
            'total_locations': total_locations,
            'used_locations': used_locations,
            'utilization': utilization,
            'total_units': total_units_wh,
            'sku_count': sku_count_wh,
        })

    # Low stock entries (threshold adjustable via ?threshold=)
    try:
        threshold = int(request.GET.get('threshold', '5'))
    except ValueError:
        threshold = 5
    low_stock = (
        WarehouseInventory.objects
        .filter(quantity__lte=threshold)
        .select_related('product', 'warehouse', 'location')
        .order_by('quantity')[:20]
    )

    unassigned_locations_count = WarehouseInventory.objects.filter(location__isnull=True).count()

    context = {
        'wh_count': wh_count,
        'loc_count': loc_count,
        'inv_records': inv_records,
        'total_units': total_units,
        'distinct_products': distinct_products,
        'distinct_skus': distinct_skus,
        'inventory_by_warehouse': list(inventory_by_warehouse),
        'warehouse_summaries': warehouse_summaries,
        'low_stock': low_stock,
        'threshold': threshold,
        'unassigned_locations_count': unassigned_locations_count,
    }
    return render(request, 'warehouse/dashboard.html', context)


@login_required
def warehouses_list(request):
    warehouses = []
    for wh in Warehouse.objects.all().order_by('name'):
        total_locations = wh.locations.count()
        total_units = WarehouseInventory.objects.filter(warehouse=wh).aggregate(total=Sum('quantity')).get('total') or 0
        sku_count = WarehouseInventory.objects.filter(warehouse=wh).values('product').distinct().count()
        warehouses.append({
            'id': wh.id,
            'name': wh.name,
            'is_central': wh.is_central,
            'total_locations': total_locations,
            'total_units': total_units,
            'sku_count': sku_count,
        })
    return render(request, 'warehouse/warehouses.html', { 'warehouses': warehouses })


@login_required
def locations_list(request):
    q = (request.GET.get('q') or '').strip()
    warehouse_id = request.GET.get('warehouse')
    locations = StorageLocation.objects.select_related('warehouse').all()
    if warehouse_id:
        try:
            locations = locations.filter(warehouse_id=int(warehouse_id))
        except (TypeError, ValueError):
            pass
    if q:
        locations = locations.filter(Q(zone__icontains=q) | Q(shelf__icontains=q) | Q(bin__icontains=q) | Q(warehouse__name__icontains=q))
    locations = locations.order_by('warehouse__name', 'zone', 'shelf', 'bin')
    all_warehouses = Warehouse.objects.all().order_by('name')
    return render(request, 'warehouse/locations.html', { 'locations': locations, 'q': q, 'warehouse_id': warehouse_id, 'all_warehouses': all_warehouses })


@login_required
def inventory_list(request):
    q = (request.GET.get('q') or '').strip()
    warehouse_id = request.GET.get('warehouse')
    inventory = WarehouseInventory.objects.select_related('product', 'warehouse', 'location').all()
    if warehouse_id:
        try:
            inventory = inventory.filter(warehouse_id=int(warehouse_id))
        except (TypeError, ValueError):
            pass
    if q:
        inventory = inventory.filter(Q(product__name__icontains=q) | Q(sku__icontains=q) | Q(warehouse__name__icontains=q))
    inventory = inventory.order_by('product__name')
    all_warehouses = Warehouse.objects.all().order_by('name')
    return render(request, 'warehouse/inventory.html', { 'inventory': inventory, 'q': q, 'warehouse_id': warehouse_id, 'all_warehouses': all_warehouses })


@login_required
def shipments_list(request):
    q = (request.GET.get('q') or '').strip()
    warehouse_id = request.GET.get('warehouse')
    shipment_type = (request.GET.get('type') or '').upper()

    shipments = Shipment.objects.select_related('order', 'vendor', 'logistics_partner', 'route')\
        .prefetch_related('statuses').all()

    # Text search
    if q:
        shipments = shipments.filter(
            Q(tracking_id__icontains=q) |
            Q(order__order_number__icontains=q) |
            Q(vendor__name__icontains=q)
        )

    # Type filter (INBOUND/OUTBOUND)
    if shipment_type in ("INBOUND", "OUTBOUND"):
        shipments = shipments.filter(shipment_type=shipment_type)

    # Warehouse scoping via source/destination
    if warehouse_id:
        try:
            wid = int(warehouse_id)
            if shipment_type == "INBOUND":
                shipments = shipments.filter(destination_warehouse_id=wid)
            elif shipment_type == "OUTBOUND":
                shipments = shipments.filter(source_warehouse_id=wid)
            else:
                shipments = shipments.filter(Q(source_warehouse_id=wid) | Q(destination_warehouse_id=wid))
        except (TypeError, ValueError):
            pass

    shipments = shipments.order_by('-created_at')
    all_warehouses = Warehouse.objects.all().order_by('name')
    context = {
        'shipments': shipments,
        'q': q,
        'warehouse_id': warehouse_id,
        'type': shipment_type,
        'all_warehouses': all_warehouses,
    }
    return render(request, 'warehouse/shipments.html', context)
