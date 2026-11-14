from .models import Order


def cart(request):
    """Expose the number of distinct items in the user's cart to every template."""
    count = 0
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        order = Order.objects.filter(user=user, ordered=False).order_by("-pk").first()
        if order:
            count = order.items.count()
    return {"cart_count": count}
