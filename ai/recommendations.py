from store.models import Product, Category
from django.db.models import Q, Case, When, IntegerField

def _top_level_category(cat: Category) -> Category:
    top = cat
    while getattr(top, 'parent_id', None):
        top = top.parent
    return top

def get_product_recommendations(product, num_recommendations=6):
    """Return products strictly from the same top-level category as the current product.

    Example: if product is "Apple" in category "Fruits" (or a child of "Fruits"),
    recommendations will be limited to other items within "Fruits" (including children up to 2 levels).
    """
    if not product or not getattr(product, 'category', None):
        return Product.objects.none()

    top = _top_level_category(product.category)

    qs = (
        Product.objects.filter(is_available=True)
        .exclude(id=product.id)
        .filter(
            Q(category=top) |
            Q(category__parent=top) |
            Q(category__parent__parent=top)
        )
    )

    # Flags for ordering: same direct category first, then same brand, then recency
    same_cat_flag = Case(
        When(category=product.category, then=1),
        default=0,
        output_field=IntegerField(),
    )
    same_brand_flag = Case(
        When(brand_id=getattr(product, 'brand_id', None), then=1),
        default=0,
        output_field=IntegerField(),
    )
    qs = qs.annotate(_same_cat=same_cat_flag, _same_brand=same_brand_flag).order_by('-_same_cat', '-_same_brand', '-created_date')

    return qs[:num_recommendations]